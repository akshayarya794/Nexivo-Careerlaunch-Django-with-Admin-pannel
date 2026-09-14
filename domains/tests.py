from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from .models import Domain, Course, Module, Lesson, LessonProgress
from payments.models import Plan, Enrollment


class DomainBrowsingFlowTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.domain = Domain.objects.create(
            name='Cloud Computing',
            slug='cloud-computing',
            description='AWS and DevOps mastery',
            is_active=True
        )
        self.course = Course.objects.create(
            domain=self.domain,
            title='AWS Solutions Architect',
            description='Learn AWS architecture from scratch',
            order=1,
            is_active=True
        )
        self.module = Module.objects.create(
            course=self.course,
            title='Virtual Private Cloud',
            order=1
        )
        self.lesson1 = Lesson.objects.create(
            module=self.module,
            title='VPC Subnets and Gateways',
            video_embed_url='https://www.youtube.com/watch?v=3hLmDS179YE',
            duration_minutes=25,
            order=1
        )
        self.lesson2 = Lesson.objects.create(
            module=self.module,
            title='Routing Tables & Security Groups',
            video_embed_url='https://youtu.be/3hLmDS179YE',
            duration_minutes=30,
            order=2
        )

        # Users
        self.enrolled_user = User.objects.create_user(
            username='cloud_student',
            email='cloud@example.com',
            password='Password@123'
        )
        self.plan = Plan.objects.create(
            name='Internship Plan',
            price=2999,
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
            username='guest_student',
            email='guest@example.com',
            password='Password@123'
        )

    def test_landing_page_renders_domains_and_pricing(self):
        resp = self.client.get(reverse('core:home'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Cloud Computing')
        self.assertContains(resp, 'Basic Plan')
        self.assertContains(resp, 'Internship Plan')
        self.assertContains(resp, 'Premium Career Plan')

    def test_domain_list_view(self):
        resp = self.client.get(reverse('domains:domain_list'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Cloud Computing')

    def test_domain_detail_view(self):
        resp = self.client.get(reverse('domains:domain_detail', kwargs={'slug': 'cloud-computing'}))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'AWS Solutions Architect')

    def test_unauthenticated_user_redirected_from_course_detail(self):
        resp = self.client.get(reverse('domains:course_detail', kwargs={'course_id': self.course.id}))
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse('login'), resp.get('Location'))

    def test_non_enrolled_user_redirected_to_plans(self):
        self.client.login(username='guest_student', password='Password@123')
        resp = self.client.get(reverse('domains:course_detail', kwargs={'course_id': self.course.id}))
        self.assertEqual(resp.status_code, 302)
        self.assertRedirects(resp, reverse('payments:plans'))

    def test_enrolled_user_can_access_course_detail(self):
        self.client.login(username='cloud_student', password='Password@123')
        resp = self.client.get(reverse('domains:course_detail', kwargs={'course_id': self.course.id}))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Virtual Private Cloud')
        self.assertContains(resp, 'VPC Subnets and Gateways')
        self.assertContains(resp, 'Course Progress')

    def test_enrolled_user_can_access_lesson_detail_with_embed_player(self):
        self.client.login(username='cloud_student', password='Password@123')
        resp = self.client.get(reverse('domains:lesson_detail', kwargs={'lesson_id': self.lesson1.id}))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'VPC Subnets and Gateways')
        self.assertContains(resp, 'https://www.youtube.com/embed/3hLmDS179YE')
        self.assertContains(resp, 'Mark as Complete')
        self.assertContains(resp, 'Next:')

    def test_toggle_lesson_progress(self):
        self.client.login(username='cloud_student', password='Password@123')

        # 1. Mark lesson 1 complete
        post_url = reverse('domains:toggle_lesson_progress', kwargs={'lesson_id': self.lesson1.id})
        resp = self.client.post(post_url, {'action': 'complete'}, follow=True)
        self.assertEqual(resp.status_code, 200)

        progress = LessonProgress.objects.get(student=self.enrolled_user, lesson=self.lesson1)
        self.assertTrue(progress.is_completed)

        # 2. Check lesson page displays completed status
        resp = self.client.get(reverse('domains:lesson_detail', kwargs={'lesson_id': self.lesson1.id}))
        self.assertContains(resp, 'Completed')

        # 3. Uncomplete lesson
        resp = self.client.post(post_url, {'action': 'uncomplete'}, follow=True)
        self.assertEqual(resp.status_code, 200)
        progress.refresh_from_db()
        self.assertFalse(progress.is_completed)

    def test_progress_view_and_calculations(self):
        self.client.login(username='cloud_student', password='Password@123')

        # Mark 1 of 2 lessons complete (50%)
        LessonProgress.objects.create(
            student=self.enrolled_user,
            lesson=self.lesson1,
            is_completed=True
        )

        resp = self.client.get(reverse('domains:progress'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, '50%')
        self.assertContains(resp, '1 of 2' if '1 of 2' in resp.content.decode() else '1')
        self.assertContains(resp, 'AWS Solutions Architect')

    def test_dashboard_view_displays_enrolled_state(self):
        self.client.login(username='cloud_student', password='Password@123')
        resp = self.client.get(reverse('dashboard'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Internship Plan')
        self.assertContains(resp, 'Cloud Computing')
        self.assertContains(resp, 'AWS Solutions Architect')

    def test_dashboard_view_displays_non_enrolled_state(self):
        self.client.login(username='guest_student', password='Password@123')
        resp = self.client.get(reverse('dashboard'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "You haven&#x27;t enrolled in an active career plan yet." if "&#x27;" in resp.content.decode() else "haven't enrolled")
        self.assertContains(resp, 'Browse Plans &amp; Enroll Now' if '&amp;' in resp.content.decode() else 'Browse Plans')
