import os
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.files.uploadedfile import SimpleUploadedFile
from datetime import timedelta

from .models import ResumeReview, MockInterviewSlot
from domains.models import Domain
from payments.models import Plan, Enrollment


class CareerServicesModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='student_test', email='test@example.com', password='password123')
        self.mentor = User.objects.create_user(username='mentor_test', email='mentor@example.com', password='password123')
        self.domain = Domain.objects.create(name='Full Stack Web Development', slug='full-stack')

    def test_resume_review_model(self):
        resume_content = SimpleUploadedFile("sample_resume.pdf", b"%PDF-1.4 sample content", content_type="application/pdf")
        reviewed_content = SimpleUploadedFile("sample_resume_reviewed.pdf", b"%PDF-1.4 reviewed content", content_type="application/pdf")

        review = ResumeReview.objects.create(
            student=self.user,
            resume_file=resume_content,
            reviewed_resume_file=reviewed_content,
            target_role='Full Stack Developer',
            notes='Please focus on my Django and React projects.',
            status='completed',
            mentor_feedback='Excellent technical foundation. Quantify impact in experience section.',
            reviewed_by=self.mentor,
            reviewed_at=timezone.now()
        )

        self.assertIn("sample_resume", review.filename)
        self.assertIn("sample_resume_reviewed", review.reviewed_filename)
        self.assertTrue(review.is_completed)
        self.assertIn("Full Stack Developer", str(review))

    def test_mock_interview_slot_model_properties(self):
        future_time = timezone.now() + timedelta(days=2)
        past_time = timezone.now() - timedelta(days=2)

        upcoming_slot = MockInterviewSlot.objects.create(
            student=self.user,
            target_domain=self.domain,
            mentor_name='Mukesh Kumar',
            scheduled_datetime=future_time,
            meeting_link='https://meet.google.com/xyz-abcd-efg',
            status='scheduled'
        )

        self.assertTrue(upcoming_slot.is_upcoming)
        self.assertFalse(upcoming_slot.is_past)
        self.assertFalse(upcoming_slot.can_join)  # 2 days ahead, not within 15m window

        # Slot within join window (5 minutes from now)
        near_slot = MockInterviewSlot.objects.create(
            student=self.user,
            target_domain=self.domain,
            mentor_name='Mukesh Kumar',
            scheduled_datetime=timezone.now() + timedelta(minutes=5),
            meeting_link='https://meet.google.com/near-slot-link',
            status='scheduled'
        )
        self.assertTrue(near_slot.can_join)

        # Past completed slot
        past_slot = MockInterviewSlot.objects.create(
            student=self.user,
            target_domain=self.domain,
            mentor_name='Mukesh Kumar',
            scheduled_datetime=past_time,
            status='completed',
            feedback_notes='Strong candidate. Recommended for hire.'
        )
        self.assertTrue(past_slot.is_past)
        self.assertFalse(past_slot.is_upcoming)
        self.assertFalse(past_slot.can_join)


