from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from django.utils import timezone
from django.db.models import ProtectedError
from django.core.files.uploadedfile import SimpleUploadedFile
from datetime import timedelta, date

from domains.models import Domain
from payments.models import Plan, Enrollment
from internships.models import InternshipProgram, Task, ProjectSubmission


class InternshipFlowTests(TestCase):
    def setUp(self):
        self.client = Client()

        # Domains
        self.domain = Domain.objects.create(name='AI/ML', slug='ai-ml', is_active=True)

        # Plans
        self.basic_plan = Plan.objects.create(name='Basic Plan', price=1499, duration_days=90, is_active=True)
        self.internship_plan = Plan.objects.create(name='Internship Plan', price=3499, duration_days=180, is_active=True)

        # Users
        self.intern_user = User.objects.create_user(
            username='intern_student', email='intern@example.com', password='Password@123'
        )
        self.basic_user = User.objects.create_user(
            username='basic_student', email='basic@example.com', password='Password@123'
        )
        self.staff_user = User.objects.create_user(
            username='mentor_staff', email='staff@example.com', password='Password@123', is_staff=True
        )

        # Enrollments
        self.intern_enrollment = Enrollment.objects.create(
            student=self.intern_user,
            plan=self.internship_plan,
            domain=self.domain,
            expiry_date=timezone.now() + timedelta(days=90),
            is_active=True
        )
        self.basic_enrollment = Enrollment.objects.create(
            student=self.basic_user,
            plan=self.basic_plan,
            domain=self.domain,
            expiry_date=timezone.now() + timedelta(days=90),
            is_active=True
        )

        # Program & Tasks
        self.program = InternshipProgram.objects.create(
            domain=self.domain,
            title='AI Engineering Virtual Internship',
            description='End-to-end ML engineering internship',
            duration_weeks=4,
            is_active=True
        )
        self.task1 = Task.objects.create(
            internship_program=self.program,
            week_number=1,
            title='Data Preprocessing & EDA',
            description='Clean dataset and analyze outliers',
            resource_links='Pandas Docs | https://pandas.pydata.org',
            due_date=date.today() + timedelta(days=7),
            order=1
        )
        self.task2 = Task.objects.create(
            internship_program=self.program,
            week_number=2,
            title='Model Training & Cross-Validation',
            description='Train classifier and optimize hyperparameters',
            resource_links='Scikit-Learn | https://scikit-learn.org',
            due_date=date.today() + timedelta(days=14),
            order=2
        )

    # -------------------------------------------------------------
    # 1. Model & Cascade Safety Tests
    # -------------------------------------------------------------
    def test_project_submission_protect_cascade(self):
        """PRD Section 10.2: ProjectSubmission has PROTECT on task & program."""
        submission = ProjectSubmission.objects.create(
            student=self.intern_user,
            task=self.task1,
            internship_program=self.program,
            submission_type='url',
            link_url='https://github.com/intern/project1',
            status='pending'
        )

        # Attempting to delete task directly must raise ProtectedError
        with self.assertRaises(ProtectedError):
            self.task1.delete()

    def test_delete_safety_helper_methods(self):
        """PRD Section 10.2: can_hard_delete is False when active students or submissions exist."""
        self.assertGreater(self.program.get_active_enrolled_count(), 0)
        self.assertFalse(self.program.can_hard_delete())

        # An unassigned empty program can be hard deleted
        empty_domain = Domain.objects.create(name='Empty Track', slug='empty-track')
        empty_program = InternshipProgram.objects.create(
            domain=empty_domain,
            title='Unassigned Track',
            description='No students',
            duration_weeks=2
        )
        self.assertEqual(empty_program.get_active_enrolled_count(), 0)
        self.assertEqual(empty_program.get_submissions_count(), 0)
        self.assertTrue(empty_program.can_hard_delete())

    # -------------------------------------------------------------
    # 2. Student Side Access & Submissions
    # -------------------------------------------------------------
    def test_unauthenticated_user_redirected_to_login(self):
        resp = self.client.get(reverse('internships:internship_home'))
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse('login'), resp.get('Location'))

    def test_basic_plan_student_shown_upgrade_notice(self):
        self.client.login(username='basic_student', password='Password@123')
        resp = self.client.get(reverse('internships:internship_home'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Unlock Weekly Internship Deliverables &amp; Mentor Reviews' if '&amp;' in resp.content.decode() else 'Unlock Weekly Internship Deliverables')
        self.assertContains(resp, 'Upgrade to Internship Plan')

    def test_internship_plan_student_accesses_internship_home(self):
        self.client.login(username='intern_student', password='Password@123')
        resp = self.client.get(reverse('internships:internship_home'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'AI Engineering Virtual Internship')
        self.assertContains(resp, 'Data Preprocessing &amp; EDA' if '&amp;' in resp.content.decode() else 'Data Preprocessing')
        self.assertContains(resp, 'Start Task')

    def test_task_detail_view(self):
        self.client.login(username='intern_student', password='Password@123')
        resp = self.client.get(reverse('internships:task_detail', kwargs={'task_id': self.task1.id}))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Data Preprocessing &amp; EDA' if '&amp;' in resp.content.decode() else 'Data Preprocessing')
        self.assertContains(resp, 'Submit Your Deliverable')
        self.assertContains(resp, 'https://pandas.pydata.org')

    def test_student_submits_project_via_url(self):
        self.client.login(username='intern_student', password='Password@123')
        submit_url = reverse('internships:task_submit', kwargs={'task_id': self.task1.id})
        resp = self.client.post(submit_url, {
            'submission_type': 'url',
            'link_url': 'https://github.com/student/ai-project',
            'submission_content': 'Implemented outlier detection and imputation.',
        }, follow=True)

        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'submitted successfully')

        submission = ProjectSubmission.objects.get(student=self.intern_user, task=self.task1)
        self.assertEqual(submission.status, 'pending')
        self.assertEqual(submission.link_url, 'https://github.com/student/ai-project')

    def test_student_submits_project_via_file_upload(self):
        self.client.login(username='intern_student', password='Password@123')
        submit_url = reverse('internships:task_submit', kwargs={'task_id': self.task2.id})
        test_file = SimpleUploadedFile("project.zip", b"fake zip content", content_type="application/zip")

        resp = self.client.post(submit_url, {
            'submission_type': 'file',
            'file': test_file,
            'submission_content': 'Attached full codebase in ZIP format.',
        }, follow=True)

        self.assertEqual(resp.status_code, 200)
        submission = ProjectSubmission.objects.get(student=self.intern_user, task=self.task2)
        self.assertEqual(submission.status, 'pending')
        self.assertTrue(bool(submission.file))

    # -------------------------------------------------------------
    # 3. Admin Side CRUD & Review Flow
    # -------------------------------------------------------------
    def test_non_staff_blocked_from_admin_portal(self):
        self.client.login(username='intern_student', password='Password@123')
        resp = self.client.get(reverse('dashboard_admin:admin_dashboard'))
        self.assertEqual(resp.status_code, 302)
        self.assertRedirects(resp, reverse('dashboard'))

    def test_staff_accesses_admin_portal(self):
        self.client.login(username='mentor_staff', password='Password@123')
        resp = self.client.get(reverse('dashboard_admin:admin_dashboard'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Administration &amp; Review Console' if '&amp;' in resp.content.decode() else 'Administration & Review')

    def test_admin_creates_internship_program(self):
        self.client.login(username='mentor_staff', password='Password@123')
        create_url = reverse('dashboard_admin:internship_create')
        resp = self.client.post(create_url, {
            'domain': self.domain.id,
            'title': 'New Deep Learning Program',
            'description': 'PyTorch and Transformers',
            'duration_weeks': 6,
            'is_active': True,
        }, follow=True)

        self.assertEqual(resp.status_code, 200)
        self.assertTrue(InternshipProgram.objects.filter(title='New Deep Learning Program').exists())

    def test_admin_edits_internship_program(self):
        self.client.login(username='mentor_staff', password='Password@123')
        edit_url = reverse('dashboard_admin:internship_edit', kwargs={'program_id': self.program.id})
        resp = self.client.post(edit_url, {
            'domain': self.domain.id,
            'title': 'AI Engineering Virtual Internship (Updated)',
            'description': 'Updated description',
            'duration_weeks': 8,
            'is_active': True,
        }, follow=True)

        self.assertEqual(resp.status_code, 200)
        self.program.refresh_from_db()
        self.assertEqual(self.program.title, 'AI Engineering Virtual Internship (Updated)')
        self.assertEqual(self.program.duration_weeks, 8)

    def test_admin_adds_task_to_program(self):
        self.client.login(username='mentor_staff', password='Password@123')
        add_task_url = reverse('dashboard_admin:task_create', kwargs={'program_id': self.program.id})
        resp = self.client.post(add_task_url, {
            'week_number': 3,
            'title': 'Neural Network Pipeline',
            'description': 'Implement multi-layer perceptron',
            'resource_links': 'PyTorch | https://pytorch.org',
            'order': 3,
        }, follow=True)

        self.assertEqual(resp.status_code, 200)
        self.assertTrue(Task.objects.filter(title='Neural Network Pipeline').exists())

    def test_admin_reviews_submission_with_feedback_and_score(self):
        # Student creates submission
        submission = ProjectSubmission.objects.create(
            student=self.intern_user,
            task=self.task1,
            internship_program=self.program,
            submission_type='url',
            link_url='https://github.com/intern/data-cleaning',
            status='pending'
        )

        # Admin reviews submission
        self.client.login(username='mentor_staff', password='Password@123')
        review_url = reverse('dashboard_admin:submission_review', kwargs={'submission_id': submission.id})
        resp = self.client.post(review_url, {
            'action': 'approved',
            'status': 'approved',
            'score': 92,
            'mentor_feedback': 'Exceptional data imputation and thorough unit tests. Approved!',
        }, follow=True)

        self.assertEqual(resp.status_code, 200)
        submission.refresh_from_db()
        self.assertEqual(submission.status, 'approved')
        self.assertEqual(submission.score, 92)
        self.assertEqual(submission.reviewed_by, self.staff_user)
        self.assertIn('Exceptional data imputation', submission.mentor_feedback)

        # Confirm student sees feedback inline
        self.client.login(username='intern_student', password='Password@123')
        task_resp = self.client.get(reverse('internships:task_detail', kwargs={'task_id': self.task1.id}))
        self.assertContains(task_resp, 'Exceptional data imputation')
        self.assertContains(task_resp, 'Score: 92/100')
        self.assertContains(task_resp, 'Approved')

    # -------------------------------------------------------------
    # 4. Delete-Safety Rule Tests (PRD Section 10.2)
    # -------------------------------------------------------------
    def test_delete_safety_rule_blocks_hard_delete_with_active_students(self):
        """Active enrolled students exist -> hard delete must be blocked and offer archive."""
        self.client.login(username='mentor_staff', password='Password@123')
        delete_url = reverse('dashboard_admin:internship_delete', kwargs={'program_id': self.program.id})

        # GET request renders safeguard warning
        resp = self.client.get(delete_url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Hard Delete Blocked')
        self.assertContains(resp, 'Archive Program')

        # POST with delete action is blocked
        resp_post = self.client.post(delete_url, {'action': 'delete'}, follow=True)
        self.assertContains(resp_post, 'Hard delete blocked!')
        self.assertTrue(InternshipProgram.objects.filter(id=self.program.id).exists())

        # POST with archive action archives the program (is_active=False)
        resp_archive = self.client.post(delete_url, {'action': 'archive'}, follow=True)
        self.assertEqual(resp_archive.status_code, 200)
        self.program.refresh_from_db()
        self.assertFalse(self.program.is_active)

    def test_delete_safety_rule_allows_hard_delete_when_no_students(self):
        """Zero students and zero submissions -> hard delete allowed."""
        empty_domain = Domain.objects.create(name='DevOps', slug='devops')
        empty_program = InternshipProgram.objects.create(
            domain=empty_domain,
            title='Temporary Test Track',
            description='Test',
            duration_weeks=1
        )
        task = Task.objects.create(
            internship_program=empty_program,
            week_number=1,
            title='Sample Task',
            description='Test'
        )

        self.client.login(username='mentor_staff', password='Password@123')
        delete_url = reverse('dashboard_admin:internship_delete', kwargs={'program_id': empty_program.id})

        resp = self.client.get(delete_url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Confirm Permanent Deletion')

        resp_post = self.client.post(delete_url, {'action': 'delete'}, follow=True)
        self.assertEqual(resp_post.status_code, 200)
        self.assertFalse(InternshipProgram.objects.filter(id=empty_program.id).exists())
        self.assertFalse(Task.objects.filter(id=task.id).exists())
