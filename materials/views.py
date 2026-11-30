import os
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404, HttpResponseForbidden
from .models import StudyMaterial
from domains.models import Course
from domains.permissions import check_domain_enrollment, get_user_enrolled_domains


@login_required
def material_list_view(request):
    """
    Study materials library — gated by student domain enrollment.
    Students only see study materials for domains they are actively enrolled in.
    """
    # Check if student has at least one active enrollment
    if not check_domain_enrollment(request.user):
        messages.error(
            request,
            "Please enroll in a plan to access study materials and notes. Choose a plan below."
        )
        return redirect('payments:plans')

    enrolled_domains = get_user_enrolled_domains(request.user)

    materials = StudyMaterial.objects.filter(
        course__domain__in=enrolled_domains
    ).select_related('course__domain', 'module').all()

    courses = Course.objects.filter(
        domain__in=enrolled_domains,
        is_active=True
    ).select_related('domain').order_by('domain__name', 'order', 'title')

    selected_course_id = request.GET.get('course', '').strip()
    search_query = request.GET.get('search', '').strip()

    selected_course = None
    if selected_course_id:
        try:
            course_id_int = int(selected_course_id)
            selected_course = courses.filter(id=course_id_int).first()
            if selected_course:
                materials = materials.filter(course_id=course_id_int)
            else:
                # If course doesn't belong to student's enrolled domains, empty results
                materials = materials.none()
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


@login_required
def material_download_view(request, material_id):
    """
    Secure download view for study materials.
    Enforces active domain enrollment and server-side authorization.
    """
    material = get_object_or_404(
        StudyMaterial.objects.select_related('course__domain', 'module__course__domain'),
        id=material_id
    )

    # Determine course and domain
    course = material.course or (material.module.course if material.module else None)
    domain = course.domain if course else None

    # Check student enrollment (staff and superusers bypass)
    if not (request.user.is_staff or request.user.is_superuser):
        if not domain or not check_domain_enrollment(request.user, domain):
            return HttpResponseForbidden("You do not have active enrollment access to this study material.")

    # Check file existence in storage
    if not material.file or not material.file.storage.exists(material.file.name):
        raise Http404("Study material file not found.")

    response = FileResponse(material.file.open('rb'), content_type='application/pdf')
    filename = os.path.basename(material.file.name)
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response
