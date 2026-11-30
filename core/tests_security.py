import os
import shutil
import tempfile
from datetime import timedelta

from django.test import TestCase, Client, override_settings
from django.urls import reverse
from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.exceptions import ValidationError
from django.utils import timezone

from domains.models import Domain, Course, Module, Lesson
from domains.validators import validate_video_embed_url
from domains.templatetags.video_tags import to_embed_url
from materials.models import StudyMaterial
from career_services.models import ResumeReview
from internships.models import InternshipProgram, Task, ProjectSubmission
from payments.models import Plan, Enrollment

TEMP_MEDIA_DIR = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEMP_MEDIA_DIR)
class SecurityMediaAccessTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA_DIR, ignore_errors=True)

    def setUp(self):
        self.client = Client()

        # Users
        self.student_a = User.objects.create_user(
            username='student_a', email='student_a@example.com', password='Password@123'
        )
        self.student_b = User.objects.create_user(
            username='student_b', email='student_b@example.com', password='Password@123'
        )
        self.staff_user = User.objects.create_user(
            username='staff_user', email='staff@example.com', password='Password@123', is_staff=True
        )

        # Domain and Course
        self.domain_ai = Domain.objects.create(name='Artificial Intelligence', slug='ai')
        self.domain_web = Domain.objects.create(name='Web Development', slug='web-dev')
        self.course_ai = Course.objects.create(domain=self.domain_ai, title='AI Foundations')

        # Plan and Enrollment
        self.plan = Plan.objects.create(name='Pro Plan', price=4999, duration_days=90)
        self.enrollment_a = Enrollment.objects.create(
            student=self.student_a,
            plan=self.plan,
            domain=self.domain_ai,
            expiry_date=timezone.now() + timedelta(days=60),
            is_active=True
        )

        # Study Material
        self.material = StudyMaterial.objects.create(
            course=self.course_ai,
            title='AI Neural Nets Guide',
            file=ContentFile(b"%PDF-1.4 Neural Networks Guide Content", name='ai_guide.pdf')
        )

        # Resume Review for Student A
        self.resume_review = ResumeReview.objects.create(
            student=self.student_a,
            resume_file=ContentFile(b"%PDF-1.4 Student A Original Resume", name='resume_a.pdf'),
            reviewed_resume_file=ContentFile(b"%PDF-1.4 Student A Reviewed Resume", name='resume_a_reviewed.pdf'),
            target_role='ML Engineer'
        )

        # Internship Program, Task and Submission for Student A
        self.internship_prog = InternshipProgram.objects.create(
            domain=self.domain_ai,
            title='AI Research Intern',
            duration_weeks=8
        )
        self.task = Task.objects.create(
            internship_program=self.internship_prog,
            title='Build PyTorch Classifier',
            description='Build a classifier',
            order=1
        )
        self.submission = ProjectSubmission.objects.create(
            student=self.student_a,
            task=self.task,
            internship_program=self.internship_prog,
            submission_type='file',
            file=ContentFile(b"ZIP_ARCHIVE_MOCK_DATA", name='student_a_code.zip'),
            submission_content='Submission for Task 1'
        )

        # Create public dummy files in media root
        public_icon_dir = os.path.join(TEMP_MEDIA_DIR, 'domain_icons')
        os.makedirs(public_icon_dir, exist_ok=True)
        with open(os.path.join(public_icon_dir, 'ai_icon.png'), 'wb') as f:
            f.write(b'\x89PNG\r\n\x1a\n\x00dummy_png_bytes')

    def test_unauthenticated_direct_media_study_material_rejected(self):
        rel_path = self.material.file.name
        response = self.client.get(f'/media/{rel_path}')
        self.assertEqual(response.status_code, 403)

    def test_unauthenticated_direct_media_resume_rejected(self):
        rel_path = self.resume_review.resume_file.name
        response = self.client.get(f'/media/{rel_path}')
        self.assertEqual(response.status_code, 403)

    def test_unauthenticated_direct_media_submission_rejected(self):
        rel_path = self.submission.file.name
        response = self.client.get(f'/media/{rel_path}')
        self.assertEqual(response.status_code, 403)

    def test_direct_media_public_domain_icon_accessible(self):
        response = self.client.get('/media/domain_icons/ai_icon.png')
        self.assertEqual(response.status_code, 200)

    def test_enrolled_student_direct_media_study_material_accessible(self):
        self.client.login(username='student_a', password='Password@123')
        rel_path = self.material.file.name
        response = self.client.get(f'/media/{rel_path}')
        self.assertEqual(response.status_code, 200)

    def test_unenrolled_student_direct_media_study_material_forbidden(self):
        self.client.login(username='student_b', password='Password@123')
        rel_path = self.material.file.name
        response = self.client.get(f'/media/{rel_path}')
        self.assertEqual(response.status_code, 403)

    def test_student_b_direct_media_student_a_resume_forbidden(self):
        self.client.login(username='student_b', password='Password@123')
        rel_path = self.resume_review.resume_file.name
        response = self.client.get(f'/media/{rel_path}')
        self.assertEqual(response.status_code, 403)

    def test_student_b_direct_media_student_a_submission_forbidden(self):
        self.client.login(username='student_b', password='Password@123')
        rel_path = self.submission.file.name
        response = self.client.get(f'/media/{rel_path}')
        self.assertEqual(response.status_code, 403)

    def test_staff_direct_media_access_permitted(self):
        self.client.login(username='staff_user', password='Password@123')
        resume_path = self.resume_review.resume_file.name
        submission_path = self.submission.file.name
        self.assertEqual(self.client.get(f'/media/{resume_path}').status_code, 200)
        self.assertEqual(self.client.get(f'/media/{submission_path}').status_code, 200)


