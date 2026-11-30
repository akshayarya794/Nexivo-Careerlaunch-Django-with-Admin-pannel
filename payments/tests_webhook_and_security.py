import datetime
import hashlib
import hmac
import json

from django.test import TestCase, Client, override_settings
from django.urls import reverse
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.management import call_command

from domains.models import Domain
from payments.models import Plan, Order, Enrollment, WebhookEvent, Refund
from payments.services import fulfill_order, process_refund

TEST_WEBHOOK_SECRET = "test_webhook_secret_key_12345"


@override_settings(RAZORPAY_WEBHOOK_SECRET=TEST_WEBHOOK_SECRET)
class RazorpayWebhookSecurityTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.student = User.objects.create_user(
            username='webhook_student',
            email='webhook_student@example.com',
            password='Password@123'
        )
        self.other_student = User.objects.create_user(
            username='other_student',
            email='other_student@example.com',
            password='Password@123'
        )
        self.domain = Domain.objects.create(name='Data Science', slug='data-science')
        self.plan = Plan.objects.create(
            name='Pro Career Plan',
            slug='pro-career-plan',
            price=4999.00,
            duration_days=180,
            is_active=True
        )
        self.order = Order.objects.create(
            student=self.student,
            plan=self.plan,
            domain=self.domain,
            razorpay_order_id='order_wh_test_123',
            amount=4999.00,
            currency='INR',
            status='created'
        )

    def _generate_signature(self, body_bytes):
        return hmac.new(
            TEST_WEBHOOK_SECRET.encode('utf-8'),
            body_bytes,
            hashlib.sha256
        ).hexdigest()

    def test_webhook_missing_signature_rejected(self):
        url = reverse('payments:razorpay_webhook')
        payload = json.dumps({'event': 'order.paid'}).encode('utf-8')
        response = self.client.post(url, data=payload, content_type='application/json')
        self.assertEqual(response.status_code, 400)
        self.assertIn("Missing webhook signature", response.content.decode())

    def test_webhook_invalid_signature_rejected(self):
        url = reverse('payments:razorpay_webhook')
        payload = json.dumps({'event': 'order.paid'}).encode('utf-8')
        response = self.client.post(
            url,
            data=payload,
            content_type='application/json',
            HTTP_X_RAZORPAY_SIGNATURE='invalid_tampered_signature_hex'
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Invalid webhook signature", response.content.decode())

    def test_webhook_valid_order_paid_provisions_enrollment(self):
        url = reverse('payments:razorpay_webhook')
        payload_dict = {
            'event': 'order.paid',
            'event_id': 'evt_order_paid_001',
            'payload': {
                'order': {
                    'entity': {
                        'id': self.order.razorpay_order_id,
                        'amount': 499900,
                        'currency': 'INR',
                        'status': 'paid'
                    }
                },
                'payment': {
                    'entity': {
                        'id': 'pay_wh_confirmed_999',
                        'order_id': self.order.razorpay_order_id,
                        'amount': 499900,
                        'currency': 'INR',
                        'status': 'captured'
                    }
                }
            }
        }
        body_bytes = json.dumps(payload_dict).encode('utf-8')
        signature = self._generate_signature(body_bytes)

        response = self.client.post(
            url,
            data=body_bytes,
            content_type='application/json',
            HTTP_X_RAZORPAY_SIGNATURE=signature
        )
        self.assertEqual(response.status_code, 200)

        # Order must transition to paid
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'paid')
        self.assertEqual(self.order.razorpay_payment_id, 'pay_wh_confirmed_999')

        # Enrollment must be created
        enrollment = Enrollment.objects.filter(student=self.student, plan=self.plan).first()
        self.assertIsNotNone(enrollment)
        self.assertTrue(enrollment.is_active)
        self.assertFalse(enrollment.is_expired())

        # WebhookEvent record must be saved as processed
        event_record = WebhookEvent.objects.filter(event_id='evt_order_paid_001').first()
        self.assertIsNotNone(event_record)
        self.assertEqual(event_record.status, 'processed')

    def test_webhook_idempotency_duplicate_event_does_not_extend_duration(self):
        url = reverse('payments:razorpay_webhook')
        payload_dict = {
            'event': 'order.paid',
            'event_id': 'evt_duplicate_002',
            'payload': {
                'order': {'entity': {'id': self.order.razorpay_order_id, 'amount': 499900, 'currency': 'INR'}},
                'payment': {'entity': {'id': 'pay_dup_001', 'order_id': self.order.razorpay_order_id, 'amount': 499900}}
            }
        }
        body_bytes = json.dumps(payload_dict).encode('utf-8')
        signature = self._generate_signature(body_bytes)

        # First delivery
        resp1 = self.client.post(url, data=body_bytes, content_type='application/json', HTTP_X_RAZORPAY_SIGNATURE=signature)
        self.assertEqual(resp1.status_code, 200)

        enrollment = Enrollment.objects.get(student=self.student, plan=self.plan)
        initial_expiry = enrollment.expiry_date

        # Second delivery (replay with same event_id)
        resp2 = self.client.post(url, data=body_bytes, content_type='application/json', HTTP_X_RAZORPAY_SIGNATURE=signature)
        self.assertEqual(resp2.status_code, 200)
        self.assertIn("already processed", resp2.content.decode())

        # Third delivery (simulating separate event_id for already-paid order)
        payload_dict['event_id'] = 'evt_duplicate_003'
        body_bytes3 = json.dumps(payload_dict).encode('utf-8')
        sig3 = self._generate_signature(body_bytes3)
        resp3 = self.client.post(url, data=body_bytes3, content_type='application/json', HTTP_X_RAZORPAY_SIGNATURE=sig3)
        self.assertEqual(resp3.status_code, 200)

        enrollment.refresh_from_db()
        # Expiry date must not have been double-extended
        self.assertEqual(enrollment.expiry_date, initial_expiry)
        # Total enrollments count must remain 1
        self.assertEqual(Enrollment.objects.filter(student=self.student, plan=self.plan).count(), 1)

    def test_webhook_rejects_amount_mismatch(self):
        url = reverse('payments:razorpay_webhook')
        payload_dict = {
            'event': 'order.paid',
            'event_id': 'evt_mismatch_003',
            'payload': {
                'order': {'entity': {'id': self.order.razorpay_order_id, 'amount': 100000, 'currency': 'INR'}},
                'payment': {'entity': {'id': 'pay_cheap_001', 'order_id': self.order.razorpay_order_id, 'amount': 100000}}
            }
        }
        body_bytes = json.dumps(payload_dict).encode('utf-8')
        signature = self._generate_signature(body_bytes)

        response = self.client.post(url, data=body_bytes, content_type='application/json', HTTP_X_RAZORPAY_SIGNATURE=signature)
        self.assertEqual(response.status_code, 200)

        self.order.refresh_from_db()
        self.assertNotEqual(self.order.status, 'paid')
        self.assertFalse(Enrollment.objects.filter(student=self.student, plan=self.plan).exists())

        event_record = WebhookEvent.objects.get(event_id='evt_mismatch_003')
        self.assertEqual(event_record.status, 'failed')
        self.assertIn('Amount mismatch', event_record.error_message)

    def test_webhook_payment_failed_marks_order_failed(self):
        url = reverse('payments:razorpay_webhook')
        payload_dict = {
            'event': 'payment.failed',
            'event_id': 'evt_fail_004',
            'payload': {
                'payment': {'entity': {'order_id': self.order.razorpay_order_id, 'status': 'failed'}}
            }
        }
        body_bytes = json.dumps(payload_dict).encode('utf-8')
        signature = self._generate_signature(body_bytes)

        response = self.client.post(url, data=body_bytes, content_type='application/json', HTTP_X_RAZORPAY_SIGNATURE=signature)
        self.assertEqual(response.status_code, 200)

        self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'failed')

    def test_webhook_refund_created_deactivates_enrollment(self):
        # Fulfill order first
        fulfill_order(self.order, razorpay_payment_id='pay_to_refund_123')
        enrollment = Enrollment.objects.get(student=self.student, plan=self.plan)
        self.assertTrue(enrollment.is_active)

        url = reverse('payments:razorpay_webhook')
        payload_dict = {
            'event': 'refund.created',
            'event_id': 'evt_refund_005',
            'payload': {
                'refund': {
                    'entity': {
                        'id': 'rfnd_gateway_111',
                        'payment_id': 'pay_to_refund_123',
                        'amount': 499900,
                        'notes': {'reason': 'Customer requested cancellation'}
                    }
                }
            }
        }
        body_bytes = json.dumps(payload_dict).encode('utf-8')
        signature = self._generate_signature(body_bytes)

        response = self.client.post(url, data=body_bytes, content_type='application/json', HTTP_X_RAZORPAY_SIGNATURE=signature)
        self.assertEqual(response.status_code, 200)

        self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'refunded')

        enrollment.refresh_from_db()
        self.assertFalse(enrollment.is_active)

        refund = Refund.objects.filter(gateway_refund_id='rfnd_gateway_111').first()
        self.assertIsNotNone(refund)
        self.assertEqual(refund.amount, 4999.00)


class BrowserCallbackAndServicesTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.student = User.objects.create_user(
            username='callback_student', email='cb@example.com', password='Password@123'
        )
        self.other_student = User.objects.create_user(
            username='attacker_student', email='att@example.com', password='Password@123'
        )
        self.domain = Domain.objects.create(name='Cybersecurity', slug='cybersecurity')
        self.plan = Plan.objects.create(
            name='Standard Plan', price=2999.00, duration_days=90, is_active=True
        )
        self.order = Order.objects.create(
            student=self.student,
            plan=self.plan,
            domain=self.domain,
            razorpay_order_id='order_mock_cb_12345',
            amount=2999.00,
            currency='INR',
            status='created'
        )

    def test_browser_callback_duplicate_submission_does_not_extend_duration(self):
        self.client.login(username='callback_student', password='Password@123')

        url = reverse('payments:payment_verify')
        data = {
            'razorpay_order_id': self.order.razorpay_order_id,
            'razorpay_payment_id': 'pay_mock_cb_99999',
            'razorpay_signature': 'valid_signature',
            'domain_id': self.domain.id,
        }

        # First callback submission
        resp1 = self.client.post(url, data, follow=True)
        self.assertEqual(resp1.status_code, 200)

        enrollment = Enrollment.objects.get(student=self.student, plan=self.plan)
        initial_expiry = enrollment.expiry_date

        # Second callback submission (e.g. user reloaded page)
        resp2 = self.client.post(url, data, follow=True)
        self.assertEqual(resp2.status_code, 200)

        enrollment.refresh_from_db()
        self.assertEqual(enrollment.expiry_date, initial_expiry)

    def test_cross_student_cannot_verify_another_students_order(self):
        self.client.login(username='attacker_student', password='Password@123')

        url = reverse('payments:payment_verify')
        data = {
            'razorpay_order_id': self.order.razorpay_order_id,
            'razorpay_payment_id': 'pay_mock_spoofed',
            'razorpay_signature': 'valid_signature',
        }
        # Student B attempting to verify Student A's order returns 404
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 404)

    def test_server_calculates_price_during_checkout(self):
        self.client.login(username='callback_student', password='Password@123')

        url = reverse('payments:checkout', kwargs={'plan_id': self.plan.id}) + '?price=1.00&amount=10'
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

        # Internal Order created in DB must reflect plan.price (2999.00), not the query param
        new_order = Order.objects.filter(student=self.student, status='created').exclude(id=self.order.id).first()
        self.assertIsNotNone(new_order)
        self.assertEqual(new_order.amount, 2999.00)
        self.assertEqual(new_order.currency, 'INR')

    def test_reconcile_payments_command_executes_safely(self):
        # Create an old pending order
        old_order = Order.objects.create(
            student=self.student,
            plan=self.plan,
            domain=self.domain,
            razorpay_order_id='order_old_pending_001',
            amount=2999.00,
            status='created'
        )
        old_order.created_at = timezone.now() - datetime.timedelta(hours=2)
        old_order.save()

        # Run command without raising errors
        call_command('reconcile_payments', minutes=60)
        self.assertTrue(Order.objects.filter(id=old_order.id).exists())

