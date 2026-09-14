from django.shortcuts import render, get_object_or_404
from django.db.models import Count, Sum
from .models import Domain, Course, Module, Lesson


def domain_list_view(request):
    domains = Domain.objects.filter(is_active=True).annotate(
        course_count=Count('courses')
    ).order_by('name')

    return render(request, 'domains/domain_list.html', {
        'domains': domains,
    })


def domain_detail_view(request, slug):
    domain = get_object_or_404(Domain, slug=slug, is_active=True)
    courses = domain.courses.filter(is_active=True).annotate(
        module_count=Count('modules', distinct=True),
        lesson_count=Count('modules__lessons', distinct=True)
    ).order_by('order', 'title')

    return render(request, 'domains/domain_detail.html', {
        'domain': domain,
        'courses': courses,
    })


def course_detail_view(request, course_id):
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

    return render(request, 'domains/course_detail.html', {
        'course': course,
        'domain': course.domain,
        'modules': modules,
        'total_lessons': total_lessons,
        'total_duration': total_duration,
        'first_lesson': first_lesson,
    })


def lesson_detail_view(request, lesson_id):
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

    return render(request, 'domains/lesson_detail.html', {
        'lesson': lesson,
        'current_module': current_module,
        'course': course,
        'domain': course.domain,
        'modules': modules,
        'prev_lesson': prev_lesson,
        'next_lesson': next_lesson,
    })
