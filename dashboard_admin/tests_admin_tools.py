import json
from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from django.utils import timezone
from django.core import mail
from datetime import timedelta

from domains.models import Domain, Course, Module, Lesson, LessonProgress
from payments.models import Plan, Order, Enrollment
from dashboard_admin.models import EmailBroadcastLog


class AdminToolsTests(TestCase):
    def setUp(self):
        self.client = Client()

        # Admin user
        self.admin = User.objects.create_superuser(
            username='admin_boss', email='admin@naxivo.com', password='adminpassword'
        )

        # Standard student users
        self.student1 = User.objects.create_user(
            username='aarav_sharma', first_name='Aarav', last_name='Sharma',
            email='aarav@example.com', password='password123'
        )
        self.student2 = User.objects.create_user(
            username='priya_patel', first_name='Priya', last_name='Patel',
            email='priya@example.com', password='password123'
        )
        self.student3 = User.objects.create_user(
            username='rohit_verma', first_name='Rohit', last_name='Verma',
            email='rohit@example.com', password='password123'
        )

        # Set profile attributes
        self.student1.profile.phone_number = '9876543210'
        self.student1.profile.college_name = 'IIT Delhi'
        self.student1.profile.save()

        # Domains
        self.domain_fs = Domain.objects.create(name='Full Stack Web Development', slug='full-stack')
        self.domain_da = Domain.objects.create(name='Data Analytics', slug='data-analytics')

        # Course, Module, Lessons
        self.course = Course.objects.create(domain=self.domain_fs, title='Python & Django Masterclass')
        self.module = Module.objects.create(course=self.course, title='Django Basics')
        self.lesson1 = Lesson.objects.create(module=self.module, title='Lesson 1: Intro', duration_minutes=15)
        self.lesson2 = Lesson.objects.create(module=self.module, title='Lesson 2: Models', duration_minutes=25)

        # Lesson progress for student1
        LessonProgress.objects.create(student=self.student1, lesson=self.lesson1, is_completed=True)

        # Plans
        self.plan_basic = Plan.objects.create(
            name='Basic Plan', slug='basic-plan', price=Decimal('1499.00'), duration_days=60, is_active=True
        )
        self.plan_intern = Plan.objects.create(
            name='Internship Plan', slug='internship-plan', price=Decimal('3499.00'), duration_days=90, is_active=True
        )
        self.plan_premium = Plan.objects.create(
            name='Premium Career Plan', slug='premium-career-plan', price=Decimal('6999.00'), duration_days=180, is_active=True
        )

        # Orders & Payments
        now = timezone.now()
        self.order1 = Order.objects.create(
            student=self.student1, plan=self.plan_basic, domain=self.domain_fs,
            razorpay_order_id='order_111', razorpay_payment_id='pay_111',
            amount=Decimal('1499.00'), status='paid', created_at=now
        )
        self.order2 = Order.objects.create(
            student=self.student2, plan=self.plan_premium, domain=self.domain_da,
            razorpay_order_id='order_222', razorpay_payment_id='pay_222',
            amount=Decimal('6999.00'), status='paid', created_at=now
        )
        self.order_failed = Order.objects.create(
            student=self.student3, plan=self.plan_basic, domain=self.domain_fs,
            razorpay_order_id='order_333', amount=Decimal('1499.00'), status='failed', created_at=now
        )

        # Enrollments
        self.enroll1 = Enrollment.objects.create(
            student=self.student1, plan=self.plan_basic, domain=self.domain_fs, order=self.order1,
            start_date=now, expiry_date=now + timedelta(days=60), is_active=True
        )
        self.enroll2 = Enrollment.objects.create(
            student=self.student2, plan=self.plan_premium, domain=self.domain_da, order=self.order2,
            start_date=now, expiry_date=now + timedelta(days=180), is_active=True
        )

    def test_unauthorized_access(self):
        # Unauthenticated redirects to login
        response = self.client.get(reverse('dashboard_admin:revenue_dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.url)

        # Authenticated non-staff redirected to student dashboard
        self.client.login(username='aarav_sharma', password='password123')
        response = self.client.get(reverse('dashboard_admin:revenue_dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/dashboard/', response.url)

    def test_revenue_analytics_dashboard(self):
        self.client.login(username='admin_boss', password='adminpassword')
        response = self.client.get(reverse('dashboard_admin:revenue_dashboard'))
        self.assertEqual(response.status_code, 200)

        # Check total revenue: 1499 + 6999 = 8498 (failed order 1499 excluded)
        self.assertEqual(response.context['total_revenue'], Decimal('8498.00'))
        self.assertEqual(response.context['total_paid_orders'], 2)
        self.assertEqual(response.context['paying_students_count'], 2)

        # Check Chart.js payloads
        plan_labels = json.loads(response.context['plan_chart_labels_json'])
        self.assertIn('Basic Plan', plan_labels)
        self.assertIn('Premium Career Plan', plan_labels)

        monthly_labels = json.loads(response.context['monthly_labels_json'])
        self.assertTrue(len(monthly_labels) >= 1)

        domain_labels = json.loads(response.context['domain_labels_json'])
        self.assertIn('Full Stack Web Development', domain_labels)
        self.assertIn('Data Analytics', domain_labels)

    def test_student_list_search_and_filters(self):
        self.client.login(username='admin_boss', password='adminpassword')

        # 1. Plain list
        response = self.client.get(reverse('dashboard_admin:student_list'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_count'], 3)

        # 2. Search by name
        response = self.client.get(reverse('dashboard_admin:student_list') + '?q=Aarav')
        self.assertEqual(response.context['total_count'], 1)
        self.assertContains(response, 'aarav_sharma')

        # 3. Search by college
        response = self.client.get(reverse('dashboard_admin:student_list') + '?q=Delhi')
        self.assertEqual(response.context['total_count'], 1)
        self.assertContains(response, 'IIT Delhi')

        # 4. Filter by domain
        response = self.client.get(reverse('dashboard_admin:student_list') + '?domain=full-stack')
        self.assertEqual(response.context['total_count'], 1)
        self.assertContains(response, 'aarav_sharma')

        # 5. Filter by plan
        response = self.client.get(reverse('dashboard_admin:student_list') + '?plan=premium-career-plan')
        self.assertEqual(response.context['total_count'], 1)
        self.assertContains(response, 'priya_patel')

        # 6. Filter by enrollment status (no_plan)
        response = self.client.get(reverse('dashboard_admin:student_list') + '?status=no_plan')
        self.assertEqual(response.context['total_count'], 1)
        self.assertContains(response, 'rohit_verma')

    def test_student_detail_view_360(self):
        self.client.login(username='admin_boss', password='adminpassword')
        response = self.client.get(reverse('dashboard_admin:student_detail', args=[self.student1.id]))
        self.assertEqual(response.status_code, 200)

        # Personal details
        self.assertContains(response, 'Aarav Sharma')
        self.assertContains(response, 'aarav@example.com')
        self.assertContains(response, 'IIT Delhi')

        # Progress calculation
        self.assertEqual(response.context['overall_progress'], 50)  # 1 of 2 lessons completed
        self.assertEqual(response.context['completed_lessons'], 1)

        # Enrollments and orders
        self.assertEqual(len(response.context['enrollments']), 1)
        self.assertEqual(len(response.context['orders']), 1)
        self.assertContains(response, 'order_111')

    def test_student_toggle_status(self):
        self.client.login(username='admin_boss', password='adminpassword')
        self.assertTrue(self.student1.is_active)

        # Deactivate
        response = self.client.post(reverse('dashboard_admin:student_toggle_status', args=[self.student1.id]))
        self.assertEqual(response.status_code, 302)
        self.student1.refresh_from_db()
        self.assertFalse(self.student1.is_active)

        # Activate back
        response = self.client.post(reverse('dashboard_admin:student_toggle_status', args=[self.student1.id]))
        self.assertEqual(response.status_code, 302)
        self.student1.refresh_from_db()
        self.assertTrue(self.student1.is_active)

        # Cannot deactivate admin self
        response = self.client.post(reverse('dashboard_admin:student_toggle_status', args=[self.admin.id]))
        self.assertEqual(response.status_code, 302)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_admin_email_broadcast_individual(self):
        self.client.login(username='admin_boss', password='adminpassword')
        mail.outbox.clear()

        response = self.client.post(reverse('dashboard_admin:email_broadcast'), {
            'recipient_segment': 'individual',
            'individual_email': 'aarav@example.com',
            'email_template': 'welcome',
            'subject': 'Hello {name}, Welcome to Naxivo!',
            'body': 'Dear {name}, your email is {email} and portal is {website}.'
        })
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('dashboard_admin:email_broadcast'))

        # Check email sent via outbox
        self.assertEqual(len(mail.outbox), 1)
        sent_msg = mail.outbox[0]
        self.assertIn('aarav@example.com', sent_msg.to)
        self.assertIn('Aarav Sharma', sent_msg.subject)
        self.assertIn('aarav@example.com', sent_msg.body)

        # Check broadcast log created
        log = EmailBroadcastLog.objects.first()
        self.assertIsNotNone(log)
        self.assertEqual(log.recipient_segment, 'individual')
        self.assertEqual(log.recipient_count, 1)

    def test_admin_email_broadcast_segment(self):
        self.client.login(username='admin_boss', password='adminpassword')
        mail.outbox.clear()

        # Send to basic_plan cohort (only student1 is on basic plan)
        response = self.client.post(reverse('dashboard_admin:email_broadcast'), {
            'recipient_segment': 'basic_plan',
            'email_template': 'task_checkin',
            'subject': 'Milestone Reminder for {name}',
            'body': 'Hi {name}, keep pushing on your {plan} coursework!'
        })
        self.assertEqual(response.status_code, 302)

        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['aarav@example.com'])
        self.assertIn('Basic Plan', mail.outbox[0].body)
