from django.shortcuts import render
from django.db.models import Count
from domains.models import Domain


def landing_page_view(request):
    domains = Domain.objects.filter(is_active=True).annotate(
        course_count=Count('courses')
    ).order_by('name')

    pricing_plans = [
        {
            'name': 'Basic Plan',
            'tagline': 'Ideal for self-paced learners building strong foundations.',
            'price': '1,499',
            'original_price': '3,999',
            'duration': '90 Days Access',
            'popular': False,
            'features': [
                'Full access to recorded lectures & modules',
                'Downloadable study notes & curated code files',
                'Official Course Completion Certificate',
                'Self-assessment quizzes & exercises',
                'Community forum access',
            ],
            'button_text': 'Get Started with Basic',
            'button_class': 'bg-slate-900 hover:bg-slate-800 text-white',
        },
        {
            'name': 'Internship Plan',
            'tagline': 'Our flagship practical program with mentor guidance and real tasks.',
            'price': '3,499',
            'original_price': '7,999',
            'duration': '180 Days Access',
            'popular': True,
            'features': [
                'Everything in Basic Plan included',
                'Virtual / Simulated Internship Program (4–8 Weeks)',
                'Weekly industry project tasks & assignments',
                'Mentor code review & personalized feedback',
                'Weekly live masterclasses & doubt solving',
                'Verifiable Experience / Internship Certificate with QR code',
            ],
            'button_text': 'Enroll in Internship Plan',
            'button_class': 'bg-indigo-600 hover:bg-indigo-700 text-white shadow-lg shadow-indigo-200',
        },
        {
            'name': 'Premium Career Plan',
            'tagline': 'Complete job-readiness suite with 1-on-1 placement support.',
            'price': '6,999',
            'original_price': '14,999',
            'duration': '1 Year Access',
            'popular': False,
            'features': [
                'Everything in Internship Plan included',
                'Real-world client capstone project integration',
                'ATS-friendly resume building & expert human review',
                '1-on-1 mock interview preparation sessions',
                'LinkedIn profile audit & optimization',
                'Letter of Recommendation (LOR) & Offer Letter',
                'Priority placement assistance & job referrals',
            ],
            'button_text': 'Launch My Career',
            'button_class': 'bg-slate-900 hover:bg-slate-800 text-white',
        },
    ]

    context = {
        'domains': domains,
        'pricing_plans': pricing_plans,
    }
    return render(request, 'core/index.html', context)
