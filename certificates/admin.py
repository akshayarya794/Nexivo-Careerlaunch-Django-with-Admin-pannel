from django.contrib import admin
from .models import Certificate, CertificateTemplate


@admin.register(CertificateTemplate)
class CertificateTemplateAdmin(admin.ModelAdmin):
    list_display = ('certificate_type', 'title', 'is_active', 'updated_at')
    list_filter = ('certificate_type', 'is_active')


@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    list_display = (
        'credential_id',
        'student',
        'certificate_type',
        'track_title',
        'issue_date',
        'is_verified',
    )
    list_filter = ('certificate_type', 'is_verified', 'issue_date')
    search_fields = (
        'credential_id',
        'certificate_id',
        'student__username',
        'student__email',
        'student__first_name',
        'student__last_name',
        'track_title',
    )
    readonly_fields = ('certificate_id', 'credential_id', 'created_at', 'updated_at')
    ordering = ('-issue_date', '-created_at')

