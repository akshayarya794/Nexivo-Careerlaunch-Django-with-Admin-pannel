from django.db import models
from django.contrib.auth.models import User
from django.utils.text import slugify
from django.utils import timezone


class InternshipProgram(models.Model):
    domain = models.ForeignKey(
        'domains.Domain',
        on_delete=models.CASCADE,
        related_name='internship_programs'
    )
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, blank=True)
    description = models.TextField()
    duration_weeks = models.PositiveIntegerField(
        default=4,
        help_text="Duration of internship program in weeks (e.g. 4, 8, 12)"
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Archived programs are hidden from students but preserve submissions"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['domain__name', 'title']
        verbose_name = 'Internship Program'
        verbose_name_plural = 'Internship Programs'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def __str__(self):
        status = "Active" if self.is_active else "Archived"
        return f"{self.title} ({self.domain.name}) - {status}"

    def get_active_enrolled_count(self):
        """Returns count of students actively enrolled in this program's domain."""
        from payments.models import Enrollment
        now = timezone.now()
        return Enrollment.objects.filter(
            is_active=True,
            expiry_date__gt=now
        ).filter(models.Q(domain=self.domain) | models.Q(domain__isnull=True)).count()

    def get_submissions_count(self):
        """Returns total historical project submissions tied to this program's tasks."""
        return ProjectSubmission.objects.filter(task__internship_program=self).count()

    def can_hard_delete(self):
        """
        PRD Section 10.2 delete-safety rule:
        Allow hard delete ONLY if zero enrolled students and zero project submissions exist.
        """
        return self.get_active_enrolled_count() == 0 and self.get_submissions_count() == 0


class Task(models.Model):
    internship_program = models.ForeignKey(
        InternshipProgram,
        on_delete=models.CASCADE,
        related_name='tasks'
    )
    week_number = models.PositiveIntegerField(
        default=1,
        help_text="Week number (e.g. Week 1, Week 2)"
    )
    title = models.CharField(max_length=200)
    description = models.TextField(help_text="Detailed problem statement and instructions")
    resource_links = models.TextField(
        blank=True,
        help_text="Starter templates, API documentation, or reference links (one per line)"
    )
    due_date = models.DateField(null=True, blank=True)
    order = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['week_number', 'order', 'id']
        verbose_name = 'Internship Task'
        verbose_name_plural = 'Internship Tasks'

    def __str__(self):
        return f"Week {self.week_number}: {self.title} ({self.internship_program.title})"

    def get_resource_links_list(self):
        """Parses resource_links text into a list of clean URLs or titles."""
        if not self.resource_links:
            return []
        lines = [line.strip() for line in self.resource_links.splitlines() if line.strip()]
        links = []
        for line in lines:
            if '|' in line:
                parts = line.split('|', 1)
                links.append({'title': parts[0].strip(), 'url': parts[1].strip()})
            else:
                links.append({'title': line, 'url': line if line.startswith(('http://', 'https://')) else ''})
        return links


class ProjectSubmission(models.Model):
    SUBMISSION_TYPES = (
        ('url', 'Link / Repository URL'),
        ('file', 'File Upload'),
        ('both', 'File & Link'),
    )

    STATUS_CHOICES = (
        ('pending', 'Pending Review'),
        ('under_review', 'Under Review'),
        ('approved', 'Approved'),
        ('needs_revision', 'Needs Revision'),
        ('rejected', 'Rejected'),
    )

    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='project_submissions'
    )
    # PRD Section 10.2: on_delete=models.PROTECT preserves submission history if task is touched
    task = models.ForeignKey(
        Task,
        on_delete=models.PROTECT,
        related_name='submissions'
    )
    internship_program = models.ForeignKey(
        InternshipProgram,
        on_delete=models.PROTECT,
        related_name='submissions',
        null=True,
        blank=True
    )
    submission_type = models.CharField(
        max_length=20,
        choices=SUBMISSION_TYPES,
        default='url'
    )
    file = models.FileField(
        upload_to='internships/submissions/',
        null=True,
        blank=True,
        help_text="ZIP, PDF, or documentation file upload"
    )
    link_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        help_text="GitHub repo, live deployment, or Google Drive link"
    )
    submission_content = models.TextField(
        blank=True,
        help_text="Student notes, architecture summary, or demo credentials"
    )
    submitted_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=25,
        choices=STATUS_CHOICES,
        default='pending'
    )
    mentor_feedback = models.TextField(
        blank=True,
        help_text="Detailed feedback, code review remarks, and improvement suggestions"
    )
    score = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Score out of 100"
    )
    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_submissions'
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-submitted_at']
        verbose_name = 'Project Submission'
        verbose_name_plural = 'Project Submissions'

    def save(self, *args, **kwargs):
        if not self.internship_program and self.task:
            self.internship_program = self.task.internship_program
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student.username} - {self.task.title} ({self.get_status_display()})"
