from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta
from .models import LiveClass
from payments.models import Enrollment
from domains.permissions import get_user_enrolled_domains


def _check_live_class_access(user):
    """
    Check if user has an active enrollment that includes live classes.
    Staff and superusers have unrestricted access.
    Internship Plan and Premium Career Plan include Live Classes.
    Basic Plan students are shown an upgrade banner.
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

    # Check if student has Internship or Premium tier plan
    has_live_class_tier = any(
        (e.plan and ("internship" in e.plan.name.lower() or "premium" in e.plan.name.lower() or e.plan.price >= 2000))
        for e in active_enrollments
    )

    return True, has_live_class_tier, active_enrollments.first()


@login_required
def live_class_list_view(request):
    """
    PRD Section 9.5: Live Classes listing for students.
    Shows upcoming and past sessions for the student's enrolled domain(s).
    'Join' button is active only near scheduled time (starts 10m before).
    Past classes show recording link if available.
    """
    user = request.user
    has_enrollment, has_tier_access, primary_enrollment = _check_live_class_access(user)

    if not has_enrollment:
        messages.error(
            request,
            "Please enroll in an Internship or Premium Career Plan to attend live mentorship sessions."
        )
        return redirect('payments:plans')

    if not has_tier_access:
        return render(request, 'live_classes/live_class_list.html', {
            'is_basic_plan_only': True,
            'primary_enrollment': primary_enrollment,
        })

    enrolled_domains = get_user_enrolled_domains(user)
    selected_domain_slug = request.GET.get('domain', '').strip()

    now = timezone.now()

    if user.is_staff or user.is_superuser:
        classes_qs = LiveClass.objects.all().select_related('domain')
    else:
        classes_qs = LiveClass.objects.filter(domain__in=enrolled_domains).select_related('domain')

    selected_domain = None
    if selected_domain_slug:
        classes_qs = classes_qs.filter(domain__slug=selected_domain_slug)
        selected_domain = enrolled_domains.filter(slug=selected_domain_slug).first()

    # Partition into upcoming and past
    # Upcoming: not completed AND (scheduled_datetime + duration_minutes >= now)
    # Ordered soonest first
    upcoming_list = []
    past_list = []

    for item in classes_qs:
        if item.is_past():
            past_list.append(item)
        else:
            upcoming_list.append(item)

    # Sort upcoming ascending by scheduled time (next up first)
    upcoming_list.sort(key=lambda x: x.scheduled_datetime)
    # Sort past descending by scheduled time (most recent first)
    past_list.sort(key=lambda x: x.scheduled_datetime, reverse=True)

    # Count live now
    live_now_count = sum(1 for c in upcoming_list if c.is_joinable())

    return render(request, 'live_classes/live_class_list.html', {
        'is_basic_plan_only': False,
        'upcoming_classes': upcoming_list,
        'past_classes': past_list,
        'enrolled_domains': enrolled_domains,
        'selected_domain': selected_domain,
        'selected_domain_slug': selected_domain_slug,
        'live_now_count': live_now_count,
        'now': now,
    })

