import os
import sys
import django

sys.path.insert(0, os.path.abspath('.'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'careerlaunch_project.settings')
django.setup()

from django.test import Client
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta, date
from domains.models import Domain
from payments.models import Plan, Enrollment
from internships.models import InternshipProgram, Task, ProjectSubmission

print("--- Starting End-to-End Internship Verification ---")
client = Client()

# 1. Admin setup
admin_user, _ = User.objects.get_or_create(
    username='e2e_admin',
    defaults={'email': 'admin@e2e.com', 'is_staff': True, 'is_superuser': True}
)
admin_user.set_password('AdminPass123!')
admin_user.is_staff = True
admin_user.save()

# 2. Student setup
student_user, _ = User.objects.get_or_create(
    username='e2e_student',
    defaults={'email': 'student@e2e.com'}
)
student_user.set_password('StudentPass123!')
student_user.save()

# Domain & Plan
domain, _ = Domain.objects.get_or_create(name='Cloud Computing', defaults={'slug': 'cloud-computing'})
plan, _ = Plan.objects.get_or_create(name='Internship Plan', defaults={'price': 3499, 'duration_days': 180})

# 3. Create a program as admin via POST to /dashboard-admin/internships/create/
client.login(username='e2e_admin', password='AdminPass123!')
create_resp = client.post('/dashboard-admin/internships/create/', {
    'domain': domain.id,
    'title': 'E2E Cloud Architecture Track',
    'description': 'End-to-End automated testing internship program',
    'duration_weeks': 4,
    'is_active': True,
}, follow=True)
assert create_resp.status_code == 200, f"Program creation failed: {create_resp.status_code}"

program = InternshipProgram.objects.get(title='E2E Cloud Architecture Track')
print(f"[OK] 1. Admin created program: '{program.title}' (ID: {program.id})")

# Add a weekly task as admin
task_resp = client.post(f'/dashboard-admin/internships/{program.id}/tasks/create/', {
    'week_number': 1,
    'title': 'Deploy High-Availability VPC',
    'description': 'Provision multi-AZ subnets and route tables',
    'resource_links': 'AWS Docs | https://aws.amazon.com',
    'order': 1,
}, follow=True)
assert task_resp.status_code == 200, f"Task creation failed: {task_resp.status_code}"
task = Task.objects.get(internship_program=program, week_number=1)
print(f"[OK] 2. Admin added weekly deliverable: '{task.title}' (Week {task.week_number})")

# 4. Enroll test student in the domain with Internship Plan
enrollment, _ = Enrollment.objects.get_or_create(
    student=student_user,
    defaults={
        'plan': plan,
        'domain': domain,
        'expiry_date': timezone.now() + timedelta(days=90),
        'is_active': True,
    }
)
enrollment.is_active = True
enrollment.expiry_date = timezone.now() + timedelta(days=90)
enrollment.save()
print(f"[OK] 3. Enrolled student '{student_user.username}' in domain '{domain.name}'")

# 5. Student logs in and submits project
client.login(username='e2e_student', password='StudentPass123!')
sub_resp = client.post(f'/internship/tasks/{task.id}/submit/', {
    'submission_type': 'url',
    'link_url': 'https://github.com/e2e-student/aws-vpc-architecture',
    'submission_content': 'Successfully deployed Terraform VPC script with NAT gateways and security groups.',
}, follow=True)
assert sub_resp.status_code == 200, f"Student submission failed: {sub_resp.status_code}"
submission = ProjectSubmission.objects.get(student=student_user, task=task)
assert submission.status == 'pending'
print(f"[OK] 4. Student submitted deliverable. Submission ID: {submission.id}, Status: '{submission.status}'")

# 6. Admin logs in and reviews the submission
client.login(username='e2e_admin', password='AdminPass123!')
review_resp = client.post(f'/dashboard-admin/submissions/{submission.id}/review/', {
    'action': 'approved',
    'status': 'approved',
    'score': 95,
    'mentor_feedback': 'Clean Terraform code, excellent modular structure. Approved with distinction!',
}, follow=True)
assert review_resp.status_code == 200, f"Admin review failed: {review_resp.status_code}"
submission.refresh_from_db()
assert submission.status == 'approved'
assert submission.score == 95
assert submission.reviewed_by == admin_user
print(f"[OK] 5. Admin reviewed submission: Status = '{submission.status}', Score = {submission.score}/100, Reviewer = '{submission.reviewed_by.username}'")

# Student sees approved deliverable and feedback
client.login(username='e2e_student', password='StudentPass123!')
student_page = client.get(f'/internship/tasks/{task.id}/')
assert b'Clean Terraform code' in student_page.content
assert b'95/100' in student_page.content
print(f"[OK] 6. Verified student sees inline mentor feedback and score on task detail page")

# 7. Admin attempts to delete the program with active student and submissions
client.login(username='e2e_admin', password='AdminPass123!')
delete_page = client.get(f'/dashboard-admin/internships/{program.id}/delete/')
assert b'Hard Delete Blocked' in delete_page.content
assert b'Archive Program' in delete_page.content
print(f"[OK] 7. Verified delete-safeguard triggered on GET: Hard delete blocked, Archive offered")

# POST delete action is rejected
blocked_post = client.post(f'/dashboard-admin/internships/{program.id}/delete/', {'action': 'delete'}, follow=True)
assert b'Hard delete blocked' in blocked_post.content
assert InternshipProgram.objects.filter(id=program.id).exists()
print(f"[OK] 8. Verified POST delete action is blocked; program remains intact in database")

# POST archive action archives the program (is_active=False)
archive_post = client.post(f'/dashboard-admin/internships/{program.id}/delete/', {'action': 'archive'}, follow=True)
program.refresh_from_db()
assert not program.is_active
print(f"[OK] 9. Verified POST archive action safely marks program as archived (is_active=False)")

# Ensure submissions and tasks are intact after archival
assert Task.objects.filter(id=task.id).exists()
assert ProjectSubmission.objects.filter(id=submission.id).exists()
print(f"[OK] 10. Verified historical Task and ProjectSubmission records remain preserved!")

print("--- ALL 10 END-TO-END VERIFICATION STEPS PASSED SUCCESSFULLY! ---")