class CareerServicesGatingAndViewsTests(TestCase):
    def setUp(self):
        self.client = Client()

        # Users
        self.unregistered_user = User.objects.create_user(
            username='no_plan_user', email='no_plan@example.com', password='password123'
        )
        self.basic_user = User.objects.create_user(
            username='basic_user', email='basic@example.com', password='password123'
        )
        self.premium_user = User.objects.create_user(
            username='premium_user', email='premium@example.com', password='password123'
        )
        self.admin_user = User.objects.create_superuser(
            username='admin_user', email='admin@example.com', password='password123'
        )

        # Domain
        self.domain = Domain.objects.create(name='Data Analytics', slug='data-analytics')

        # Plans
        self.basic_plan = Plan.objects.create(
            name='Basic Plan',
            slug='basic-plan',
            price=1499.00,
            duration_days=60,
            features=['Course Access', 'Study Materials'],
            is_active=True
        )
        self.premium_plan = Plan.objects.create(
            name='Premium Career Plan',
            slug='premium-career-plan',
            price=6999.00,
            duration_days=180,
            features=['All Courses', 'Internship Tasks', '1-on-1 Resume Review', 'Mock Interviews'],
            is_active=True
        )

        # Enrollments
        now = timezone.now()
        Enrollment.objects.create(
            student=self.basic_user,
            plan=self.basic_plan,
            domain=self.domain,
            start_date=now,
            expiry_date=now + timedelta(days=60),
            is_active=True
        )
        Enrollment.objects.create(
            student=self.premium_user,
            plan=self.premium_plan,
            domain=self.domain,
            start_date=now,
            expiry_date=now + timedelta(days=180),
            is_active=True
        )

    def test_unauthenticated_access_redirects_to_login(self):
        response = self.client.get(reverse('career_services:hub'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.url)

    def test_user_without_enrollment_redirects_to_plans(self):
        self.client.login(username='no_plan_user', password='password123')
        response = self.client.get(reverse('career_services:hub'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('payments:plans'), response.url)

    def test_basic_plan_user_sees_upgrade_banner(self):
        self.client.login(username='basic_user', password='password123')
        response = self.client.get(reverse('career_services:hub'))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['is_premium_plan'])
        self.assertContains(response, "Fast-Track Your Tech Career with 1-on-1 Mentorship")
        self.assertContains(response, "Upgrade to Premium Career Plan")

    def test_basic_plan_user_blocked_from_resume_upload(self):
        self.client.login(username='basic_user', password='password123')
        # Attempt to upload resume
        test_file = SimpleUploadedFile("resume.pdf", b"%PDF-1.4 dummy resume", content_type="application/pdf")
        response = self.client.post(reverse('career_services:resume_upload'), {
            'resume_file': test_file,
            'target_role': 'Data Analyst'
        })
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('career_services:hub'))
        self.assertEqual(ResumeReview.objects.count(), 0)

    def test_premium_user_can_access_hub_and_upload_resume(self):
        self.client.login(username='premium_user', password='password123')
        response = self.client.get(reverse('career_services:hub'))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['is_premium_plan'])

        # Upload resume
        test_file = SimpleUploadedFile("valid_resume.pdf", b"%PDF-1.4 valid dummy resume content", content_type="application/pdf")
        response = self.client.post(reverse('career_services:resume_upload'), {
            'resume_file': test_file,
            'target_role': 'Senior Data Analyst',
            'notes': 'Looking for ATS score improvement.'
        })
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('career_services:hub'))

        # Verify DB record
        review = ResumeReview.objects.get(student=self.premium_user)
        self.assertEqual(review.target_role, 'Senior Data Analyst')
        self.assertEqual(review.status, 'pending')

    def test_resume_upload_validates_file_extension(self):
        self.client.login(username='premium_user', password='password123')
        # Upload unsupported file (e.g. .exe or .png)
        bad_file = SimpleUploadedFile("malware.exe", b"binary content", content_type="application/octet-stream")
        response = self.client.post(reverse('career_services:resume_upload'), {
            'resume_file': bad_file,
            'target_role': 'Hacker'
        })
        # Should stay on page or show validation error
        self.assertEqual(ResumeReview.objects.count(), 0)

    def test_premium_user_can_request_mock_interview(self):
        self.client.login(username='premium_user', password='password123')
        scheduled_dt = (timezone.now() + timedelta(days=3)).strftime('%Y-%m-%dT%H:%M')

        response = self.client.post(reverse('career_services:mock_interview_request'), {
            'target_domain': self.domain.id,
            'scheduled_datetime': scheduled_dt,
            'topics_or_focus': 'SQL Query Optimization and Pandas manipulation'
        })
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('career_services:hub'))

        slot = MockInterviewSlot.objects.get(student=self.premium_user)
        self.assertEqual(slot.status, 'requested')
        self.assertIn('SQL Query Optimization', slot.feedback_notes)


class CareerServicesAdminTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = User.objects.create_superuser(
            username='lead_mentor', email='mentor@naxivo.com', password='password123'
        )
        self.student = User.objects.create_user(
            username='student_rahul', email='rahul@example.com', password='password123'
        )
        self.domain = Domain.objects.create(name='Cloud Computing', slug='cloud')

        # Create a sample ResumeReview
        test_file = SimpleUploadedFile("rahul_cv.pdf", b"%PDF-1.4 content", content_type="application/pdf")
        self.review = ResumeReview.objects.create(
            student=self.student,
            resume_file=test_file,
            target_role='DevOps Engineer',
            notes='Please check my AWS certifications section.',
            status='pending'
        )

        # Create a sample MockInterviewSlot
        self.interview = MockInterviewSlot.objects.create(
            student=self.student,
            target_domain=self.domain,
            mentor_name='Mukesh Kumar',
            scheduled_datetime=timezone.now() + timedelta(days=1),
            meeting_link='https://meet.google.com/abc-defg-hij',
            status='scheduled'
        )

    def test_non_staff_cannot_access_admin_career_services(self):
        self.client.login(username='student_rahul', password='password123')
        response = self.client.get(reverse('dashboard_admin:career_services_dashboard'))
        # Should redirect with error
        self.assertEqual(response.status_code, 302)

    def test_admin_can_view_dashboard(self):
        self.client.login(username='lead_mentor', password='password123')
        response = self.client.get(reverse('dashboard_admin:career_services_dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Student Resume Review Queue")
        self.assertContains(response, "rahul_cv")
        self.assertContains(response, "Mukesh Kumar")

    def test_admin_can_review_resume_and_upload_annotated_version(self):
        self.client.login(username='lead_mentor', password='password123')
        annotated_file = SimpleUploadedFile("rahul_cv_annotated.pdf", b"%PDF-1.4 annotated feedback", content_type="application/pdf")

        response = self.client.post(
            reverse('dashboard_admin:admin_resume_review', args=[self.review.id]),
            {
                'status': 'completed',
                'reviewed_resume_file': annotated_file,
                'mentor_feedback': 'Great project list! Added annotations on Terraform and Docker achievements.'
            }
        )
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('dashboard_admin:career_services_dashboard'))

        self.review.refresh_from_db()
        self.assertEqual(self.review.status, 'completed')
        self.assertEqual(self.review.reviewed_by, self.admin)
        self.assertIsNotNone(self.review.reviewed_at)
        self.assertIn('Terraform and Docker', self.review.mentor_feedback)
        self.assertTrue(self.review.reviewed_resume_file)

    def test_admin_can_create_mock_interview_slot(self):
        self.client.login(username='lead_mentor', password='password123')
        slot_dt = (timezone.now() + timedelta(days=4)).strftime('%Y-%m-%dT%H:%M')

        response = self.client.post(
            reverse('dashboard_admin:admin_mock_interview_create'),
            {
                'student': self.student.id,
                'target_domain': self.domain.id,
                'mentor_name': 'Amit Verma (Senior Cloud Architect)',
                'scheduled_datetime': slot_dt,
                'meeting_link': 'https://meet.google.com/new-cloud-session',
                'status': 'scheduled',
                'feedback_notes': 'Session will cover AWS IAM, VPC, and Kubernetes deployments.'
            }
        )
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('dashboard_admin:career_services_dashboard'))

        new_slot = MockInterviewSlot.objects.filter(mentor_name__contains='Amit Verma').first()
        self.assertIsNotNone(new_slot)
        self.assertEqual(new_slot.student, self.student)
        self.assertEqual(new_slot.status, 'scheduled')

    def test_admin_can_edit_mock_interview_and_add_feedback(self):
        self.client.login(username='lead_mentor', password='password123')
        slot_dt = self.interview.scheduled_datetime.strftime('%Y-%m-%dT%H:%M')

        response = self.client.post(
            reverse('dashboard_admin:admin_mock_interview_edit', args=[self.interview.id]),
            {
                'student': self.student.id,
                'target_domain': self.domain.id,
                'mentor_name': 'Mukesh Kumar',
                'scheduled_datetime': slot_dt,
                'meeting_link': 'https://meet.google.com/abc-defg-hij',
                'status': 'completed',
                'feedback_notes': 'Scored 8.5/10. Excellent networking clarity and Linux debugging skills.'
            }
        )
        self.assertEqual(response.status_code, 302)
        self.interview.refresh_from_db()
        self.assertEqual(self.interview.status, 'completed')
        self.assertIn('8.5/10', self.interview.feedback_notes)

    def test_admin_can_delete_mock_interview_slot(self):
        self.client.login(username='lead_mentor', password='password123')
        slot_id = self.interview.id

        response = self.client.post(reverse('dashboard_admin:admin_mock_interview_delete', args=[slot_id]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(MockInterviewSlot.objects.filter(id=slot_id).exists())
