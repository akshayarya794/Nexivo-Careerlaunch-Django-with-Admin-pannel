from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta

from domains.models import Domain
from payments.models import Plan, Enrollment
from live_classes.models import LiveClass


class LiveClassModelAndStudentViewTests(TestCase):
    def setUp(self):
        self.client = Client()

        # Domains
        self.web_domain = Domain.objects.create(name='Web Development', slug='web-development', is_active=True)
        self.data_domain = Domain.objects.create(name='Data Science', slug='data-science', is_active=True)

        # Plans
        self.basic_plan = Plan.objects.create(name='Basic Plan', price=1499, duration_days=90, is_active=True)
        self.internship_plan = Plan.objects.create(name='Internship Plan', price=3499, duration_days=180, is_active=True)

        # Users
        self.student_intern = User.objects.create_user(
            username='intern_student', email='intern@example.com', password='Password@123'
        )
        self.student_basic = User.objects.create_user(
            username='basic_student', email='basic@example.com', password='Password@123'
        )
        self.student_no_plan = User.objects.create_user(
            username='noplan_student', email='noplan@example.com', password='Password@123'
        )
        self.staff_admin = User.objects.create_user(
            username='admin_staff', email='staff@example.com', password='Password@123', is_staff=True
        )

        # Enrollments
        self.enrollment_intern = Enrollment.objects.create(
            student=self.student_intern,
            plan=self.internship_plan,
            domain=self.web_domain,
            expiry_date=timezone.now() + timedelta(days=90),
            is_active=True
        )
        self.enrollment_basic = Enrollment.objects.create(
            student=self.student_basic,
            plan=self.basic_plan,
            domain=self.web_domain,
            expiry_date=timezone.now() + timedelta(days=90),
            is_active=True
        )

        # Live Classes
        self.now = timezone.now()

        # Class 1: Live right now (scheduled 5 mins ago, 60 mins duration) -> Joinable!
        self.class_live_now = LiveClass.objects.create(
            domain=self.web_domain,
            title='Real-Time Web Sockets Masterclass',
            mentor_name='Alex Rivera',
            scheduled_datetime=self.now - timedelta(minutes=5),
            duration_minutes=60,
            meeting_link='https://meet.google.com/live-now-123',
            is_completed=False,
        )

        # Class 2: Scheduled 3 hours in future -> NOT joinable yet
        self.class_future = LiveClass.objects.create(
            domain=self.web_domain,
            title='Deploying Next.js to AWS ECS',
            mentor_name='Priya Sharma',
            scheduled_datetime=self.now + timedelta(hours=3),
            duration_minutes=90,
            meeting_link='https://meet.google.com/future-class-456',
            is_completed=False,
        )

        # Class 3: Past completed class with recording
        self.class_past = LiveClass.objects.create(
            domain=self.web_domain,
            title='Intro to PostgreSQL Indexing',
            mentor_name='Vikram Singh',
            scheduled_datetime=self.now - timedelta(days=3),
            duration_minutes=60,
            meeting_link='https://meet.google.com/past-class-789',
            recording_url='https://www.youtube.com/watch?v=dQw4w9WgXcQ',
            is_completed=True,
        )

    # 1. Model Logic Tests
    def test_is_joinable_timing_window(self):
        """Verify join button opens exactly 10 minutes prior and stays open through session."""
        now = timezone.now()

        # 15 minutes before scheduled -> NOT joinable
        class_future_15m = LiveClass(
            scheduled_datetime=now + timedelta(minutes=15),
            duration_minutes=60,
            is_completed=False
        )
        self.assertFalse(class_future_15m.is_joinable())

        # 8 minutes before scheduled -> IS joinable (inside the 10m window)
        class_upcoming_8m = LiveClass(
            scheduled_datetime=now + timedelta(minutes=8),
            duration_minutes=60,
            is_completed=False
        )
        self.assertTrue(class_upcoming_8m.is_joinable())

        # Mid-session (scheduled 20m ago, 60m duration) -> IS joinable
        class_ongoing = LiveClass(
            scheduled_datetime=now - timedelta(minutes=20),
            duration_minutes=60,
            is_completed=False
        )
        self.assertTrue(class_ongoing.is_joinable())

        # Completed flag set -> NEVER joinable
        class_completed = LiveClass(
            scheduled_datetime=now - timedelta(minutes=5),
            duration_minutes=60,
            is_completed=True
        )
        self.assertFalse(class_completed.is_joinable())

    def test_time_status_strings(self):
        self.assertEqual(self.class_past.time_status(), "Completed")
        self.assertEqual(self.class_live_now.time_status(), "Live Now")
        self.assertIn("Starts in", self.class_future.time_status())

    # 2. Student Portal Access & Gating Tests
    def test_unauthenticated_redirect(self):
        url = reverse('live_classes:live_class_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.url)

    def test_student_without_enrollment_redirects_to_plans(self):
        self.client.force_login(self.student_no_plan)
        url = reverse('live_classes:live_class_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('payments:plans'), response.url)

    def test_basic_plan_student_sees_upgrade_prompt(self):
        self.client.force_login(self.student_basic)
        url = reverse('live_classes:live_class_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['is_basic_plan_only'])
        self.assertContains(response, 'Tier Upgrade Required')
        self.assertContains(response, 'Unlock Live Interactive Classes')

    def test_internship_plan_student_accesses_classes(self):
        self.client.force_login(self.student_intern)
        url = reverse('live_classes:live_class_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['is_basic_plan_only'])

        # Check classes appear
        self.assertContains(response, 'Real-Time Web Sockets Masterclass')
        self.assertContains(response, 'Deploying Next.js to AWS ECS')
        self.assertContains(response, 'Intro to PostgreSQL Indexing')

        # Live Now session has active join button
        self.assertContains(response, 'LIVE NOW')
        self.assertContains(response, 'Join Live Class Now')
        self.assertContains(response, self.class_live_now.meeting_link)

        # Future session has disabled/locked join button
        self.assertContains(response, 'Join link opens 10m before start')

        # Past session has recording link
        self.assertContains(response, 'Watch Recording')
        self.assertContains(response, self.class_past.recording_url)


class LiveClassAdminCRUDTests(TestCase):
    def setUp(self):
        self.client = Client()

        self.domain = Domain.objects.create(name='Data Science', slug='data-science', is_active=True)

        self.staff_admin = User.objects.create_user(
            username='admin_staff', email='staff@example.com', password='Password@123', is_staff=True
        )
        self.regular_user = User.objects.create_user(
            username='regular_user', email='regular@example.com', password='Password@123'
        )

        self.live_class = LiveClass.objects.create(
            domain=self.domain,
            title='Pandas and NumPy Deep Dive',
            mentor_name='Pooja Verma',
            scheduled_datetime=timezone.now() + timedelta(days=2),
            duration_minutes=60,
            meeting_link='https://meet.google.com/test-link',
            is_completed=False,
        )

    def test_admin_routes_require_staff(self):
        self.client.force_login(self.regular_user)
        url = reverse('dashboard_admin:live_class_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('dashboard'), response.url)

    def test_admin_live_class_list_view(self):
        self.client.force_login(self.staff_admin)
        url = reverse('dashboard_admin:live_class_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Pandas and NumPy Deep Dive')
        self.assertContains(response, 'Pooja Verma')

    def test_admin_create_live_class(self):
        self.client.force_login(self.staff_admin)
        url = reverse('dashboard_admin:live_class_create')

        future_dt = (timezone.now() + timedelta(days=4)).strftime('%Y-%m-%dT%H:%M')
        post_data = {
            'domain': self.domain.id,
            'title': 'Machine Learning Model Deployment on AWS Lambda',
            'mentor_name': 'Karan Gupta',
            'scheduled_datetime': future_dt,
            'duration_minutes': 90,
            'meeting_link': 'https://meet.google.com/new-class-xyz',
            'description': 'Serverless inference architecture and container packaging.',
            'recording_url': '',
        }

        response = self.client.post(url, post_data)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(LiveClass.objects.filter(title='Machine Learning Model Deployment on AWS Lambda').exists())

    def test_admin_edit_live_class(self):
        self.client.force_login(self.staff_admin)
        url = reverse('dashboard_admin:live_class_edit', args=[self.live_class.id])

        scheduled_dt = self.live_class.scheduled_datetime.strftime('%Y-%m-%dT%H:%M')
        post_data = {
            'domain': self.domain.id,
            'title': 'Pandas and NumPy Deep Dive — UPDATED',
            'mentor_name': 'Pooja Verma',
            'scheduled_datetime': scheduled_dt,
            'duration_minutes': 75,
            'meeting_link': 'https://meet.google.com/updated-link',
            'recording_url': 'https://youtu.be/sample-recording',
            'is_completed': True,
        }

        response = self.client.post(url, post_data)
        self.assertEqual(response.status_code, 302)

        self.live_class.refresh_from_db()
        self.assertEqual(self.live_class.title, 'Pandas and NumPy Deep Dive — UPDATED')
        self.assertEqual(self.live_class.duration_minutes, 75)
        self.assertEqual(self.live_class.recording_url, 'https://youtu.be/sample-recording')
        self.assertTrue(self.live_class.is_completed)

    def test_admin_toggle_complete(self):
        self.client.force_login(self.staff_admin)
        url = reverse('dashboard_admin:live_class_toggle_complete', args=[self.live_class.id])

        self.assertFalse(self.live_class.is_completed)
        response = self.client.post(url)
        self.assertEqual(response.status_code, 302)

        self.live_class.refresh_from_db()
        self.assertTrue(self.live_class.is_completed)

        # Toggle back
        response = self.client.post(url)
        self.assertEqual(response.status_code, 302)
        self.live_class.refresh_from_db()
        self.assertFalse(self.live_class.is_completed)

    def test_admin_delete_live_class(self):
        self.client.force_login(self.staff_admin)
        url = reverse('dashboard_admin:live_class_delete', args=[self.live_class.id])

        # GET confirmation page
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Confirm Live Class Deletion')

        # POST to delete
        response = self.client.post(url)
        self.assertEqual(response.status_code, 302)
        self.assertFalse(LiveClass.objects.filter(id=self.live_class.id).exists())
