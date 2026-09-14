import json
from decimal import Decimal
from functools import wraps
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.contrib import messages
from django.utils import timezone
from django.conf import settings
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum, Avg
from django.db.models.functions import TruncMonth, Coalesce

from internships.models import InternshipProgram, Task, ProjectSubmission
from live_classes.models import LiveClass
from certificates.models import Certificate
from certificates.services import generate_certificate_pdf
from career_services.models import ResumeReview, MockInterviewSlot
from domains.models import Domain, Course, Lesson, LessonProgress
from payments.models import Order, Plan, Enrollment
from .models import EmailBroadcastLog
from .forms import (
    InternshipProgramAdminForm,
    TaskAdminForm,
    SubmissionReviewForm,
    LiveClassAdminForm,
    CertificateIssueForm,
    ResumeReviewAdminForm,
    MockInterviewSlotAdminForm,
    AdminEmailBroadcastForm,
)


def staff_required(view_func):
    """Decorator ensuring user is authenticated and is staff or superuser."""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            login_url = reverse('login')
            return redirect(f"{login_url}?next={request.path}")
        if not (request.user.is_staff or request.user.is_superuser):
            messages.error(request, "Access restricted. Staff administrator privileges required.")
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return _wrapped_view


@staff_required
def admin_dashboard_home(request):
    """Admin portal home overview."""
    total_programs = InternshipProgram.objects.count()
    active_programs = InternshipProgram.objects.filter(is_active=True).count()
    total_tasks = Task.objects.count()
    pending_submissions = ProjectSubmission.objects.filter(status__in=['pending', 'under_review']).count()
    approved_submissions = ProjectSubmission.objects.filter(status='approved').count()
    total_live_classes = LiveClass.objects.count()
    upcoming_live_classes = LiveClass.objects.filter(is_completed=False, scheduled_datetime__gt=timezone.now()).count()
    total_certificates = Certificate.objects.count()
    pending_resumes = ResumeReview.objects.filter(status='pending').count()
    total_resumes = ResumeReview.objects.count()
    upcoming_interviews = MockInterviewSlot.objects.filter(status='scheduled', scheduled_datetime__gt=timezone.now()).count()
    total_interviews = MockInterviewSlot.objects.count()

    recent_submissions = ProjectSubmission.objects.select_related(
        'student', 'task__internship_program__domain'
    ).order_by('-submitted_at')[:8]

    recent_programs = InternshipProgram.objects.select_related('domain').annotate(
        task_count=Count('tasks')
    ).order_by('-created_at')[:5]

    context = {
        'total_programs': total_programs,
        'active_programs': active_programs,
        'total_tasks': total_tasks,
        'pending_submissions': pending_submissions,
        'approved_submissions': approved_submissions,
        'total_live_classes': total_live_classes,
        'upcoming_live_classes': upcoming_live_classes,
        'total_certificates': total_certificates,
        'pending_resumes': pending_resumes,
        'total_resumes': total_resumes,
        'upcoming_interviews': upcoming_interviews,
        'total_interviews': total_interviews,
        'recent_submissions': recent_submissions,
        'recent_programs': recent_programs,
    }
    return render(request, 'dashboard_admin/admin_home.html', context)


@staff_required
def internship_list(request):
    """List and filter internship programs (PRD Section 10.2)."""
    programs = InternshipProgram.objects.select_related('domain').annotate(
        task_count=Count('tasks')
    ).order_by('domain__name', 'title')

    domains = Domain.objects.filter(is_active=True).order_by('name')

    selected_domain = request.GET.get('domain', '').strip()
    status_filter = request.GET.get('status', 'all').strip()
    search_query = request.GET.get('search', '').strip()

    if selected_domain:
        programs = programs.filter(domain__slug=selected_domain)

    if status_filter == 'active':
        programs = programs.filter(is_active=True)
    elif status_filter == 'archived':
        programs = programs.filter(is_active=False)

    if search_query:
        programs = programs.filter(
            Q(title__icontains=search_query) | Q(description__icontains=search_query)
        )

    # Attach stats for template
    program_list_data = []
    for prog in programs:
        active_students = prog.get_active_enrolled_count()
        submissions_count = prog.get_submissions_count()
        program_list_data.append({
            'program': prog,
            'active_students': active_students,
            'submissions_count': submissions_count,
            'can_delete': active_students == 0 and submissions_count == 0,
        })

    context = {
        'program_list_data': program_list_data,
        'domains': domains,
        'selected_domain': selected_domain,
        'status_filter': status_filter,
        'search_query': search_query,
    }
    return render(request, 'dashboard_admin/internship_list.html', context)


@staff_required
def internship_create(request):
    """Create a new internship program."""
    if request.method == 'POST':
        form = InternshipProgramAdminForm(request.POST)
        if form.is_valid():
            program = form.save()
            messages.success(request, f"Internship program '{program.title}' created! Now add weekly deliverables.")
            return redirect('dashboard_admin:task_list', program_id=program.id)
    else:
        form = InternshipProgramAdminForm()

    return render(request, 'dashboard_admin/internship_form.html', {
        'form': form,
        'is_edit': False,
    })


