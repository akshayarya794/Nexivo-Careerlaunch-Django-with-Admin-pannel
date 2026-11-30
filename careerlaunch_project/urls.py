"""
URL configuration for careerlaunch_project project.
"""
import os
from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static
from django.views.static import serve
from django.http import Http404, HttpResponseForbidden
from django.db import models


def protected_media_serve(request, path):
    """
    Security gate for /media/ requests:
    - Truly public assets (e.g. domain_icons/, profile_photos/) are served directly.
    - Private assets (study_materials/, career_services/, internships/, certificates/)
      strictly enforce authentication, active enrollment, or student ownership.
    """
    clean_path = os.path.normpath(path).replace('\\', '/')
    if clean_path.startswith('..') or clean_path.startswith('/') or clean_path.startswith('\\'):
        raise Http404("Invalid file path.")

    # 1. Truly public media subdirectories
    public_prefixes = ('domain_icons/', 'profile_photos/')
    if any(clean_path.startswith(prefix) for prefix in public_prefixes):
        return serve(request, clean_path, document_root=settings.MEDIA_ROOT)

    # 2. Private uploads require authenticated user
    if not request.user.is_authenticated:
        return HttpResponseForbidden("Authentication required to access this file.")

    # Staff and superusers have operational access
    if request.user.is_staff or request.user.is_superuser:
        return serve(request, clean_path, document_root=settings.MEDIA_ROOT)

    # 3. Private Study Materials: require domain enrollment
    if clean_path.startswith('study_materials/'):
        from materials.models import StudyMaterial
        from domains.permissions import check_domain_enrollment
        base_name = os.path.basename(clean_path)
        material = StudyMaterial.objects.filter(
            models.Q(file=clean_path) | models.Q(file__endswith=base_name)
        ).select_related('course__domain', 'module__course__domain').first()
        if material:
            course = material.course or (material.module.course if material.module else None)
            domain = course.domain if course else None
            if domain and check_domain_enrollment(request.user, domain):
                return serve(request, clean_path, document_root=settings.MEDIA_ROOT)
        return HttpResponseForbidden("Active domain enrollment required to access this study material.")

    # 4. Private Resumes: require student ownership
    if clean_path.startswith('career_services/'):
        from career_services.models import ResumeReview
        base_name = os.path.basename(clean_path)
        review = ResumeReview.objects.filter(
            models.Q(resume_file=clean_path) | models.Q(reviewed_resume_file=clean_path) |
            models.Q(resume_file__endswith=base_name) | models.Q(reviewed_resume_file__endswith=base_name)
        ).first()
        if review and review.student == request.user:
            return serve(request, clean_path, document_root=settings.MEDIA_ROOT)
        return HttpResponseForbidden("You are not authorized to view this resume.")

    # 5. Private Internship Submissions: require student ownership
    if clean_path.startswith('internships/submissions/'):
        from internships.models import ProjectSubmission
        base_name = os.path.basename(clean_path)
        sub = ProjectSubmission.objects.filter(
            models.Q(file=clean_path) | models.Q(file__endswith=base_name)
        ).first()
        if sub and sub.student == request.user:
            return serve(request, clean_path, document_root=settings.MEDIA_ROOT)
        return HttpResponseForbidden("You are not authorized to view this submission file.")

    # 6. Private Certificates: require student ownership
    if clean_path.startswith('certificates/'):
        from certificates.models import Certificate
        base_name = os.path.basename(clean_path)
        cert = Certificate.objects.filter(
            models.Q(pdf_file=clean_path) | models.Q(pdf_file__endswith=base_name)
        ).first()
        if cert and cert.student == request.user:
            return serve(request, clean_path, document_root=settings.MEDIA_ROOT)
        return HttpResponseForbidden("You are not authorized to view this certificate.")

    # Unrecognized or protected paths
    raise Http404("File not found or access denied.")


urlpatterns = [
    path('admin/', admin.site.urls),
    path('dashboard-admin/', include('dashboard_admin.urls')),
    path('', include('core.urls')),
    path('', include('domains.urls')),
    path('', include('materials.urls')),
    path('', include('internships.urls')),
    path('', include('live_classes.urls')),
    path('', include('certificates.urls')),
    path('', include('career_services.urls')),
    path('', include('payments.urls')),
    path('', include('accounts.urls')),
]

if not getattr(settings, 'USE_S3', False) and hasattr(settings, 'MEDIA_ROOT'):
    urlpatterns += [
        re_path(r'^media/(?P<path>.*)$', protected_media_serve),
    ]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])

