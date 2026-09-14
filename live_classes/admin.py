from django.contrib import admin
from .models import LiveClass


@admin.register(LiveClass)
class LiveClassAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'domain',
        'mentor_name',
        'scheduled_datetime',
        'duration_minutes',
        'is_completed',
        'is_joinable',
    )
    list_filter = ('domain', 'is_completed', 'scheduled_datetime')
    search_fields = ('title', 'mentor_name', 'description')
    ordering = ('-scheduled_datetime',)
    date_hierarchy = 'scheduled_datetime'

    @admin.display(boolean=True, description='Joinable Now')
    def is_joinable(self, obj):
        return obj.is_joinable()

