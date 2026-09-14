from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from .models import Plan, Order, Enrollment
from domains.models import Domain


class PaymentsFlowTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='student_payer@example.com',
            email='student_payer@example.com',
            password='TestPassword@123'
        )
        self.domain = Domain.objects.create(name='Cloud Computing', slug='cloud-computing')
        self.plan = Plan.objects.create(
            name='Internship Plan',
            slug='internship-plan',
            tagline='Virtual internship with mentor feedback',
            price=3499.00,
            original_price=7999.00,
            duration_days=180,
            is_popular=True,
            features=['Simulated Internship', 'Weekly Tasks', 'Mentor Feedback', 'Certificate']
        )

    def test_plans_page_renders_active_plans(self):
        resp = self.client.get(reverse('payments:plans'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Internship Plan')
        self.assertContains(resp, '3499')
        self.assertContains(resp, 'Simulated Internship')

    def test_checkout_requires_login(self):
        resp = self.client.get(reverse('payments:checkout', kwargs={'plan_id': self.plan.id}))
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse('login'), resp['Location'])

    def test_checkout_authenticated_creates_order(self):
        self.client.login(username='student_payer@example.com', password='TestPassword@123')
        resp = self.client.get(reverse('payments:checkout', kwargs={'plan_id': self.plan.id}))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Internship Plan')
        self.assertContains(resp, 'Total Payable:')

        # Verify Order created in DB
        order = Order.objects.filter(student=self.user, plan=self.plan).first()
        self.assertIsNotNone(order)
        self.assertEqual(order.status, 'created')
        self.assertEqual(order.amount, 3499.00)

    def test_payment_verification_success_creates_enrollment(self):
        self.client.login(username='student_payer@example.com', password='TestPassword@123')
        
        # Create an initial pending order
        order = Order.objects.create(
            student=self.user,
            plan=self.plan,
            domain=self.domain,
            razorpay_order_id='order_mock_test12345',
            amount=self.plan.price,
            status='created'
        )

        resp = self.client.post(reverse('payments:payment_verify'), {
            'razorpay_order_id': order.razorpay_order_id,
            'razorpay_payment_id': 'pay_mock_test99999',
            'razorpay_signature': 'valid_signature',
            'domain_id': self.domain.id,
        }, follow=True)

        self.assertEqual(resp.status_code, 200)
        self.assertRedirects(resp, reverse('payments:payment_history'))

        order.refresh_from_db()
        self.assertEqual(order.status, 'paid')
        self.assertEqual(order.razorpay_payment_id, 'pay_mock_test99999')

        # Check Enrollment created
        enrollment = Enrollment.objects.filter(student=self.user, plan=self.plan).first()
        self.assertIsNotNone(enrollment)
        self.assertTrue(enrollment.is_active)
        self.assertFalse(enrollment.is_expired())
        self.assertGreater(enrollment.days_left(), 170)
        self.assertEqual(enrollment.domain, self.domain)

    def test_payment_verification_invalid_signature_rejected(self):
        self.client.login(username='student_payer@example.com', password='TestPassword@123')
        
        order = Order.objects.create(
            student=self.user,
            plan=self.plan,
            domain=self.domain,
            razorpay_order_id='order_mock_fail12345',
            amount=self.plan.price,
            status='created'
        )

        resp = self.client.post(reverse('payments:payment_verify'), {
            'razorpay_order_id': order.razorpay_order_id,
            'razorpay_payment_id': 'pay_mock_test99999',
            'razorpay_signature': 'invalid_fraudulent_signature',
        }, follow=True)

        self.assertEqual(resp.status_code, 200)
        self.assertRedirects(resp, reverse('payments:payment_failed'))

        order.refresh_from_db()
        self.assertEqual(order.status, 'failed')
        self.assertFalse(Enrollment.objects.filter(student=self.user, plan=self.plan).exists())

    def test_payment_history_view(self):
        self.client.login(username='student_payer@example.com', password='TestPassword@123')
        
        # Create an active enrollment and order
        order = Order.objects.create(
            student=self.user,
            plan=self.plan,
            domain=self.domain,
            razorpay_order_id='order_mock_hist12345',
            razorpay_payment_id='pay_mock_hist99999',
            razorpay_signature='valid_signature',
            amount=self.plan.price,
            status='paid'
        )
        Enrollment.objects.create(
            student=self.user,
            plan=self.plan,
            domain=self.domain,
            order=order,
            start_date=timezone.now(),
            expiry_date=timezone.now() + timezone.timedelta(days=180),
            is_active=True
        )

        resp = self.client.get(reverse('payments:payment_history'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'order_mock_hist12345')
        self.assertContains(resp, 'Paid')
        self.assertContains(resp, 'Active Enrollment')
