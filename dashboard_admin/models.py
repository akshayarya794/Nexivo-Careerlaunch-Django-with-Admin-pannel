from django.db import models
from django.contrib.auth.models import User


class EmailBroadcastLog(models.Model):
    SEGMENT_CHOICES = (
        ('individual', 'Individual Student'),
        ('all_students', 'All Registered Students'),
        ('all_enrolled', 'All Active Enrolled Students'),
        ('basic_plan', 'Basic Plan Enrolled Students'),
        ('internship_plan', 'Internship Plan Enrolled Students'),
        ('premium_plan', 'Premium Career Plan Enrolled Students'),
        ('domain', 'Domain Enrolled Students'),
        ('unverified', 'Unverified Accounts'),
    )

    sender = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sent_email_broadcasts'
    )
    recipient_segment = models.CharField(max_length=100, choices=SEGMENT_CHOICES)
    recipient_count = models.PositiveIntegerField(default=0)
    target_summary = models.CharField(max_length=255, blank=True)
    template_used = models.CharField(max_length=100, blank=True, default='custom')
    subject = models.CharField(max_length=255)
    body = models.TextField()
    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-sent_at']
        verbose_name = 'Email Broadcast Log'
        verbose_name_plural = 'Email Broadcast Logs'

    def __str__(self):
        return f"'{self.subject}' to {self.recipient_count} recipient(s) on {self.sent_at:%d %b %Y %H:%M}"