@staff_required
def internship_edit(request, program_id):
    """Edit an existing internship program."""
    program = get_object_or_404(InternshipProgram, id=program_id)

    if request.method == 'POST':
        form = InternshipProgramAdminForm(request.POST, instance=program)
        if form.is_valid():
            form.save()
            messages.success(request, f"Program '{program.title}' updated successfully!")
            return redirect('dashboard_admin:internship_list')
    else:
        form = InternshipProgramAdminForm(instance=program)

    return render(request, 'dashboard_admin/internship_form.html', {
        'form': form,
        'program': program,
        'is_edit': True,
    })


@staff_required
def internship_delete(request, program_id):
    """
    Delete safety rules implementation (PRD Section 10.2):
    - If zero enrolled students and zero submissions: allow hard delete.
    - If active students or submissions exist: block hard delete, offer archive instead.
    """
    program = get_object_or_404(InternshipProgram.objects.select_related('domain'), id=program_id)
    active_students = program.get_active_enrolled_count()
    submissions_count = program.get_submissions_count()
    can_delete = program.can_hard_delete()

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'archive':
            program.is_active = False
            program.save()
            messages.warning(
                request,
                f"Program '{program.title}' has been archived. It is hidden from student catalog while preserving all task history."
            )
            return redirect('dashboard_admin:internship_list')

        if not can_delete:
            messages.error(
                request,
                f"Hard delete blocked! '{program.title}' has {active_students} active student(s) and {submissions_count} submission(s). Please archive it instead."
            )
            return redirect('dashboard_admin:internship_delete', program_id=program.id)

        title = program.title
        program.tasks.all().delete()
        program.delete()
        messages.success(request, f"Internship program '{title}' permanently deleted.")
        return redirect('dashboard_admin:internship_list')

    return render(request, 'dashboard_admin/internship_delete_confirm.html', {
        'program': program,
        'active_students': active_students,
        'submissions_count': submissions_count,
        'can_delete': can_delete,
    })


@staff_required
def internship_archive_toggle(request, program_id):
    """Toggle program between active and archived states."""
    program = get_object_or_404(InternshipProgram, id=program_id)
    program.is_active = not program.is_active
    program.save()
    status_str = "activated" if program.is_active else "archived"
    messages.info(request, f"Program '{program.title}' has been {status_str}.")
    return redirect('dashboard_admin:internship_list')


@staff_required
def task_list(request, program_id):
    """Weekly tasks manager for an internship program (PRD Section 10.2)."""
    program = get_object_or_404(InternshipProgram.objects.select_related('domain'), id=program_id)
    tasks = program.tasks.annotate(
        submission_count=Count('submissions')
    ).order_by('week_number', 'order', 'id')

    return render(request, 'dashboard_admin/task_list.html', {
        'program': program,
        'tasks': tasks,
    })


@staff_required
def task_create(request, program_id):
    """Add a weekly task to an internship program."""
    program = get_object_or_404(InternshipProgram, id=program_id)

    if request.method == 'POST':
        form = TaskAdminForm(request.POST)
        if form.is_valid():
            task = form.save(commit=False)
            task.internship_program = program
            task.save()
            messages.success(request, f"Task '{task.title}' added to Week {task.week_number}!")
            return redirect('dashboard_admin:task_list', program_id=program.id)
    else:
        # Default next week number
        last_task = program.tasks.order_by('-week_number').first()
        next_week = (last_task.week_number + 1) if last_task else 1
        form = TaskAdminForm(initial={'week_number': next_week})

    return render(request, 'dashboard_admin/task_form.html', {
        'program': program,
        'form': form,
        'is_edit': False,
    })


@staff_required
def task_edit(request, task_id):
    """Edit a weekly task."""
    task = get_object_or_404(Task.objects.select_related('internship_program'), id=task_id)

    if request.method == 'POST':
        form = TaskAdminForm(request.POST, instance=task)
        if form.is_valid():
            form.save()
            messages.success(request, f"Task '{task.title}' updated successfully!")
            return redirect('dashboard_admin:task_list', program_id=task.internship_program_id)
    else:
        form = TaskAdminForm(instance=task)

    return render(request, 'dashboard_admin/task_form.html', {
        'program': task.internship_program,
        'task': task,
        'form': form,
        'is_edit': True,
    })


@staff_required
def task_delete(request, task_id):
    """Delete a task if no student submissions exist."""
    task = get_object_or_404(Task.objects.select_related('internship_program'), id=task_id)
    program_id = task.internship_program_id

    if task.submissions.exists():
        messages.error(
            request,
            f"Cannot delete task '{task.title}' because {task.submissions.count()} student submission(s) exist."
        )
        return redirect('dashboard_admin:task_list', program_id=program_id)

    if request.method == 'POST':
        title = task.title
        task.delete()
        messages.success(request, f"Task '{title}' deleted successfully.")
        return redirect('dashboard_admin:task_list', program_id=program_id)

    return render(request, 'dashboard_admin/task_delete_confirm.html', {
        'task': task,
        'program': task.internship_program,
    })


