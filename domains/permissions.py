from functools import wraps
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q
from payments.models import Enrollment


def check_domain_enrollment(user, domain=None):
    """
    Check if a user has an active, non-expired enrollment for the given domain.
    If domain is None, checks if user has ANY active enrollment.
    Staff and superusers always have access.
    Enrollments with domain=None grant access to all domains.
    """
    if not user.is_authenticated:
        return False

    if user.is_staff or user.is_superuser:
        return True

    now = timezone.now()
    qs = Enrollment.objects.filter(
        student=user,
        is_active=True,
        expiry_date__gt=now
    )

    if domain is not None:
        qs = qs.filter(Q(domain=domain) | Q(domain__isnull=True))

    return qs.exists()


def get_user_enrolled_domains(user):
    """
    Returns queryset of domains the user has active enrollment for.
    If user has an all-domain enrollment (domain__isnull=True) or is staff,
    returns all active domains.
    """
    from domains.models import Domain

    if not user.is_authenticated:
        return Domain.objects.none()

    if user.is_staff or user.is_superuser:
        return Domain.objects.filter(is_active=True)

    now = timezone.now()
    active_enrollments = Enrollment.objects.filter(
        student=user,
        is_active=True,
        expiry_date__gt=now
    )

    if not active_enrollments.exists():
        return Domain.objects.none()

    # Check if any enrollment has domain=None (all domains access)
    if active_enrollments.filter(domain__isnull=True).exists():
        return Domain.objects.filter(is_active=True)

    domain_ids = active_enrollments.values_list('domain_id', flat=True)
    return Domain.objects.filter(id__in=domain_ids, is_active=True)


def require_domain_enrollment(view_func):
    """
    Decorator for views accessing course/lesson content.
    Extracts the Domain from course_id, lesson_id, or slug kwarg,
    and checks if the student has an active enrollment.
    Redirects unauthenticated users to login, and unauthorized users to /plans/.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            login_url = reverse('login')
            return redirect(f"{login_url}?next={request.path}")

        # Superusers and staff bypass enrollment check
        if request.user.is_staff or request.user.is_superuser:
            return view_func(request, *args, **kwargs)

        domain = None
        from domains.models import Course, Lesson, Domain

        if 'course_id' in kwargs:
            course = get_object_or_404(Course, id=kwargs['course_id'])
            domain = course.domain
        elif 'lesson_id' in kwargs:
            lesson = get_object_or_404(Lesson, id=kwargs['lesson_id'])
            domain = lesson.module.course.domain
        elif 'slug' in kwargs:
            domain = get_object_or_404(Domain, slug=kwargs['slug'])

        if not check_domain_enrollment(request.user, domain):
            messages.error(
                request,
                "Please enroll in a plan to access this course content. Choose a plan below to continue."
            )
            return redirect('payments:plans')

        return view_func(request, *args, **kwargs)

    return _wrapped_view
