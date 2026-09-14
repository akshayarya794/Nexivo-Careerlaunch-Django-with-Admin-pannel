from django.test import TestCase, Client
from django.urls import reverse
from django.core.files.base import ContentFile
from domains.models import Domain, Course, Module
from materials.models import StudyMaterial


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

    def test_material_list_view_all(self):
        resp = self.client.get(reverse('materials:material_list'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Python Fundamentals Cheatsheet')
        self.assertContains(resp, 'SQL Join Operations Guide')

    def test_material_list_filtered_by_course(self):
        resp = self.client.get(reverse('materials:material_list') + f'?course={self.course1.id}')
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Python Fundamentals Cheatsheet')
        self.assertNotContains(resp, 'SQL Join Operations Guide')

    def test_material_list_search_query(self):
        resp = self.client.get(reverse('materials:material_list') + '?search=Join')
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'SQL Join Operations Guide')
        self.assertNotContains(resp, 'Python Fundamentals Cheatsheet')