@staff_required
def submission_queue(request):
    """Review queue for project submissions (PRD Section 10.6)."""
    submissions = ProjectSubmission.objects.select_related(
        'student', 'task__internship_program__domain', 'reviewed_by'
    ).order_by('-submitted_at')

    status_filter = request.GET.get('status', 'pending').strip()
    program_filter = request.GET.get('program', '').strip()
    search_query = request.GET.get('search', '').strip()

    if status_filter != 'all':
        if status_filter == 'pending':
            submissions = submissions.filter(status__in=['pending', 'under_review'])
        else:
            submissions = submissions.filter(status=status_filter)

    if program_filter:
        submissions = submissions.filter(task__internship_program_id=program_filter)

    if search_query:
        submissions = submissions.filter(
            Q(student__username__icontains=search_query) |
            Q(student__email__icontains=search_query) |
            Q(task__title__icontains=search_query)
        )

    programs = InternshipProgram.objects.filter(is_active=True).order_by('title')

    # Status counts
    counts = {
        'pending': ProjectSubmission.objects.filter(status__in=['pending', 'under_review']).count(),
        'approved': ProjectSubmission.objects.filter(status='approved').count(),
        'needs_revision': ProjectSubmission.objects.filter(status='needs_revision').count(),
        'all': ProjectSubmission.objects.count(),
    }

    context = {
        'submissions': submissions,
        'programs': programs,
        'status_filter': status_filter,
        'program_filter': program_filter,
        'search_query': search_query,
        'counts': counts,
    }
    return render(request, 'dashboard_admin/submission_queue.html', context)


@staff_required
def submission_review(request, submission_id):
    """Review and grade an individual project submission."""
    submission = get_object_or_404(
        ProjectSubmission.objects.select_related(
            'student', 'task__internship_program__domain', 'reviewed_by'
        ),
        id=submission_id
    )

    if request.method == 'POST':
        action = request.POST.get('action')
        form = SubmissionReviewForm(request.POST, instance=submission)

        if form.is_valid():
            reviewed_sub = form.save(commit=False)
            if action in ['approved', 'needs_revision', 'rejected', 'under_review']:
                reviewed_sub.status = action
            reviewed_sub.reviewed_by = request.user
            reviewed_sub.reviewed_at = timezone.now()
            reviewed_sub.save()

            messages.success(
                request,
                f"Submission by {submission.student.get_full_name() or submission.student.username} marked as {reviewed_sub.get_status_display()}!"
            )
            return redirect('dashboard_admin:submission_queue')
    else:
        form = SubmissionReviewForm(instance=submission)

    return render(request, 'dashboard_admin/submission_review.html', {
        'submission': submission,
        'task': submission.task,
        'program': submission.task.internship_program,
        'form': form,
    })


# ---------------------------------------------------------------------------
# Live Classes Administration (PRD Section 10.5)
# ---------------------------------------------------------------------------

@staff_required
def live_class_list(request):
    """
    List, filter, and manage all scheduled and archived live classes.
    """
    domain_id = request.GET.get('domain', '').strip()
    status_filter = request.GET.get('status', '').strip()

    qs = LiveClass.objects.select_related('domain').order_by('-scheduled_datetime')

    if domain_id:
        qs = qs.filter(domain_id=domain_id)

    now = timezone.now()
    if status_filter == 'upcoming':
        qs = qs.filter(is_completed=False, scheduled_datetime__gt=now - timezone.timedelta(hours=2))
    elif status_filter == 'completed':
        qs = qs.filter(is_completed=True)
    elif status_filter == 'joinable':
        # All classes joinable right now
        joinable_ids = [c.id for c in qs if c.is_joinable()]
        qs = qs.filter(id__in=joinable_ids)

    domains = Domain.objects.filter(is_active=True).order_by('name')
    total_count = LiveClass.objects.count()
    upcoming_count = LiveClass.objects.filter(is_completed=False, scheduled_datetime__gt=now).count()
    completed_count = LiveClass.objects.filter(is_completed=True).count()

    return render(request, 'dashboard_admin/live_class_list.html', {
        'classes': qs,
        'domains': domains,
        'selected_domain_id': domain_id,
        'selected_status': status_filter,
        'total_count': total_count,
        'upcoming_count': upcoming_count,
        'completed_count': completed_count,
        'now': now,
    })


@staff_required
def live_class_create(request):
    """
    Schedule a new live class for a domain.
    """
    if request.method == 'POST':
        form = LiveClassAdminForm(request.POST)
        if form.is_valid():
            live_class = form.save()
            messages.success(
                request,
                f"Live class '{live_class.title}' scheduled successfully for {live_class.domain.name}!"
            )
            return redirect('dashboard_admin:live_class_list')
    else:
        form = LiveClassAdminForm()

    return render(request, 'dashboard_admin/live_class_form.html', {
        'form': form,
        'is_edit': False,
    })


@staff_required
def live_class_edit(request, class_id):
    """
    Edit an existing live class schedule, meeting link, or recording URL.
    """
    live_class = get_object_or_404(LiveClass, id=class_id)

    if request.method == 'POST':
        form = LiveClassAdminForm(request.POST, instance=live_class)
        if form.is_valid():
            live_class = form.save()
            messages.success(
                request,
                f"Live class '{live_class.title}' updated successfully!"
            )
            return redirect('dashboard_admin:live_class_list')
    else:
        form = LiveClassAdminForm(instance=live_class)

    return render(request, 'dashboard_admin/live_class_form.html', {
        'form': form,
        'live_class': live_class,
        'is_edit': True,
    })


