from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Count, Q
from .models import Domain, Course, Module, Lesson, LessonProgress
from .permissions import require_domain_enrollment, get_user_enrolled_domains
from payments.models import Enrollment


def domain_list_view(request):
    """Public domain catalog listing."""
    domains = Domain.objects.filter(is_active=True).annotate(
        course_count=Count('courses')
    ).order_by('name')

    return render(request, 'domains/domain_list.html', {
        'domains': domains,
    })


def domain_detail_view(request, slug):
    """Public domain detail page displaying courses."""
    domain = get_object_or_404(Domain, slug=slug, is_active=True)
    courses = domain.courses.filter(is_active=True).annotate(
        module_count=Count('modules', distinct=True),
        lesson_count=Count('modules__lessons', distinct=True)
    ).order_by('order', 'title')

    # Check if current user is enrolled in this domain
    is_enrolled = False
    if request.user.is_authenticated:
        from .permissions import check_domain_enrollment
        is_enrolled = check_domain_enrollment(request.user, domain)

    return render(request, 'domains/domain_detail.html', {
        'domain': domain,
        'courses': courses,
        'is_enrolled': is_enrolled,
    })


@require_domain_enrollment
def course_detail_view(request, course_id):
    """Course syllabus and modules — gated by domain enrollment."""
    course = get_object_or_404(
        Course.objects.select_related('domain').prefetch_related('modules__lessons'),
        id=course_id,
        is_active=True
    )

    modules = course.modules.all().order_by('order', 'title')
    total_lessons = sum(m.lessons.count() for m in modules)
    total_duration = sum(
        sum(l.duration_minutes for l in m.lessons.all())
        for m in modules
    )

    # First lesson if student wants to "Start Learning"
    first_lesson = None
    for m in modules:
        first = m.lessons.order_by('order', 'title').first()
        if first:
            first_lesson = first
            break

    # Progress tracking for current student
    completed_lesson_ids = set()
    if request.user.is_authenticated:
        completed_lesson_ids = set(
            LessonProgress.objects.filter(
                student=request.user,
                lesson__module__course=course,
                is_completed=True
            ).values_list('lesson_id', flat=True)
        )

    completed_count = len(completed_lesson_ids)
    progress_percentage = round((completed_count / total_lessons * 100)) if total_lessons > 0 else 0

    return render(request, 'domains/course_detail.html', {
        'course': course,
        'domain': course.domain,
        'modules': modules,
        'total_lessons': total_lessons,
        'total_duration': total_duration,
        'first_lesson': first_lesson,
        'completed_lesson_ids': completed_lesson_ids,
        'completed_count': completed_count,
        'progress_percentage': progress_percentage,
    })


@require_domain_enrollment
def lesson_detail_view(request, lesson_id):
    """Lesson video player page — gated by domain enrollment."""
    lesson = get_object_or_404(
        Lesson.objects.select_related('module__course__domain'),
        id=lesson_id
    )
    current_module = lesson.module
    course = current_module.course

    # Fetch all modules and lessons for sidebar syllabus
    modules = course.modules.prefetch_related('lessons').order_by('order', 'title')

    # Flatten ordered lessons to determine previous and next lesson
    all_lessons = []
    for m in modules:
        for l in m.lessons.order_by('order', 'title'):
            all_lessons.append(l)

    prev_lesson = None
    next_lesson = None
    for idx, l in enumerate(all_lessons):
        if l.id == lesson.id:
            if idx > 0:
                prev_lesson = all_lessons[idx - 1]
            if idx < len(all_lessons) - 1:
                next_lesson = all_lessons[idx + 1]
            break

    # Student completion status
    completed_lesson_ids = set()
    is_completed = False
    if request.user.is_authenticated:
        completed_lesson_ids = set(
            LessonProgress.objects.filter(
                student=request.user,
                lesson__module__course=course,
                is_completed=True
            ).values_list('lesson_id', flat=True)
        )
        is_completed = lesson.id in completed_lesson_ids

    return render(request, 'domains/lesson_detail.html', {
        'lesson': lesson,
        'current_module': current_module,
        'course': course,
        'domain': course.domain,
        'modules': modules,
        'prev_lesson': prev_lesson,
        'next_lesson': next_lesson,
        'is_completed': is_completed,
        'completed_lesson_ids': completed_lesson_ids,
    })


