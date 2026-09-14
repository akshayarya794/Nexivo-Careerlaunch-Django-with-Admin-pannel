from django.shortcuts import render
from .models import StudyMaterial
from domains.models import Course, Domain


def material_list_view(request):
    materials = StudyMaterial.objects.select_related('course__domain', 'module').all()
    courses = Course.objects.filter(is_active=True).select_related('domain').order_by('domain__name', 'order', 'title')

    selected_course_id = request.GET.get('course', '').strip()
    search_query = request.GET.get('search', '').strip()

    selected_course = None
    if selected_course_id:
        try:
            course_id_int = int(selected_course_id)
            materials = materials.filter(course_id=course_id_int)
            selected_course = Course.objects.filter(id=course_id_int).first()
        except ValueError:
            pass

    if search_query:
        materials = materials.filter(title__icontains=search_query)

    context = {
        'materials': materials,
        'courses': courses,
        'selected_course': selected_course,
        'selected_course_id': selected_course_id,
        'search_query': search_query,
    }
    return render(request, 'materials/material_list.html', context)
