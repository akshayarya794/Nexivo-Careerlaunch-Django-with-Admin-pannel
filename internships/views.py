import os
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.http import FileResponse, Http404, HttpResponseForbidden
from .models import InternshipProgram, Task, ProjectSubmission
from .forms import ProjectSubmissionForm
from payments.models import Enrollment, Plan
from domains.permissions import get_user_enrolled_domains


def _user_has_internship_access(user):
    """
    Check if user has an active enrollment that includes the internship module.
    Staff and superusers always have access.
    Internship Plan and Premium Career Plan include internship access.
    """
    if user.is_staff or user.is_superuser:
        return True, True, None

    now = timezone.now()
    active_enrollments = Enrollment.objects.filter(
        student=user,
        is_active=True,
        expiry_date__gt=now
    ).select_related('plan', 'domain')

    if not active_enrollments.exists():
        return False, False, None

    # Check if student is only on Basic Plan
    has_internship_tier = any(
        (e.plan and ("internship" in e.plan.name.lower() or "premium" in e.plan.name.lower() or e.plan.price >= 2000))
        for e in active_enrollments
    )

    return True, has_internship_tier, active_enrollments.first()


@login_required
def internship_home_view(request):
    """
    Student internship portal showing programs tied to enrolled domain(s),
    weekly tasks timeline, completion status, and mentor reviews.
    """
    user = request.user
    has_any_enrollment, has_internship_plan, primary_enrollment = _user_has_internship_access(user)

    if not has_any_enrollment:
        messages.error(
            request,
            "Please enroll in an Internship or Premium Career Plan to access the internship workspace."
        )
        return redirect('payments:plans')

    if not has_internship_plan:
        return render(request, 'internships/internship_home.html', {
            'is_basic_plan_only': True,
            'primary_enrollment': primary_enrollment,
        })

    enrolled_domains = get_user_enrolled_domains(user)

    programs = InternshipProgram.objects.filter(
        domain__in=enrolled_domains,
        is_active=True
    ).select_related('domain').prefetch_related('tasks')

    # If user has all-domain access or staff, show all active programs if none specific found
    if not programs.exists() and (user.is_staff or user.is_superuser):
        programs = InternshipProgram.objects.filter(is_active=True).select_related('domain').prefetch_related('tasks')

    # Compute progress per program
    programs_data = []
    overall_total_tasks = 0
    overall_approved_tasks = 0

    user_submissions = ProjectSubmission.objects.filter(
        student=user
    ).select_related('task')

    submissions_by_task = {}
    for sub in user_submissions:
        # Group submissions by task_id; since ordered by -submitted_at, first is latest
        if sub.task_id not in submissions_by_task:
            submissions_by_task[sub.task_id] = sub

    for program in programs:
        tasks = list(program.tasks.all().order_by('week_number', 'order', 'id'))
        total_tasks = len(tasks)
        approved_count = 0
        pending_count = 0
        needs_revision_count = 0

        tasks_with_status = []
        for task in tasks:
            latest_sub = submissions_by_task.get(task.id)
            status = latest_sub.status if latest_sub else 'not_started'
            score = latest_sub.score if latest_sub else None

            if status == 'approved':
                approved_count += 1
            elif status in ('pending', 'under_review'):
                pending_count += 1
            elif status == 'needs_revision':
                needs_revision_count += 1

            tasks_with_status.append({
                'task': task,
                'status': status,
                'latest_submission': latest_sub,
                'score': score,
            })

        pct = round((approved_count / total_tasks * 100)) if total_tasks > 0 else 0
        overall_total_tasks += total_tasks
        overall_approved_tasks += approved_count

        programs_data.append({
            'program': program,
            'domain': program.domain,
            'tasks_with_status': tasks_with_status,
            'total_tasks': total_tasks,
            'approved_count': approved_count,
            'pending_count': pending_count,
            'needs_revision_count': needs_revision_count,
            'percentage': pct,
            'is_completed': pct == 100 and total_tasks > 0,
        })

    overall_pct = (
        round((overall_approved_tasks / overall_total_tasks * 100))
        if overall_total_tasks > 0 else 0
    )

    context = {
        'is_basic_plan_only': False,
        'programs_data': programs_data,
        'overall_total_tasks': overall_total_tasks,
        'overall_approved_tasks': overall_approved_tasks,
        'overall_percentage': overall_pct,
        'primary_enrollment': primary_enrollment,
    }
    return render(request, 'internships/internship_home.html', context)


@login_required
def task_detail_view(request, task_id):
    """
    Task specification page with submission history, mentor feedback,
    and submission form (file upload and/or link URL).
    """
    task = get_object_or_404(
        Task.objects.select_related('internship_program__domain'),
        id=task_id
    )

    has_any_enrollment, has_internship_plan, _ = _user_has_internship_access(request.user)
    if not has_any_enrollment or not has_internship_plan:
        messages.error(request, "You need an active Internship Plan to view task specifications.")
        return redirect('payments:plans')

    submissions = ProjectSubmission.objects.filter(
        student=request.user,
        task=task
    ).order_by('-submitted_at')

    latest_submission = submissions.first()
    form = ProjectSubmissionForm()

    return render(request, 'internships/task_detail.html', {
        'task': task,
        'program': task.internship_program,
        'domain': task.internship_program.domain,
        'submissions': submissions,
        'latest_submission': latest_submission,
        'form': form,
        'resource_links': task.get_resource_links_list(),
    })


@login_required
def task_submit_view(request, task_id):
    """Handles student project submission."""
    task = get_object_or_404(Task, id=task_id)

    has_any_enrollment, has_internship_plan, _ = _user_has_internship_access(request.user)
    if not has_any_enrollment or not has_internship_plan:
        messages.error(request, "You need an active Internship Plan to submit projects.")
        return redirect('payments:plans')

    if request.method == 'POST':
        form = ProjectSubmissionForm(request.POST, request.FILES)
        if form.is_valid():
            submission = form.save(commit=False)
            submission.student = request.user
            submission.task = task
            submission.internship_program = task.internship_program
            submission.status = 'pending'
            submission.save()

            messages.success(
                request,
                f"Project for '{task.title}' submitted successfully! Our mentors will review your submission shortly."
            )
            return redirect('internships:task_detail', task_id=task.id)
        else:
            submissions = ProjectSubmission.objects.filter(
                student=request.user,
                task=task
            ).order_by('-submitted_at')
            return render(request, 'internships/task_detail.html', {
                'task': task,
                'program': task.internship_program,
                'domain': task.internship_program.domain,
                'submissions': submissions,
                'latest_submission': submissions.first(),
                'form': form,
                'resource_links': task.get_resource_links_list(),
            })

    return redirect('internships:task_detail', task_id=task.id)


@login_required
def submission_download_view(request, submission_id):
    """
    Secure download view for student project submissions.
    Enforces student ownership or staff/superuser authorization.
    """
    submission = get_object_or_404(ProjectSubmission, id=submission_id)

    # Authorization: Student must own the submission, or user must be staff/superuser
    if submission.student != request.user and not (request.user.is_staff or request.user.is_superuser):
        return HttpResponseForbidden("You are not authorized to download this submission file.")

    if not submission.file or not submission.file.storage.exists(submission.file.name):
        raise Http404("Submission file not found.")

    response = FileResponse(submission.file.open('rb'))
    filename = os.path.basename(submission.file.name)
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response
