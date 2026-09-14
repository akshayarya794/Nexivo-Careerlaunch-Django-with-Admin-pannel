from django.contrib import admin
from .models import ResumeReview, MockInterviewSlot


@admin.register(ResumeReview)
class ResumeReviewAdmin(admin.ModelAdmin):
    list_display = ('student', 'target_role', 'status', 'reviewed_by', 'submitted_at', 'reviewed_at')
    list_filter = ('status', 'submitted_at', 'reviewed_at')
    search_fields = ('student__username', 'student__email', 'target_role', 'notes', 'mentor_feedback')
    readonly_fields = ('submitted_at',)
    fieldsets = (
        ('Submission Info', {
            'fields': ('student', 'resume_file', 'target_role', 'notes', 'submitted_at')
        }),
        ('Review Details', {
            'fields': ('status', 'reviewed_by', 'reviewed_resume_file', 'mentor_feedback', 'reviewed_at')
        }),
    )


@admin.register(MockInterviewSlot)
class MockInterviewSlotAdmin(admin.ModelAdmin):
    list_display = ('student', 'target_domain', 'mentor_name', 'scheduled_datetime', 'status')
    list_filter = ('status', 'target_domain', 'scheduled_datetime')
    search_fields = ('student__username', 'student__email', 'mentor_name', 'feedback_notes')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('Session Details', {
            'fields': ('student', 'target_domain', 'mentor_name', 'scheduled_datetime', 'meeting_link', 'status')
        }),
        ('Post-Interview Feedback', {
            'fields': ('feedback_notes', 'created_at', 'updated_at')
        }),
    )
