from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from domains.models import Domain
from live_classes.models import LiveClass


class Command(BaseCommand):
    help = 'Seeds realistic Live Classes (live now, upcoming, and past recordings) across career domains'

    def handle(self, *args, **options):
        now = timezone.now()

        domains = {d.name: d for d in Domain.objects.all()}
        if not domains:
            self.stdout.write(self.style.ERROR("No domains found. Please seed domains first."))
            return

        web_domain = domains.get('Web Development') or domains.get('Full Stack Web Development') or Domain.objects.first()
        data_domain = domains.get('Data Analytics') or domains.get('Python & Data Science') or Domain.objects.last()
        aiml_domain = domains.get('AI / Machine Learning') or domains.get('Artificial Intelligence') or web_domain
        cloud_domain = domains.get('Cloud Computing') or domains.get('DevOps & Cloud') or web_domain

        classes_data = [
            # 1. LIVE RIGHT NOW (Scheduled 5 minutes ago, duration 60 mins -> currently joinable)
            {
                'domain': web_domain,
                'title': 'Interactive Masterclass: Architecting Scalable REST APIs with Django & DRF',
                'description': (
                    'Live deep-dive with industry tech lead into production Django REST Framework patterns, '
                    'JWT authentication, rate limiting, and query optimization.'
                ),
                'mentor_name': 'Arjun Mehta (Lead Architect @ TechCorp)',
                'scheduled_datetime': now - timedelta(minutes=5),
                'duration_minutes': 75,
                'meeting_link': 'https://meet.google.com/nax-ivo-live',
                'recording_url': '',
                'is_completed': False,
            },
            # 2. UPCOMING TOMORROW (Locked join button)
            {
                'domain': data_domain,
                'title': 'Weekend Workshop: Advanced SQL Window Functions & Cohort Analytics',
                'description': (
                    'Hands-on problem solving session writing complex CTEs, LAG/LEAD calculations, '
                    'and cohort retention models for real-world e-commerce datasets.'
                ),
                'mentor_name': 'Pooja Verma (Staff Data Scientist)',
                'scheduled_datetime': now + timedelta(days=1, hours=4),
                'duration_minutes': 90,
                'meeting_link': 'https://meet.google.com/dat-anal-ytcs',
                'recording_url': '',
                'is_completed': False,
            },
            # 3. UPCOMING IN 3 DAYS
            {
                'domain': aiml_domain,
                'title': 'Hands-on Lab: Fine-Tuning Open-Source LLMs with Hugging Face & LoRA',
                'description': (
                    'Step-by-step guidance on parameter-efficient fine-tuning (PEFT), preparing custom instruction '
                    'datasets, and deploying models to Hugging Face Inference Endpoints.'
                ),
                'mentor_name': 'Dr. Rohan Deshmukh (AI Research Scientist)',
                'scheduled_datetime': now + timedelta(days=3, hours=2),
                'duration_minutes': 120,
                'meeting_link': 'https://meet.google.com/aim-llm-tune',
                'recording_url': '',
                'is_completed': False,
            },
            # 4. PAST COMPLETED WITH RECORDING ARCHIVE
            {
                'domain': web_domain,
                'title': 'Masterclass Archive: Modern React 19 State Management & Server Components',
                'description': (
                    'Exploration of React 19 Actions, useOptimistic, server components, and migration strategies '
                    'for large-scale single-page enterprise web applications.'
                ),
                'mentor_name': 'Kavita Sundaram (Frontend Engineering Manager)',
                'scheduled_datetime': now - timedelta(days=4),
                'duration_minutes': 90,
                'meeting_link': 'https://meet.google.com/rct-past-sess',
                'recording_url': 'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
                'is_completed': True,
            },
            # 5. PAST COMPLETED IN CLOUD / DEVOPS
            {
                'domain': cloud_domain,
                'title': 'Masterclass Archive: Docker Multi-Stage Builds & Kubernetes Production Deployment',
                'description': (
                    'Comprehensive walkthrough containerizing microservices, writing Kubernetes manifests, '
                    'setting up ingress controllers, and zero-downtime rolling updates.'
                ),
                'mentor_name': 'Vikram Rathore (Principal DevOps Architect)',
                'scheduled_datetime': now - timedelta(days=7),
                'duration_minutes': 60,
                'meeting_link': 'https://meet.google.com/k8s-past-live',
                'recording_url': 'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
                'is_completed': True,
            },
        ]

        created_count = 0
        for item in classes_data:
            obj, created = LiveClass.objects.update_or_create(
                title=item['title'],
                defaults=item
            )
            if created:
                created_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully seeded live classes! Created {created_count} new session(s) (Total {LiveClass.objects.count()})."
            )
        )