@staff_required
def live_class_delete(request, class_id):
    """
    Delete a live class with confirmation prompt.
    """
    live_class = get_object_or_404(LiveClass, id=class_id)

    if request.method == 'POST':
        title = live_class.title
        live_class.delete()
        messages.success(request, f"Live class '{title}' has been deleted.")
        return redirect('dashboard_admin:live_class_list')

    return render(request, 'dashboard_admin/live_class_delete_confirm.html', {
        'live_class': live_class,
    })


@staff_required
def live_class_toggle_complete(request, class_id):
    """
    Quick toggle to mark a live class completed or reopen it.
    """
    live_class = get_object_or_404(LiveClass, id=class_id)

    if request.method == 'POST':
        live_class.is_completed = not live_class.is_completed
        live_class.save(update_fields=['is_completed', 'updated_at'])
        status_str = "Completed" if live_class.is_completed else "Reopened / Upcoming"
        messages.success(
            request,
            f"Class '{live_class.title}' marked as {status_str}."
        )

    return redirect('dashboard_admin:live_class_list')


# ---------------------------------------------------------------------------
# Certificates Administration (PRD Section 10.7)
# ---------------------------------------------------------------------------

@staff_required
def certificate_list(request):
    """
    List, filter, and inspect all issued certificates with quick action
    to download, verify, or revoke.
    """
    search_query = request.GET.get('search', '').strip()
    type_filter = request.GET.get('type', '').strip()
    status_filter = request.GET.get('status', '').strip()

    qs = Certificate.objects.select_related('student', 'related_course', 'related_internship').order_by('-issue_date', '-created_at')

    if search_query:
        qs = qs.filter(
            Q(credential_id__icontains=search_query) |
            Q(student__username__icontains=search_query) |
            Q(student__email__icontains=search_query) |
            Q(student__first_name__icontains=search_query) |
            Q(student__last_name__icontains=search_query) |
            Q(track_title__icontains=search_query)
        )

    if type_filter:
        qs = qs.filter(certificate_type=type_filter)

    if status_filter == 'verified':
        qs = qs.filter(is_verified=True)
    elif status_filter == 'revoked':
        qs = qs.filter(is_verified=False)

    total_count = Certificate.objects.count()
    verified_count = Certificate.objects.filter(is_verified=True).count()
    revoked_count = Certificate.objects.filter(is_verified=False).count()

    return render(request, 'dashboard_admin/certificate_list.html', {
        'certificates': qs,
        'search_query': search_query,
        'type_filter': type_filter,
        'status_filter': status_filter,
        'total_count': total_count,
        'verified_count': verified_count,
        'revoked_count': revoked_count,
    })


@staff_required
def certificate_issue(request):
    """
    Manual certificate generation form (PRD Section 10.7 & Open Question #4).
    Admin selects a student, assigns certificate type, duration, and generates
    a verified PDF certificate.
    """
    if request.method == 'POST':
        form = CertificateIssueForm(request.POST)
        if form.is_valid():
            certificate = form.save(commit=False)
            certificate.issued_by = request.user
            certificate.save()

            # Generate PDF and store in pdf_file
            try:
                generate_certificate_pdf(certificate, request=request)
                messages.success(
                    request,
                    f"Certificate {certificate.credential_id} successfully issued and generated for {certificate.get_recipient_name()}!"
                )
            except Exception as e:
                messages.warning(
                    request,
                    f"Certificate {certificate.credential_id} created, but PDF rendering encountered a warning: {e}"
                )

            return redirect('dashboard_admin:certificate_list')
    else:
        form = CertificateIssueForm()

    return render(request, 'dashboard_admin/certificate_issue_form.html', {
        'form': form,
    })


@staff_required
def certificate_toggle_verify(request, cert_id):
    """
    Toggle a certificate's verification status (Verified vs Revoked).
    """
    certificate = get_object_or_404(Certificate, id=cert_id)

    if request.method == 'POST':
        certificate.is_verified = not certificate.is_verified
        certificate.save(update_fields=['is_verified', 'updated_at'])
        status_text = "Verified" if certificate.is_verified else "Revoked / Invalidated"
        messages.success(
            request,
            f"Certificate {certificate.credential_id} has been marked as {status_text}."
        )

    return redirect('dashboard_admin:certificate_list')


@staff_required
def certificate_regenerate(request, cert_id):
    """
    Regenerate the PDF certificate file (useful if details or templates were updated).
    """
    certificate = get_object_or_404(Certificate, id=cert_id)

    if request.method == 'POST':
        try:
            generate_certificate_pdf(certificate, request=request)
            messages.success(
                request,
                f"PDF for certificate {certificate.credential_id} successfully regenerated!"
            )
        except Exception as e:
            messages.error(
                request,
                f"Failed to regenerate PDF for {certificate.credential_id}: {e}"
            )

    return redirect('dashboard_admin:certificate_list')


# ==========================================
# Career Services Admin Views (Milestone 8)
# ==========================================

