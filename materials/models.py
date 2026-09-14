from django.db import models
from django.core.exceptions import ValidationError


class StudyMaterial(models.Model):
    course = models.ForeignKey(
        'domains.Course',
        on_delete=models.CASCADE,
        related_name='materials',
        null=True,
        blank=True,
        help_text="Associate material directly with a course"
    )
    module = models.ForeignKey(
        'domains.Module',
        on_delete=models.CASCADE,
        related_name='materials',
        null=True,
        blank=True,
        help_text="Or associate material with a specific module"
    )
    title = models.CharField(max_length=255)
    file = models.FileField(upload_to='study_materials/', help_text="Upload PDF or notes")
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Study Material'
        verbose_name_plural = 'Study Materials'
        ordering = ['-uploaded_at']

    def clean(self):
        super().clean()
        if not self.course and not self.module:
            raise ValidationError("Please link the study material to either a Course or a Module.")

    def save(self, *args, **kwargs):
        # Auto-set course if module is selected but course isn't
        if self.module and not self.course:
            self.course = self.module.course
        super().save(*args, **kwargs)

    def __str__(self):
        target = self.module.title if self.module else (self.course.title if self.course else "General")
        return f"{self.title} ({target})"
