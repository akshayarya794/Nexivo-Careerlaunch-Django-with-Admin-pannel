import uuid
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.urls import reverse


class CertificateTemplate(models.Model):
    CERTIFICATE_TYPE_CHOICES = (
        ('course_completion', 'Course Completion'),
        ('internship', 'Internship Certificate'),
    )

    certificate_type = models.CharField(
        max_length=50,
        choices=CERTIFICATE_TYPE_CHOICES,
        unique=True
    )
    title = models.CharField(max_length=150, default="Certificate of Completion")
    template_html = models.TextField(
        blank=True,
        help_text="Custom HTML/CSS template for rendering certificate PDF"
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.get_certificate_type_display()} Template"


class Certificate(models.Model):
    CERTIFICATE_TYPE_CHOICES = (
        ('course_completion', 'Course Completion'),
        ('internship', 'Internship Certificate'),
    )

    student = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='certificates'
    )
    certificate_type = models.CharField(
        max_length=50,
        choices=CERTIFICATE_TYPE_CHOICES,
        default='internship'
    )
    related_course = models.ForeignKey(
        'domains.Course',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='issued_certificates'
    )
    related_internship = models.ForeignKey(
        'internships.InternshipProgram',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='issued_certificates'
    )

    # Unique 128-bit UUID for cryptographic authenticity
    certificate_id = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
        db_index=True
    )

    # Formatted display credential ID matching official Nexivo standard (e.g. NXV26WEB10248)
    credential_id = models.CharField(
        max_length=60,
        unique=True,
        blank=True,
        db_index=True,
        help_text="Official display credential ID (e.g., NXV26WEB10248)"
    )

    track_title = models.CharField(
        max_length=200,
        blank=True,
        help_text="E.g. Web Development, Data Analytics, Python & AI"
    )
    duration_text = models.CharField(
        max_length=150,
        blank=True,
        default="1ST JUNE 2025 – 1ST JULY 2025",
        help_text="E.g. 1ST JUNE 2025 – 1ST JULY 2025 or 4 Weeks (120 Hours)"
    )

    issue_date = models.DateField(default=timezone.now)
    pdf_file = models.FileField(
        upload_to='certificates/pdfs/',
        blank=True,
        null=True,
        help_text="Generated PDF certificate file"
    )
    is_verified = models.BooleanField(
        default=True,
        help_text="Designates whether this credential is valid and publicly verifiable"
    )
    issued_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='certificates_authorized'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-issue_date', '-created_at']
        verbose_name = 'Certificate'
        verbose_name_plural = 'Certificates'

    def save(self, *args, **kwargs):
        if not self.credential_id:
            # Generate official Nexivo formatted credential ID e.g. NXV26WEB10248
            year = self.issue_date.strftime('%y') if self.issue_date else timezone.now().strftime('%y')
            domain_code = "GEN"
            if self.related_internship and self.related_internship.domain:
                domain_code = self.related_internship.domain.name[:3].upper()
            elif self.related_course and self.related_course.domain:
                domain_code = self.related_course.domain.name[:3].upper()
            short_uuid = str(self.certificate_id).replace('-', '')[:5].upper()
            self.credential_id = f"NXV{year}{domain_code}{short_uuid}"

        if not self.track_title:
            if self.related_internship:
                self.track_title = self.related_internship.domain.name if self.related_internship.domain else self.related_internship.title
            elif self.related_course:
                self.track_title = self.related_course.domain.name if self.related_course.domain else self.related_course.title
            else:
                self.track_title = "Professional Training"

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.credential_id} — {self.student.get_full_name() or self.student.username} ({self.track_title})"

    def get_recipient_name(self):
        full_name = self.student.get_full_name()
        if full_name and full_name.strip():
            return full_name.strip()
        return self.student.username

    def get_domain_name(self):
        if self.related_internship and self.related_internship.domain:
            return self.related_internship.domain.name
        if self.related_course and self.related_course.domain:
            return self.related_course.domain.name
        return self.track_title

    def get_verification_url(self, request=None):
        verify_path = reverse('certificates:public_verify', kwargs={'certificate_id': str(self.certificate_id)})
        if request:
            return request.build_absolute_uri(verify_path)
        return f"/verify/{self.certificate_id}/"

