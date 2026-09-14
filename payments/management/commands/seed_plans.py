from django.core.management.base import BaseCommand
from payments.models import Plan


class Command(BaseCommand):
    help = 'Seeds the 3 initial pricing plans matching PRD Section 11'

    def handle(self, *args, **options):
        plans_data = [
            {
                'name': 'Basic Plan',
                'slug': 'basic-plan',
                'tagline': 'Ideal for self-paced learners building strong technical foundations.',
                'price': 1499.00,
                'original_price': 3999.00,
                'duration_days': 90,
                'is_popular': False,
                'features': [
                    'Full access to recorded lectures & domain modules',
                    'Downloadable study notes & cheatsheets',
                    'Official Course Completion Certificate',
                    'Self-assessment quizzes & practical exercises',
                    'Community forum access',
                ]
            },
            {
                'name': 'Internship Plan',
                'slug': 'internship-plan',
                'tagline': 'Our flagship practical program with mentor guidance and real tasks.',
                'price': 3499.00,
                'original_price': 7999.00,
                'duration_days': 180,
                'is_popular': True,
                'features': [
                    'Everything in Basic Plan included',
                    'Virtual / Simulated Internship Program (4–8 Weeks)',
                    'Weekly industry project tasks & assignments',
                    'Mentor code review & personalized feedback',
                    'Weekly live masterclasses & doubt solving',
                    'Verifiable Internship Certificate with QR code',
                ]
            },
            {
                'name': 'Premium Career Plan',
                'slug': 'premium-career-plan',
                'tagline': 'Complete job-readiness suite with 1-on-1 placement support.',
                'price': 6999.00,
                'original_price': 14999.00,
                'duration_days': 365,
                'is_popular': False,
                'features': [
                    'Everything in Internship Plan included',
                    'Real-world client capstone project integration',
                    'ATS-friendly resume building & human review',
                    '1-on-1 mock interview preparation sessions',
                    'LinkedIn profile audit & optimization',
                    'Letter of Recommendation (LOR) & Offer Letter',
                    'Priority placement assistance & job referrals',
                ]
            },
        ]

        for p_data in plans_data:
            plan, created = Plan.objects.get_or_create(
                slug=p_data['slug'],
                defaults=p_data
            )
            if not created:
                for key, val in p_data.items():
                    setattr(plan, key, val)
                plan.save()
            action = "Created" if created else "Updated"
            self.stdout.write(self.style.SUCCESS(f"{action} plan: {plan.name} (INR {plan.price:,.0f})"))
