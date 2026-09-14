from django.test import TestCase, Client
from django.urls import reverse
from django.core.files.base import ContentFile
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from domains.models import Domain, Course, Module
from materials.models import StudyMaterial
from payments.models import Plan, Enrollment


class StudyMaterialsFlowTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.domain = Domain.objects.create(name='Data Science', slug='data-science')
        self.course1 = Course.objects.create(domain=self.domain, title='Python 101')
        self.course2 = Course.objects.create(domain=self.domain, title='SQL 101')

        self.mat1 = StudyMaterial.objects.create(
            course=self.course1,
            title='Python Fundamentals Cheatsheet',
            file=ContentFile(b"%PDF-1.4 sample", name='python_notes.pdf')
        )
        self.mat2 = StudyMaterial.objects.create(
            course=self.course2,
            title='SQL Join Operations Guide',
            file=ContentFile(b"%PDF-1.4 sample", name='sql_guide.pdf')
        )

        # Other domain to test isolation
        self.other_domain = Domain.objects.create(name='Cybersecurity', slug='cybersecurity')
        self.other_course = Course.objects.create(domain=self.other_domain, title='Ethical Hacking')
        self.other_mat = StudyMaterial.objects.create(
            course=self.other_course,
            title='Network Security Guide',
            file=ContentFile(b"%PDF-1.4 sample", name='sec.pdf')
        )

        # Users
        self.enrolled_user = User.objects.create_user(
            username='datascience_student',
            email='student@example.com',
            password='Password@123'
        )
        self.plan = Plan.objects.create(
            name='Basic Plan',
            price=999,
            duration_days=180
        )
        self.enrollment = Enrollment.objects.create(
            student=self.enrolled_user,
            plan=self.plan,
            domain=self.domain,
            expiry_date=timezone.now() + timedelta(days=90),
            is_active=True
        )

        self.non_enrolled_user = User.objects.create_user(
            username='explorer_student',
            email='explorer@example.com',
            password='Password@123'
        )

    def test_unauthenticated_user_redirected_to_login(self):
        resp = self.client.get(reverse('materials:material_list'))
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse('login'), resp.get('Location'))

    def test_non_enrolled_user_redirected_to_plans(self):
        self.client.login(username='explorer_student', password='Password@123')
        resp = self.client.get(reverse('materials:material_list'))
        self.assertEqual(resp.status_code, 302)
        self.assertRedirects(resp, reverse('payments:plans'))

    def test_material_list_view_enrolled_domain_only(self):
        self.client.login(username='datascience_student', password='Password@123')
        resp = self.client.get(reverse('materials:material_list'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Python Fundamentals Cheatsheet')
        self.assertContains(resp, 'SQL Join Operations Guide')
        # Does not show other domain's material
        self.assertNotContains(resp, 'Network Security Guide')

    def test_material_list_filtered_by_course(self):
        self.client.login(username='datascience_student', password='Password@123')
        resp = self.client.get(reverse('materials:material_list') + f'?course={self.course1.id}')
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Python Fundamentals Cheatsheet')
        self.assertNotContains(resp, 'SQL Join Operations Guide')

    def test_material_list_search_query(self):
        self.client.login(username='datascience_student', password='Password@123')
        resp = self.client.get(reverse('materials:material_list') + '?search=Join')
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'SQL Join Operations Guide')
        self.assertNotContains(resp, 'Python Fundamentals Cheatsheet')