@staff_required
def career_services_dashboard(request):
    """
    Career Services overview for admins:
    - Lists student resume submissions (filterable by status)
    - Lists mock interview slots (filterable by status)
    - Summary metrics for resume backlog and upcoming mock interviews
    """
    resume_status = request.GET.get('resume_status', '').strip()
    interview_status = request.GET.get('interview_status', '').strip()

    resumes_qs = ResumeReview.objects.select_related('student', 'reviewed_by').all()
    if resume_status:
        resumes_qs = resumes_qs.filter(status=resume_status)

    interviews_qs = MockInterviewSlot.objects.select_related('student', 'target_domain').all()
    if interview_status:
        interviews_qs = interviews_qs.filter(status=interview_status)

    # Metrics
    total_resumes = ResumeReview.objects.count()
    pending_resumes = ResumeReview.objects.filter(status='pending').count()
    under_review_resumes = ResumeReview.objects.filter(status='under_review').count()
    completed_resumes = ResumeReview.objects.filter(status='completed').count()

    total_interviews = MockInterviewSlot.objects.count()
    requested_interviews = MockInterviewSlot.objects.filter(status='requested').count()
    upcoming_interviews = MockInterviewSlot.objects.filter(
        status='scheduled', scheduled_datetime__gt=timezone.now()
    ).count()
    completed_interviews = MockInterviewSlot.objects.filter(status='completed').count()

    context = {
        'resumes': resumes_qs,
        'interviews': interviews_qs,
        'selected_resume_status': resume_status,
        'selected_interview_status': interview_status,
        'total_resumes': total_resumes,
        'pending_resumes': pending_resumes,
        'under_review_resumes': under_review_resumes,
        'completed_resumes': completed_resumes,
        'total_interviews': total_interviews,
        'requested_interviews': requested_interviews,
        'upcoming_interviews': upcoming_interviews,
        'completed_interviews': completed_interviews,
        'now': timezone.now(),
    }
    return render(request, 'dashboard_admin/career_services_home.html', context)


@staff_required
def admin_resume_review(request, review_id):
    """
    Review a student's resume submission:
    - View original resume file and student notes
    - Update review status (Pending / Under Review / Completed / Rejected)
    - Upload annotated/reviewed PDF/DOCX
    - Provide structured mentor feedback
    """
    review = get_object_or_404(ResumeReview.objects.select_related('student'), id=review_id)

    if request.method == 'POST':
        form = ResumeReviewAdminForm(request.POST, request.FILES, instance=review)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.reviewed_by = request.user
            if obj.status == 'completed' and not obj.reviewed_at:
                obj.reviewed_at = timezone.now()
            obj.save()
            messages.success(
                request,
                f"Resume review for {review.student.get_full_name() or review.student.username} updated successfully!"
            )
            return redirect('dashboard_admin:career_services_dashboard')
        else:
            messages.error(request, "Please correct the errors in the review form.")
    else:
        form = ResumeReviewAdminForm(instance=review)

    return render(request, 'dashboard_admin/resume_review_form.html', {
        'review': review,
        'form': form
    })


@staff_required
def admin_mock_interview_create(request):
    """
    Schedule a new mock interview slot for a student.
    """
    if request.method == 'POST':
        form = MockInterviewSlotAdminForm(request.POST)
        if form.is_valid():
            slot = form.save()
            messages.success(
                request,
                f"Mock interview scheduled for {slot.student.username} with {slot.mentor_name} on {slot.scheduled_datetime:%d %b %Y %H:%M}!"
            )
            return redirect('dashboard_admin:career_services_dashboard')
        else:
            messages.error(request, "Please correct the errors in the scheduling form.")
    else:
        form = MockInterviewSlotAdminForm(initial={
            'status': 'scheduled',
            'mentor_name': 'Mukesh Kumar (Lead Tech Mentor)'
        })

    return render(request, 'dashboard_admin/mock_interview_form.html', {
        'form': form,
        'is_edit': False,
    })


@staff_required
def admin_mock_interview_edit(request, interview_id):
    """
    Edit an existing mock interview slot (update date/time, meeting link, status, feedback notes).
    """
    interview = get_object_or_404(MockInterviewSlot.objects.select_related('student', 'target_domain'), id=interview_id)

    if request.method == 'POST':
        form = MockInterviewSlotAdminForm(request.POST, instance=interview)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                f"Mock interview slot #{interview.id} for {interview.student.username} updated successfully!"
            )
            return redirect('dashboard_admin:career_services_dashboard')
        else:
            messages.error(request, "Please correct the errors in the mock interview form.")
    else:
        form = MockInterviewSlotAdminForm(instance=interview)

    return render(request, 'dashboard_admin/mock_interview_form.html', {
        'form': form,
        'interview': interview,
        'is_edit': True,
    })


@staff_required
def admin_mock_interview_delete(request, interview_id):
    """
    Cancel / Delete a mock interview slot.
    """
    interview = get_object_or_404(MockInterviewSlot, id=interview_id)
    if request.method == 'POST':
        student_name = interview.student.username
        interview.delete()
        messages.success(request, f"Mock interview slot for {student_name} was deleted successfully.")
    return redirect('dashboard_admin:career_services_dashboard')


# ===================================================
# Milestone 9: Admin Analytics, Student Directory & Emails
# ===================================================

