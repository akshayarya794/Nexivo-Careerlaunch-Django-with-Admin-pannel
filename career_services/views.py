import os
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.core.exceptions import PermissionDenied
from django.http import FileResponse, Http404, HttpResponseForbidden

from .models import ResumeReview, MockInterviewSlot
from .forms import StudentResumeUploadForm, StudentMockInterviewRequestForm
from payments.models import Enrollment


def _check_career_services_access(user):
    """
    Validates if user has enrollment access to Career Services.
    - Staff / Superusers: full access.
    - Students: must have an active, non-expired enrollment.
    - Premium check: enrollment plan must be Premium Career Plan (name contains 'premium' or price >= 5000).
    Returns (has_enrollment, is_premium_plan, primary_enrollment)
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

    is_premium_plan = any(
        (e.plan and ("premium" in e.plan.name.lower() or e.plan.price >= 5000))
        for e in active_enrollments
    )

    return True, is_premium_plan, active_enrollments.first()


@login_required
def career_services_hub(request):
    """
    Student-facing Career Services Hub:
    Displays resume reviews, mock interviews, feedback notes, and upgrade prompt if not on Premium plan.
    """
    user = request.user
    has_enrollment, is_premium_plan, primary_enrollment = _check_career_services_access(user)

    if not has_enrollment:
        messages.warning(
            request,
            "Career Services (Resume Review & Mock Interviews) is exclusively available to enrolled students. Please select an active plan to access."
        )
        return redirect('payments:plans')

    resume_reviews = ResumeReview.objects.filter(student=user).select_related('reviewed_by')
    mock_interviews = MockInterviewSlot.objects.filter(student=user).select_related('target_domain')

    upload_form = StudentResumeUploadForm()
    interview_form = StudentMockInterviewRequestForm()

    context = {
        'is_premium_plan': is_premium_plan,
        'primary_enrollment': primary_enrollment,
        'resume_reviews': resume_reviews,
        'mock_interviews': mock_interviews,
        'upload_form': upload_form,
        'interview_form': interview_form,
        'now': timezone.now(),
    }
    return render(request, 'career_services/hub.html', context)


@login_required
def resume_upload_view(request):
    """
    Handles student resume upload submission.
    Gated to Premium Career Plan students.
    """
    user = request.user
    has_enrollment, is_premium_plan, _ = _check_career_services_access(user)

    if not has_enrollment:
        messages.warning(request, "Please enroll in a plan to access Career Services.")
        return redirect('payments:plans')

    if not is_premium_plan:
        messages.error(
            request,
            "1-on-1 Resume Review is exclusive to the Premium Career Plan. Please upgrade your plan to unlock this feature."
        )
        return redirect('career_services:hub')

    if request.method == 'POST':
        form = StudentResumeUploadForm(request.POST, request.FILES)
        if form.is_valid():
            review = form.save(commit=False)
            review.student = user
            review.status = 'pending'
            review.save()
            messages.success(
                request,
                "Your resume has been submitted successfully for expert review! Our technical mentors will review and annotate your CV within 48–72 hours."
            )
            return redirect('career_services:hub')
        else:
            messages.error(request, "Please correct the errors in the upload form.")
    else:
        form = StudentResumeUploadForm()

    return render(request, 'career_services/resume_upload.html', {'form': form})


@login_required
def mock_interview_request_view(request):
    """
    Allows Premium Plan students to request a mock technical interview.
    """
    user = request.user
    has_enrollment, is_premium_plan, _ = _check_career_services_access(user)

    if not has_enrollment:
        messages.warning(request, "Please enroll in a plan to access Career Services.")
        return redirect('payments:plans')

    if not is_premium_plan:
        messages.error(
            request,
            "Mock Technical Interviews are exclusive to the Premium Career Plan. Please upgrade your plan to book a session."
        )
        return redirect('career_services:hub')

    if request.method == 'POST':
        form = StudentMockInterviewRequestForm(request.POST)
        if form.is_valid():
            interview = form.save(commit=False)
            interview.student = user
            interview.mentor_name = "CareerLaunch Mentor"
            interview.status = 'requested'
            topics = form.cleaned_data.get('topics_or_focus', '').strip()
            if topics:
                interview.feedback_notes = f"Student Requested Topics / Goals: {topics}"
            interview.save()
            messages.success(
                request,
                "Mock interview requested! Our career team will confirm your mentor assignment and meeting link shortly."
            )
            return redirect('career_services:hub')
        else:
            messages.error(request, "Please check the dates and details provided.")
    else:
        form = StudentMockInterviewRequestForm()

    return render(request, 'career_services/mock_interview_request.html', {'form': form})


@login_required
def resume_download_view(request, review_id):
    """
    Secure download view for student resumes and reviewed annotated resumes.
    Enforces student ownership or staff/superuser authorization.
    """
    review = get_object_or_404(ResumeReview, id=review_id)
    doc_type = request.GET.get('type', 'original').strip()

    # Authorization: Student must own the resume, or user must be staff/superuser
    if review.student != request.user and not (request.user.is_staff or request.user.is_superuser):
        return HttpResponseForbidden("You are not authorized to download this resume.")

    file_obj = review.reviewed_resume_file if doc_type == 'reviewed' else review.resume_file
    if not file_obj or not file_obj.storage.exists(file_obj.name):
        raise Http404("Resume file not found.")

    response = FileResponse(file_obj.open('rb'))
    filename = os.path.basename(file_obj.name)
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response
