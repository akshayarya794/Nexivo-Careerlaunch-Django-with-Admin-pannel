import os
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from domains.models import Domain


class ResumeReview(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending Review'),
        ('under_review', 'Under Review'),
        ('completed', 'Completed'),
        ('rejected', 'Rejected'),
    )

    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='resume_reviews'
    )
    resume_file = models.FileField(
        upload_to='career_services/resumes/',
        help_text="Upload your resume in PDF or DOCX format."
    )
    reviewed_resume_file = models.FileField(
        upload_to='career_services/reviewed_resumes/',
        blank=True,
        null=True,
        help_text="Annotated / reviewed resume uploaded back by mentor or admin."
    )
    target_role = models.CharField(
        max_length=150,
        blank=True,
        help_text="Desired job role or target industry (e.g. Full Stack Developer, Data Analyst)."
    )
    notes = models.TextField(
        blank=True,
        help_text="Notes for the reviewer, key questions, or specific companies targeted."
    )
    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default='pending'
    )
    mentor_feedback = models.TextField(
        blank=True,
        help_text="Detailed feedback, ATS tips, section recommendations, and next steps."
    )
    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_resumes'
    )
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-submitted_at']
        verbose_name = 'Resume Review'
        verbose_name_plural = 'Resume Reviews'

    def __str__(self):
        role = self.target_role or 'Resume'
        return f"{self.student.username} - {role} ({self.get_status_display()})"

    @property
    def filename(self):
        if self.resume_file:
            return os.path.basename(self.resume_file.name)
        return ""

    @property
    def reviewed_filename(self):
        if self.reviewed_resume_file:
            return os.path.basename(self.reviewed_resume_file.name)
        return ""

    @property
    def is_completed(self):
        return self.status == 'completed'


class MockInterviewSlot(models.Model):
    STATUS_CHOICES = (
        ('requested', 'Requested'),
        ('scheduled', 'Scheduled'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    )

    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='mock_interviews'
    )
    target_domain = models.ForeignKey(
        Domain,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='mock_interviews',
        help_text="Domain or track for the technical mock interview."
    )
    mentor_name = models.CharField(
        max_length=120,
        help_text="Name of the industry mentor conducting the mock session."
    )
    scheduled_datetime = models.DateTimeField(
        help_text="Date and time when the mock interview will take place."
    )
    meeting_link = models.URLField(
        blank=True,
        help_text="Google Meet, Zoom, or Microsoft Teams meeting link."
    )
    feedback_notes = models.TextField(
        blank=True,
        help_text="Comprehensive feedback, technical score, body language, and improvement areas."
    )
    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default='scheduled'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-scheduled_datetime']
        verbose_name = 'Mock Interview Slot'
        verbose_name_plural = 'Mock Interview Slots'

    def __str__(self):
        formatted_date = self.scheduled_datetime.strftime('%d %b %Y %H:%M') if self.scheduled_datetime else 'TBD'
        return f"{self.student.username} with {self.mentor_name} ({formatted_date})"

    @property
    def is_upcoming(self):
        if not self.scheduled_datetime:
            return False
        return self.scheduled_datetime >= timezone.now() and self.status in ('requested', 'scheduled')

    @property
    def is_past(self):
        if not self.scheduled_datetime:
            return False
        return self.scheduled_datetime < timezone.now()

    @property
    def can_join(self):
        """Meeting link is active starting 15 minutes before scheduled time up to 2 hours after."""
        if not self.meeting_link or self.status != 'scheduled' or not self.scheduled_datetime:
            return False
        now = timezone.now()
        start_join_window = self.scheduled_datetime - timezone.timedelta(minutes=15)
        end_join_window = self.scheduled_datetime + timezone.timedelta(hours=2)
        return start_join_window <= now <= end_join_window
