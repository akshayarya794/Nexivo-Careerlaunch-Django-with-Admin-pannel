from django.db import models
from django.utils import timezone
from datetime import timedelta


class LiveClass(models.Model):
    domain = models.ForeignKey(
        'domains.Domain',
        on_delete=models.CASCADE,
        related_name='live_classes'
    )
    title = models.CharField(max_length=200)
    description = models.TextField(
        blank=True,
        help_text="Session agenda, pre-requisites, or topic overview"
    )
    mentor_name = models.CharField(
        max_length=150,
        help_text="Name of the instructor, guest speaker, or tech lead"
    )
    scheduled_datetime = models.DateTimeField(
        help_text="Scheduled start date and time"
    )
    duration_minutes = models.PositiveIntegerField(
        default=60,
        help_text="Estimated duration in minutes (e.g. 60, 90, 120)"
    )
    meeting_link = models.URLField(
        max_length=500,
        help_text="Zoom, Google Meet, or YouTube Live stream URL"
    )
    recording_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        help_text="YouTube unlisted, Vimeo, or Drive recording link for past classes"
    )
    is_completed = models.BooleanField(
        default=False,
        help_text="Mark as completed once session concludes"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-scheduled_datetime']
        verbose_name = 'Live Class'
        verbose_name_plural = 'Live Classes'

    def __str__(self):
        return f"{self.title} - {self.domain.name} ({self.scheduled_datetime.strftime('%b %d, %Y %H:%M')})"

    def is_joinable(self):
        """
        PRD Section 9.5: Join button is active only near scheduled time
        (enabled starting 10 minutes before start, active through session duration + 30 mins).
        """
        if self.is_completed:
            return False
        now = timezone.now()
        start_window = self.scheduled_datetime - timedelta(minutes=10)
        end_window = self.scheduled_datetime + timedelta(minutes=self.duration_minutes + 30)
        return start_window <= now <= end_window

    def is_past(self):
        """Returns True if the class has finished or been marked completed."""
        if self.is_completed:
            return True
        now = timezone.now()
        return now > (self.scheduled_datetime + timedelta(minutes=self.duration_minutes))

    def time_status(self):
        """Human-readable time status string."""
        if self.is_completed:
            return "Completed"
        if self.is_joinable():
            return "Live Now"
        now = timezone.now()
        if now < self.scheduled_datetime:
            delta = self.scheduled_datetime - now
            if delta.days == 0:
                hours = delta.seconds // 3600
                minutes = (delta.seconds % 3600) // 60
                if hours > 0:
                    return f"Starts in {hours}h {minutes}m"
                return f"Starts in {minutes}m"
            elif delta.days == 1:
                return "Tomorrow"
            else:
                return f"In {delta.days} days"
        return "Past Session"
