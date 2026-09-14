import uuid
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta, date

from domains.models import Domain, Course
from internships.models import InternshipProgram
from certificates.models import Certificate, CertificateTemplate
from certificates.services import generate_certificate_pdf


class CertificateSystemTests(TestCase):
    def setUp(self):
        self.client = Client()

        # Domain & Course & Internship
        self.domain = Domain.objects.create(name='Web Development', slug='web-development', is_active=True)
        self.course = Course.objects.create(domain=self.domain, title='Modern Full-Stack Engineering', order=1)
        self.internship = InternshipProgram.objects.create(
            domain=self.domain, title='Web Development Virtual Internship', duration_weeks=4, is_active=True
        )

        # Users
        self.student = User.objects.create_user(
            username='yash_pandey', email='yash@example.com', first_name='Yash', last_name='Pandey', password='Password@123'
        )
        self.other_student = User.objects.create_user(
            username='other_student', email='other@example.com', password='Password@123'
        )
        self.staff_admin = User.objects.create_user(
            username='admin_staff', email='staff@example.com', password='Password@123', is_staff=True
        )

        # Certificate
        self.certificate = Certificate.objects.create(
            student=self.student,
            certificate_type='internship',
            related_internship=self.internship,
            track_title='Web Development',
            duration_text='1ST JUNE 2025 – 1ST JULY 2025',
            issue_date=date(2026, 10, 10),
            is_verified=True,
        )

    # 1. Model Logic
    def test_certificate_model_creation_and_credential_id(self):
        self.assertIsNotNone(self.certificate.certificate_id)
        self.assertTrue(self.certificate.credential_id.startswith('NXV'))
        self.assertEqual(self.certificate.get_recipient_name(), 'Yash Pandey')
        self.assertEqual(self.certificate.get_domain_name(), 'Web Development')
        self.assertIn(str(self.certificate.certificate_id), self.certificate.get_verification_url())

    def test_pdf_generation_service(self):
        pdf_bytes = generate_certificate_pdf(self.certificate, save_to_model=True)
        self.assertIsNotNone(pdf_bytes)
        self.assertGreater(len(pdf_bytes), 1000)

        self.certificate.refresh_from_db()
        self.assertTrue(bool(self.certificate.pdf_file))
        self.assertTrue(self.certificate.pdf_file.name.endswith('.pdf'))

    # 2. Student Portal & Download
    def test_student_list_unauthenticated_redirect(self):
        response = self.client.get(reverse('certificates:student_list'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)

    def test_student_list_view(self):
        self.client.force_login(self.student)
        response = self.client.get(reverse('certificates:student_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Web Development')
        self.assertContains(response, self.certificate.credential_id)

    def test_student_download_authorized(self):
        self.client.force_login(self.student)
        url = reverse('certificates:download', kwargs={'certificate_id': str(self.certificate.certificate_id)})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertIn('attachment', response['Content-Disposition'])

    def test_other_student_cannot_download(self):
        self.client.force_login(self.other_student)
        url = reverse('certificates:download', kwargs={'certificate_id': str(self.certificate.certificate_id)})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('certificates:student_list'), response.url)

    def test_staff_can_download_any_certificate(self):
        self.client.force_login(self.staff_admin)
        url = reverse('certificates:download', kwargs={'certificate_id': str(self.certificate.certificate_id)})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')

    # 3. Public Verification Endpoint (No Login Required)
    def test_public_verification_with_uuid(self):
        url = reverse('certificates:public_verify', kwargs={'certificate_id': str(self.certificate.certificate_id)})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['is_valid'])
        self.assertContains(response, 'Verified Nexivo Technology Credential')
        self.assertContains(response, 'Yash Pandey')
        self.assertContains(response, self.certificate.credential_id)

    def test_public_verification_with_credential_id_query(self):
        url = f"{reverse('certificates:public_verify_query')}?id={self.certificate.credential_id}"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['is_valid'])
        self.assertContains(response, 'Yash Pandey')

    def test_public_verification_with_invalid_uuid(self):
        random_uuid = str(uuid.uuid4())
        url = reverse('certificates:public_verify', kwargs={'certificate_id': random_uuid})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['is_valid'])
        self.assertContains(response, 'Certificate Not Found or Invalid')

    def test_public_verification_revoked_certificate(self):
        self.certificate.is_verified = False
        self.certificate.save()

        url = reverse('certificates:public_verify', kwargs={'certificate_id': str(self.certificate.certificate_id)})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['is_valid'])
        self.assertContains(response, 'Certificate Not Found or Invalid')

    # 4. Admin Management Console
    def test_admin_routes_require_staff(self):
        self.client.force_login(self.student)
        response = self.client.get(reverse('dashboard_admin:certificate_list'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('dashboard'), response.url)

    def test_admin_certificate_list_view(self):
        self.client.force_login(self.staff_admin)
        response = self.client.get(reverse('dashboard_admin:certificate_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.certificate.credential_id)
        self.assertContains(response, 'Yash Pandey')

    def test_admin_issue_certificate(self):
        self.client.force_login(self.staff_admin)
        url = reverse('dashboard_admin:certificate_issue')

        post_data = {
            'student': self.other_student.id,
            'certificate_type': 'course_completion',
            'related_course': self.course.id,
            'track_title': 'Full-Stack Engineering',
            'duration_text': '8 Weeks (Self-Paced)',
            'issue_date': '2026-10-15',
            'is_verified': True,
        }
        response = self.client.post(url, post_data)
        self.assertEqual(response.status_code, 302)

        new_cert = Certificate.objects.filter(student=self.other_student).first()
        self.assertIsNotNone(new_cert)
        self.assertEqual(new_cert.certificate_type, 'course_completion')
        self.assertEqual(new_cert.track_title, 'Full-Stack Engineering')
        self.assertTrue(bool(new_cert.pdf_file))

    def test_admin_toggle_verify_status(self):
        self.client.force_login(self.staff_admin)
        url = reverse('dashboard_admin:certificate_toggle_verify', kwargs={'cert_id': self.certificate.id})

        self.assertTrue(self.certificate.is_verified)
        response = self.client.post(url)
        self.assertEqual(response.status_code, 302)

        self.certificate.refresh_from_db()
        self.assertFalse(self.certificate.is_verified)

        # Toggle back
        response = self.client.post(url)
        self.certificate.refresh_from_db()
        self.assertTrue(self.certificate.is_verified)