@require_domain_enrollment
def toggle_lesson_progress(request, lesson_id):
    """Toggle completion status for a lesson."""
    lesson = get_object_or_404(Lesson, id=lesson_id)

    if request.method == 'POST':
        progress, created = LessonProgress.objects.get_or_create(
            student=request.user,
            lesson=lesson,
            defaults={'is_completed': True}
        )

        action = request.POST.get('action')
        if not created:
            if action == 'complete':
                progress.is_completed = True
            elif action == 'uncomplete':
                progress.is_completed = False
            else:
                progress.is_completed = not progress.is_completed
            progress.save()

        # Support AJAX callers
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({
                'status': 'ok',
                'is_completed': progress.is_completed,
                'lesson_id': lesson.id
            })

        status_text = "completed" if progress.is_completed else "marked as incomplete"
        messages.success(request, f"Lesson \"{lesson.title}\" {status_text}!")

        next_url = request.POST.get('next') or reverse('domains:lesson_detail', args=[lesson.id])
        return redirect(next_url)

    return redirect('domains:lesson_detail', lesson_id=lesson.id)


@login_required
def progress_view(request):
    """
    Overview page showing overall completion % per enrolled course,
    computed from LessonProgress records.
    """
    user = request.user
    enrolled_domains = get_user_enrolled_domains(user)
    active_enrollments = Enrollment.objects.filter(
        student=user,
        is_active=True,
        expiry_date__gt=timezone.now()
    ).select_related('plan', 'domain')

    has_enrollments = active_enrollments.exists() or user.is_staff or user.is_superuser

    course_progress_list = []
    total_enrolled_lessons = 0
    total_completed_lessons = 0
    courses_completed_count = 0

    if has_enrollments:
        courses = Course.objects.filter(
            domain__in=enrolled_domains,
            is_active=True
        ).select_related('domain').prefetch_related('modules__lessons').order_by('domain__name', 'order', 'title')

        user_progress_lesson_ids = set(
            LessonProgress.objects.filter(
                student=user,
                is_completed=True
            ).values_list('lesson_id', flat=True)
        )

        for course in courses:
            all_course_lessons = []
            for module in course.modules.all():
                for lesson in module.lessons.all():
                    all_course_lessons.append(lesson)

            course_lesson_count = len(all_course_lessons)
            course_completed_count = sum(1 for l in all_course_lessons if l.id in user_progress_lesson_ids)

            pct = round((course_completed_count / course_lesson_count * 100)) if course_lesson_count > 0 else 0
            if pct == 100 and course_lesson_count > 0:
                courses_completed_count += 1

            total_enrolled_lessons += course_lesson_count
            total_completed_lessons += course_completed_count

            # Find resume lesson (first incomplete lesson or first lesson)
            resume_lesson = None
            for l in all_course_lessons:
                if l.id not in user_progress_lesson_ids:
                    resume_lesson = l
                    break
            if not resume_lesson and all_course_lessons:
                resume_lesson = all_course_lessons[0]

            course_progress_list.append({
                'course': course,
                'domain': course.domain,
                'total_lessons': course_lesson_count,
                'completed_lessons': course_completed_count,
                'percentage': pct,
                'resume_lesson': resume_lesson,
                'is_complete': pct == 100 and course_lesson_count > 0,
            })

    overall_percentage = (
        round((total_completed_lessons / total_enrolled_lessons * 100))
        if total_enrolled_lessons > 0 else 0
    )

    context = {
        'has_enrollments': has_enrollments,
        'active_enrollments': active_enrollments,
        'course_progress_list': course_progress_list,
        'total_courses': len(course_progress_list),
        'courses_completed_count': courses_completed_count,
        'total_enrolled_lessons': total_enrolled_lessons,
        'total_completed_lessons': total_completed_lessons,
        'overall_percentage': overall_percentage,
    }
    return render(request, 'domains/progress.html', context)
