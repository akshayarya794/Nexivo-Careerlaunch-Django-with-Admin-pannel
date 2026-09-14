from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import date
from certificates.models import Certificate
from certificates.services import generate_certificate_pdf
from internships.models import InternshipProgram
from domains.models import Domain


class Command(BaseCommand):
    help = 'Seeds realistic demo certificates matching official Nexivo Technology credentials'

    def handle(self, *args, **options):
        # 1. Ensure a student user exists (e.g. Yash Pandey or first student)
        student = User.objects.filter(username='yash_pandey').first()
        if not student:
            student = User.objects.filter(is_staff=False).first()
        if not student:
            student = User.objects.create_user(
                username='yash_pandey',
                email='yash.pandey@example.com',
                first_name='YASH',
                last_name='PANDEY',
                password='Password@123'
            )
        else:
            if not (student.first_name and student.last_name):
                student.first_name = 'Yash'
                student.last_name = 'Pandey'
                student.save(update_fields=['first_name', 'last_name'])

        # 2. Domain / Internship program
        web_domain = Domain.objects.filter(name__icontains='Web').first() or Domain.objects.first()
        internship = InternshipProgram.objects.filter(domain=web_domain).first()

        # 3. Create the Certificate matching the official sample
        cert, created = Certificate.objects.update_or_create(
            credential_id='NXV26WEB10248',
            defaults={
                'student': student,
                'certificate_type': 'internship',
                'related_internship': internship,
                'track_title': 'Web Development',
                'duration_text': '1ST JUNE 2025 – 1ST JULY 2025',
                'issue_date': date(2026, 10, 10),
                'is_verified': True,
            }
        )

        # 4. Generate PDF
        generate_certificate_pdf(cert, save_to_model=True)
        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully seeded certificate {cert.credential_id} for {cert.get_recipient_name()}!"
            )
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Public Verification URL: /verify/{cert.certificate_id}/ or /verify/?id={cert.credential_id}"
            )
        )