@staff_required
def revenue_analytics_dashboard(request):
    """
    PRD Section 10.9: Custom Revenue Analytics Dashboard.
    Visualized via Chart.js with comprehensive KPIs, revenue by plan, monthly trend,
    revenue by domain, and signups vs paid conversions.
    """
    paid_orders = Order.objects.filter(status='paid')

    # Core High-Level KPIs
    total_revenue = paid_orders.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    total_paid_orders = paid_orders.count()
    aov = (total_revenue / total_paid_orders) if total_paid_orders > 0 else Decimal('0.00')

    total_signups = User.objects.filter(is_staff=False).count()
    paying_students_count = paid_orders.values('student').distinct().count()
    conversion_rate = (paying_students_count / total_signups * 100) if total_signups > 0 else 0.0

    # 1. Revenue by Plan
    plan_stats = Plan.objects.annotate(
        paid_revenue=Coalesce(Sum('orders__amount', filter=Q(orders__status='paid')), Decimal(0)),
        order_count=Count('orders', filter=Q(orders__status='paid'))
    ).order_by('-paid_revenue')

    plan_chart_labels = []
    plan_chart_data = []
    plan_chart_colors = ['#4f46e5', '#06b6d4', '#10b981', '#f59e0b', '#ec4899', '#8b5cf6']

    plan_breakdown = []
    for idx, p in enumerate(plan_stats):
        rev = float(p.paid_revenue)
        pct = (p.paid_revenue / total_revenue * 100) if total_revenue > 0 else 0
        plan_chart_labels.append(p.name)
        plan_chart_data.append(rev)
        plan_breakdown.append({
            'name': p.name,
            'price': p.price,
            'orders': p.order_count,
            'revenue': p.paid_revenue,
            'percentage': round(pct, 1),
            'color': plan_chart_colors[idx % len(plan_chart_colors)]
        })

    # 2. Revenue by Month
    monthly_stats = paid_orders.annotate(
        month=TruncMonth('created_at')
    ).values('month').annotate(
        revenue=Sum('amount'),
        order_count=Count('id')
    ).order_by('month')

    monthly_labels = []
    monthly_data = []
    for m in monthly_stats:
        if m['month']:
            monthly_labels.append(m['month'].strftime('%b %Y'))
            monthly_data.append(float(m['revenue']))

    if not monthly_labels:
        monthly_labels = [timezone.now().strftime('%b %Y')]
        monthly_data = [0.0]

    # 3. Revenue by Domain
    domain_stats = Domain.objects.annotate(
        domain_revenue=Coalesce(Sum('orders__amount', filter=Q(orders__status='paid')), Decimal(0)),
        orders_count=Count('orders', filter=Q(orders__status='paid'))
    ).order_by('-domain_revenue')

    domain_labels = []
    domain_data = []
    for d in domain_stats:
        domain_labels.append(d.name)
        domain_data.append(float(d.domain_revenue))

    unassigned_domain_rev = paid_orders.filter(domain__isnull=True).aggregate(s=Sum('amount'))['s'] or Decimal('0.00')
    if unassigned_domain_rev > 0:
        domain_labels.append('Multi-Track / General')
        domain_data.append(float(unassigned_domain_rev))

    # 4. Signups vs Paid Conversions Trend (Monthly)
    signup_stats = User.objects.filter(is_staff=False).annotate(
        month=TruncMonth('date_joined')
    ).values('month').annotate(
        signup_count=Count('id')
    ).order_by('month')

    all_months = sorted(list(set(
        [m['month'] for m in monthly_stats if m['month']] +
        [s['month'] for s in signup_stats if s['month']]
    )))
    if not all_months:
        all_months = [timezone.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)]

    comparison_labels = []
    comparison_signups = []
    comparison_paid = []

    signup_dict = {s['month']: s['signup_count'] for s in signup_stats if s['month']}
    paid_dict = {m['month']: m['order_count'] for m in monthly_stats if m['month']}

    for m in all_months:
        comparison_labels.append(m.strftime('%b %Y'))
        comparison_signups.append(signup_dict.get(m, 0))
        comparison_paid.append(paid_dict.get(m, 0))

    # Recent Transactions
    recent_transactions = paid_orders.select_related('student', 'plan', 'domain').order_by('-created_at')[:15]

    context = {
        'total_revenue': total_revenue,
        'total_paid_orders': total_paid_orders,
        'aov': aov,
        'total_signups': total_signups,
        'paying_students_count': paying_students_count,
        'conversion_rate': round(conversion_rate, 1),
        'plan_breakdown': plan_breakdown,
        'recent_transactions': recent_transactions,
        # Chart JSON Payloads
        'plan_chart_labels_json': json.dumps(plan_chart_labels),
        'plan_chart_data_json': json.dumps(plan_chart_data),
        'monthly_labels_json': json.dumps(monthly_labels),
        'monthly_data_json': json.dumps(monthly_data),
        'domain_labels_json': json.dumps(domain_labels),
        'domain_data_json': json.dumps(domain_data),
        'comparison_labels_json': json.dumps(comparison_labels),
        'comparison_signups_json': json.dumps(comparison_signups),
        'comparison_paid_json': json.dumps(comparison_paid),
    }
    return render(request, 'dashboard_admin/revenue_dashboard.html', context)


