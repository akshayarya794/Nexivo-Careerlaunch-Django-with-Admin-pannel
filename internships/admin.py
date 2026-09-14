from django.contrib import admin
from .models import InternshipProgram, Task, ProjectSubmission


class TaskInline(admin.TabularInline):
    model = Task
    extra = 1
    fields = ('week_number', 'title', 'due_date', 'order')
    show_change_link = True


@admin.register(InternshipProgram)
class InternshipProgramAdmin(admin.ModelAdmin):
    list_display = ('title', 'domain', 'duration_weeks', 'is_active', 'get_tasks_count', 'created_at')
    list_filter = ('domain', 'is_active', 'created_at')
    search_fields = ('title', 'description', 'domain__name')
    prepopulated_fields = {'slug': ('title',)}
    inlines = [TaskInline]

    def get_tasks_count(self, obj):
        return obj.tasks.count()
    get_tasks_count.short_description = 'Tasks'


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('title', 'internship_program', 'week_number', 'due_date', 'order', 'get_submissions_count')
    list_filter = ('internship_program__domain', 'internship_program', 'week_number')
    search_fields = ('title', 'description', 'internship_program__title')
    list_editable = ('week_number', 'order')

    def get_submissions_count(self, obj):
        return obj.submissions.count()
    get_submissions_count.short_description = 'Submissions'


@admin.register(ProjectSubmission)
class ProjectSubmissionAdmin(admin.ModelAdmin):
    list_display = ('student', 'task', 'submission_type', 'status', 'score', 'reviewed_by', 'submitted_at')
    list_filter = ('status', 'submission_type', 'submitted_at')
    search_fields = ('student__username', 'student__email', 'task__title', 'submission_content')
    readonly_fields = ('submitted_at', 'updated_at')
