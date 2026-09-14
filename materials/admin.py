import os
from django.contrib import admin
from .models import StudyMaterial


@admin.register(StudyMaterial)
class StudyMaterialAdmin(admin.ModelAdmin):
    list_display = ('title', 'course', 'module', 'get_file_name', 'uploaded_at')
    list_filter = ('course__domain', 'course', 'uploaded_at')
    search_fields = ('title', 'course__title', 'module__title', 'course__domain__name')
    date_hierarchy = 'uploaded_at'
    autocomplete_fields = []

    def get_file_name(self, obj):
        return os.path.basename(obj.file.name) if obj.file else '-'
    get_file_name.short_description = 'File'
