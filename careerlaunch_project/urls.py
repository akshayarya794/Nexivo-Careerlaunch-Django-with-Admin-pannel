"""
URL configuration for careerlaunch_project project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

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


if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