@override_settings(MEDIA_ROOT=TEMP_MEDIA_DIR)
class SecureDownloadEndpointsTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA_DIR, ignore_errors=True)

    def setUp(self):
        self.client = Client()

        self.student_a = User.objects.create_user(
            username='student_a2', email='student_a2@example.com', password='Password@123'
        )
        self.student_b = User.objects.create_user(
            username='student_b2', email='student_b2@example.com', password='Password@123'
        )
        self.staff_user = User.objects.create_user(
            username='staff_user2', email='staff2@example.com', password='Password@123', is_staff=True
        )

        self.domain = Domain.objects.create(name='Cloud Computing', slug='cloud')
        self.course = Course.objects.create(domain=self.domain, title='AWS Architecture')
        self.plan = Plan.objects.create(name='Pro Plan', price=4999, duration_days=90)
        self.enrollment = Enrollment.objects.create(
            student=self.student_a,
            plan=self.plan,
            domain=self.domain,
            expiry_date=timezone.now() + timedelta(days=60),
            is_active=True
        )

        self.material = StudyMaterial.objects.create(
            course=self.course,
            title='AWS VPC Architecture Guide',
            file=ContentFile(b"%PDF-1.4 VPC Content", name='vpc_guide.pdf')
        )

        self.resume_review = ResumeReview.objects.create(
            student=self.student_a,
            resume_file=ContentFile(b"%PDF-1.4 Resume Data", name='my_resume.pdf'),
            reviewed_resume_file=ContentFile(b"%PDF-1.4 Reviewed Resume Data", name='my_resume_rev.pdf'),
            target_role='Cloud Engineer'
        )

        self.internship_prog = InternshipProgram.objects.create(
            domain=self.domain,
            title='Cloud Intern',
            duration_weeks=6
        )
        self.task = Task.objects.create(
            internship_program=self.internship_prog,
            title='Deploy Terraform Stack',
            description='Deploy a terraform stack',
            order=1
        )
        self.submission = ProjectSubmission.objects.create(
            student=self.student_a,
            task=self.task,
            internship_program=self.internship_prog,
            submission_type='file',
            file=ContentFile(b"ZIP_OF_TERRAFORM_CODE", name='terraform.zip'),
            submission_content='All modules included'
        )

    # Study Materials Download Endpoint
    def test_material_download_anonymous_redirects_to_login(self):
        url = reverse('materials:material_download', kwargs={'material_id': self.material.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.get('Location'))

    def test_material_download_unenrolled_forbidden(self):
        self.client.login(username='student_b2', password='Password@123')
        url = reverse('materials:material_download', kwargs={'material_id': self.material.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)

    def test_material_download_enrolled_returns_attachment(self):
        self.client.login(username='student_a2', password='Password@123')
        url = reverse('materials:material_download', kwargs={'material_id': self.material.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertIn('attachment;', response.headers.get('Content-Disposition', ''))

    def test_material_download_staff_permitted(self):
        self.client.login(username='staff_user2', password='Password@123')
        url = reverse('materials:material_download', kwargs={'material_id': self.material.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

    # Resume Download Endpoint
    def test_resume_download_anonymous_redirects_to_login(self):
        url = reverse('career_services:resume_download', kwargs={'review_id': self.resume_review.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.get('Location'))

    def test_resume_download_other_student_forbidden(self):
        self.client.login(username='student_b2', password='Password@123')
        url = reverse('career_services:resume_download', kwargs={'review_id': self.resume_review.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)

    def test_resume_download_owner_permitted(self):
        self.client.login(username='student_a2', password='Password@123')
        url = reverse('career_services:resume_download', kwargs={'review_id': self.resume_review.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertIn('attachment;', response.headers.get('Content-Disposition', ''))

    def test_resume_download_reviewed_file_owner_permitted(self):
        self.client.login(username='student_a2', password='Password@123')
        url = reverse('career_services:resume_download', kwargs={'review_id': self.resume_review.id}) + '?file=reviewed'
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertIn('attachment;', response.headers.get('Content-Disposition', ''))

    def test_resume_download_staff_permitted(self):
        self.client.login(username='staff_user2', password='Password@123')
        url = reverse('career_services:resume_download', kwargs={'review_id': self.resume_review.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

    # Internship Submission Download Endpoint
    def test_submission_download_anonymous_redirects_to_login(self):
        url = reverse('internships:submission_download', kwargs={'submission_id': self.submission.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.get('Location'))

    def test_submission_download_other_student_forbidden(self):
        self.client.login(username='student_b2', password='Password@123')
        url = reverse('internships:submission_download', kwargs={'submission_id': self.submission.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)

    def test_submission_download_owner_permitted(self):
        self.client.login(username='student_a2', password='Password@123')
        url = reverse('internships:submission_download', kwargs={'submission_id': self.submission.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertIn('attachment;', response.headers.get('Content-Disposition', ''))

    def test_submission_download_staff_permitted(self):
        self.client.login(username='staff_user2', password='Password@123')
        url = reverse('internships:submission_download', kwargs={'submission_id': self.submission.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)


class SessionDeactivationSecurityTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='active_student', email='active@example.com', password='Password@123'
        )

    def test_deactivated_user_with_active_session_is_rejected_on_subsequent_request(self):
        login_success = self.client.login(username='active_student', password='Password@123')
        self.assertTrue(login_success)

        # Authenticated access succeeds
        resp1 = self.client.get(reverse('dashboard'))
        self.assertEqual(resp1.status_code, 200)

        # Administrator deactivates user
        self.user.is_active = False
        self.user.save()

        # Immediate next request with the existing session must be rejected and redirected to login
        resp2 = self.client.get(reverse('dashboard'))
        self.assertEqual(resp2.status_code, 302)
        self.assertIn('/login/', resp2.get('Location'))


class LessonVideoEmbedValidationTests(TestCase):
    def setUp(self):
        self.domain = Domain.objects.create(name='DevOps', slug='devops')
        self.course = Course.objects.create(domain=self.domain, title='Kubernetes in Action')
        self.module = Module.objects.create(course=self.course, title='Module 1: Pods & Services')

    def test_valid_youtube_urls_pass_validation(self):
        valid_urls = [
            'https://www.youtube.com/watch?v=F5mRW0jo-U4',
            'https://youtube.com/watch?v=F5mRW0jo-U4',
            'https://youtu.be/F5mRW0jo-U4',
            'https://www.youtube.com/embed/F5mRW0jo-U4',
            'https://www.youtube-nocookie.com/embed/F5mRW0jo-U4',
        ]
        for url in valid_urls:
            lesson = Lesson(module=self.module, title='Test Lesson', video_embed_url=url)
            try:
                lesson.clean()
            except ValidationError as e:
                self.fail(f"Valid URL '{url}' unexpectedly failed validation: {e}")

    def test_valid_vimeo_urls_pass_validation(self):
        valid_urls = [
            'https://vimeo.com/12345678',
            'https://www.vimeo.com/12345678',
            'https://player.vimeo.com/video/12345678',
        ]
        for url in valid_urls:
            lesson = Lesson(module=self.module, title='Test Lesson', video_embed_url=url)
            try:
                lesson.clean()
            except ValidationError as e:
                self.fail(f"Valid Vimeo URL '{url}' unexpectedly failed validation: {e}")

    def test_insecure_http_rejected(self):
        insecure_url = 'http://www.youtube.com/watch?v=F5mRW0jo-U4'
        lesson = Lesson(module=self.module, title='Test Lesson', video_embed_url=insecure_url)
        with self.assertRaises(ValidationError) as ctx:
            lesson.clean()
        self.assertIn("HTTPS", str(ctx.exception))

    def test_unapproved_host_rejected(self):
        unapproved_urls = [
            'https://malicious-site.com/video.mp4',
            'https://evil-youtube.com/watch?v=123',
            'https://dailymotion.com/video/x123',
        ]
        for url in unapproved_urls:
            lesson = Lesson(module=self.module, title='Test Lesson', video_embed_url=url)
            with self.assertRaises(ValidationError):
                lesson.clean()

    def test_javascript_scheme_rejected(self):
        bad_url = 'javascript:alert(1)'
        lesson = Lesson(module=self.module, title='Test Lesson', video_embed_url=bad_url)
        with self.assertRaises(ValidationError):
            lesson.clean()

    def test_blank_embed_url_allowed(self):
        lesson = Lesson(module=self.module, title='Reading Lesson', video_embed_url='')
        try:
            lesson.clean()
        except ValidationError as e:
            self.fail(f"Blank URL unexpectedly raised validation error: {e}")

    def test_to_embed_url_template_filter(self):
        # YouTube watch URL -> embed URL
        self.assertIn(
            'youtube.com/embed/F5mRW0jo-U4',
            to_embed_url('https://www.youtube.com/watch?v=F5mRW0jo-U4')
        )
        # YouTube youtu.be -> embed URL
        self.assertIn(
            'youtube.com/embed/F5mRW0jo-U4',
            to_embed_url('https://youtu.be/F5mRW0jo-U4')
        )
        # Vimeo -> player URL
        self.assertEqual(
            'https://player.vimeo.com/video/12345678',
            to_embed_url('https://vimeo.com/12345678')
        )
        # Unapproved or malicious URL returns empty string
        self.assertEqual('', to_embed_url('https://malicious.com/exploit'))
        self.assertEqual('', to_embed_url('javascript:alert(1)'))
        self.assertEqual('', to_embed_url(''))