@staff_required
def student_list_view(request):
    """
    PRD Section 10.1: Searchable, filterable student management directory.
    Filters by domain, plan, enrollment status, account status, and keyword search.
    """
    students = User.objects.filter(is_staff=False).select_related('profile').prefetch_related(
        'enrollments__plan', 'enrollments__domain', 'lesson_progress'
    ).order_by('-date_joined')

    total_lessons_count = Lesson.objects.count()

    q = request.GET.get('q', '').strip()
    domain_filter = request.GET.get('domain', '').strip()
    plan_filter = request.GET.get('plan', '').strip()
    enrollment_status = request.GET.get('status', '').strip()
    account_status = request.GET.get('account_status', '').strip()

    if q:
        students = students.filter(
            Q(username__icontains=q) |
            Q(first_name__icontains=q) |
            Q(last_name__icontains=q) |
            Q(email__icontains=q) |
            Q(profile__phone_number__icontains=q) |
            Q(profile__college_name__icontains=q)
        ).distinct()

    if domain_filter:
        students = students.filter(enrollments__domain__slug=domain_filter, enrollments__is_active=True).distinct()

    if plan_filter:
        students = students.filter(enrollments__plan__slug=plan_filter, enrollments__is_active=True).distinct()

    now = timezone.now()
    if enrollment_status == 'active':
        students = students.filter(enrollments__is_active=True, enrollments__expiry_date__gt=now).distinct()
    elif enrollment_status == 'expired':
        students = students.filter(enrollments__expiry_date__lte=now).exclude(enrollments__expiry_date__gt=now).distinct()
    elif enrollment_status == 'no_plan':
        students = students.filter(enrollments__isnull=True).distinct()

    if account_status == 'active':
        students = students.filter(is_active=True)
    elif account_status == 'disabled':
        students = students.filter(is_active=False)

    total_filtered_count = students.count()

    paginator = Paginator(students, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    for s in page_obj:
        active_enr = s.enrollments.filter(is_active=True, expiry_date__gt=now).first()
        s.current_enrollment = active_enr
        completed_count = s.lesson_progress.filter(is_completed=True).count()
        s.progress_percent = int((completed_count / total_lessons_count * 100)) if total_lessons_count > 0 else 0

    domains = Domain.objects.filter(is_active=True)
    plans = Plan.objects.filter(is_active=True)

    context = {
        'students': page_obj,
        'page_obj': page_obj,
        'total_count': total_filtered_count,
        'domains': domains,
        'plans': plans,
        'selected_q': q,
        'selected_domain': domain_filter,
        'selected_plan': plan_filter,
        'selected_status': enrollment_status,
        'selected_account_status': account_status,
    }
    return render(request, 'dashboard_admin/student_list.html', context)


@staff_required
def student_detail_view(request, student_id):
    """
    Complete 360° student dossier:
    Profile, enrollments, course progress, deliverables, certificates, career services, and order history.
    """
    student = get_object_or_404(User.objects.select_related('profile'), id=student_id)

    # Enrollments
    enrollments = student.enrollments.select_related('plan', 'domain', 'order').all()

    # Progress
    total_lessons = Lesson.objects.count()
    completed_lessons = student.lesson_progress.filter(is_completed=True).count()
    overall_progress = int((completed_lessons / total_lessons * 100)) if total_lessons > 0 else 0

    # Course-level progress
    courses = Course.objects.filter(is_active=True).select_related('domain')
    course_progress_list = []
    for c in courses:
        c_lessons = Lesson.objects.filter(module__course=c).count()
        c_completed = student.lesson_progress.filter(lesson__module__course=c, is_completed=True).count()
        c_pct = int((c_completed / c_lessons * 100)) if c_lessons > 0 else 0
        if c_completed > 0:
            course_progress_list.append({
                'course': c,
                'total_lessons': c_lessons,
                'completed_lessons': c_completed,
                'percentage': c_pct
            })

    # Submissions
    submissions = student.project_submissions.select_related('task__internship_program', 'reviewed_by').all()

    # Certificates
    certificates = student.certificates.all()

    # Career Services
    resumes = student.resume_reviews.select_related('reviewed_by').all()
    mock_interviews = student.mock_interviews.select_related('target_domain').all()

    # Orders / Payments
    orders = student.orders.select_related('plan', 'domain').all()

    context = {
        'student': student,
        'enrollments': enrollments,
        'overall_progress': overall_progress,
        'completed_lessons': completed_lessons,
        'total_lessons': total_lessons,
        'course_progress_list': course_progress_list,
        'submissions': submissions,
        'certificates': certificates,
        'resumes': resumes,
        'mock_interviews': mock_interviews,
        'orders': orders,
    }
    return render(request, 'dashboard_admin/student_detail.html', context)


@staff_required
def student_toggle_status(request, student_id):
    """
    Toggle a student's active status (Activate / Deactivate account access).
    """
    student = get_object_or_404(User, id=student_id)
    if request.method == 'POST':
        if student == request.user:
            messages.error(request, "You cannot deactivate your own administrative account.")
            return redirect('dashboard_admin:student_detail', student_id=student.id)

        student.is_active = not student.is_active
        student.save(update_fields=['is_active'])
        status_text = "activated" if student.is_active else "deactivated"
        messages.success(request, f"Student account for {student.username} has been {status_text}.")

    return redirect('dashboard_admin:student_detail', student_id=student.id)


@staff_required
def admin_email_broadcast(request):
    """
    PRD Section 10.8: Send templated or bulk emails to individual students or filtered segments.
    Uses Django's email backend (console backend for local development, SMTP in production).
    """
    initial_data = {}
    recipient_param = request.GET.get('recipient', '').strip()
    if recipient_param:
        initial_data['recipient_segment'] = 'individual'
        initial_data['individual_email'] = recipient_param

    template_param = request.GET.get('template', '').strip()
    if template_param in ['welcome', 'payment_confirmation', 'certificate_issued', 'live_class_reminder', 'task_checkin']:
        initial_data['email_template'] = template_param

    if request.method == 'POST':
        form = AdminEmailBroadcastForm(request.POST)
        if form.is_valid():
            segment = form.cleaned_data['recipient_segment']
            target_domain = form.cleaned_data.get('domain')
            indiv_email = form.cleaned_data.get('individual_email', '').strip()
            template_choice = form.cleaned_data['email_template']
            raw_subject = form.cleaned_data['subject']
            raw_body = form.cleaned_data['body']

            now = timezone.now()
            recipients = []
            if segment == 'individual':
                user = User.objects.filter(email__iexact=indiv_email).first()
                if user:
                    recipients = [user]
                else:
                    class TempRecipient:
                        def __init__(self, email):
                            self.email = email
                            self.username = email.split('@')[0]
                            self.first_name = ''
                            self.last_name = ''
                        def get_full_name(self):
                            return self.username
                    recipients = [TempRecipient(indiv_email)]
            elif segment == 'all_students':
                recipients = list(User.objects.filter(is_staff=False, is_active=True))
            elif segment == 'all_enrolled':
                recipients = list(User.objects.filter(
                    enrollments__is_active=True,
                    enrollments__expiry_date__gt=now
                ).distinct())
            elif segment == 'basic_plan':
                recipients = list(User.objects.filter(
                    enrollments__is_active=True,
                    enrollments__expiry_date__gt=now,
                    enrollments__plan__slug__icontains='basic'
                ).distinct())
            elif segment == 'internship_plan':
                recipients = list(User.objects.filter(
                    enrollments__is_active=True,
                    enrollments__expiry_date__gt=now,
                    enrollments__plan__slug__icontains='internship'
                ).distinct())
            elif segment == 'premium_plan':
                recipients = list(User.objects.filter(
                    enrollments__is_active=True,
                    enrollments__expiry_date__gt=now,
                    enrollments__plan__slug__icontains='premium'
                ).distinct())
            elif segment == 'domain' and target_domain:
                recipients = list(User.objects.filter(
                    enrollments__is_active=True,
                    enrollments__expiry_date__gt=now,
                    enrollments__domain=target_domain
                ).distinct())
            elif segment == 'unverified':
                recipients = list(User.objects.filter(
                    is_staff=False,
                    profile__email_verified=False
                ).distinct())

            if not recipients:
                messages.warning(request, f"No active students found matching segment '{segment}'. No emails were sent.")
                return redirect('dashboard_admin:email_broadcast')

            sent_count = 0
            website_url = request.build_absolute_uri('/')[:-1]

            for r in recipients:
                name = r.get_full_name() or r.username
                email = r.email
                domain_name = getattr(target_domain, 'name', 'Your Enrolled Track')
                plan_name = "CareerLaunch Plan"
                if hasattr(r, 'enrollments'):
                    first_enr = r.enrollments.filter(is_active=True).first()
                    if first_enr and first_enr.plan:
                        plan_name = first_enr.plan.name
                    if first_enr and first_enr.domain:
                        domain_name = first_enr.domain.name

                personalized_subject = (raw_subject
                    .replace('{name}', name)
                    .replace('{email}', email)
                    .replace('{domain}', domain_name)
                    .replace('{plan}', plan_name)
                    .replace('{website}', website_url))

                personalized_body = (raw_body
                    .replace('{name}', name)
                    .replace('{email}', email)
                    .replace('{domain}', domain_name)
                    .replace('{plan}', plan_name)
                    .replace('{website}', website_url))

                try:
                    send_mail(
                        subject=personalized_subject,
                        message=personalized_body,
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[email],
                        fail_silently=False,
                    )
                    sent_count += 1
                except Exception:
                    pass

            EmailBroadcastLog.objects.create(
                sender=request.user,
                recipient_segment=segment,
                recipient_count=sent_count,
                target_summary=indiv_email if segment == 'individual' else f"{segment} ({sent_count} sent)",
                template_used=template_choice,
                subject=raw_subject,
                body=raw_body,
            )

            messages.success(
                request,
                f"Successfully sent email broadcast '{raw_subject}' to {sent_count} recipient(s)!"
            )
            return redirect('dashboard_admin:email_broadcast')
        else:
            messages.error(request, "Please correct the errors in the email form.")
    else:
        form = AdminEmailBroadcastForm(initial=initial_data)

    past_logs = EmailBroadcastLog.objects.select_related('sender').all()[:15]

    context = {
        'form': form,
        'past_logs': past_logs,
    }
    return render(request, 'dashboard_admin/email_broadcast.html', context)


