import os
import django
from django.core.files.base import ContentFile

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'careerlaunch_project.settings')
django.setup()

from domains.models import Domain, Course, Module, Lesson
from materials.models import StudyMaterial

print("Seeding initial catalog data...")

domains_data = [
    {
        'name': 'Data Analytics',
        'slug': 'data-analytics',
        'description': 'Master Python, SQL, Power BI, and Tableau. Work on real industry datasets and create executive business dashboards.',
        'courses': [
            {
                'title': 'Python for Data Analysis & Business Intelligence',
                'description': 'Comprehensive hands-on training from core Python syntax to advanced data manipulation with Pandas and NumPy.',
                'order': 1,
                'modules': [
                    {
                        'title': 'Python & Data Wrangling Foundations',
                        'order': 1,
                        'lessons': [
                            {
                                'title': 'Introduction to DataFrames & NumPy Arrays',
                                'video_embed_url': 'https://www.youtube.com/watch?v=vmEHCJofslg',
                                'duration_minutes': 25,
                                'order': 1
                            },
                            {
                                'title': 'Data Cleaning, Null Handling & Transformations',
                                'video_embed_url': 'https://www.youtube.com/watch?v=bDhvCp3_lYw',
                                'duration_minutes': 35,
                                'order': 2
                            },
                        ]
                    },
                    {
                        'title': 'Visual Exploratory Data Analysis (EDA)',
                        'order': 2,
                        'lessons': [
                            {
                                'title': 'Seaborn & Matplotlib Production Visualizations',
                                'video_embed_url': 'https://www.youtube.com/watch?v=a9UrKTVEeZA',
                                'duration_minutes': 30,
                                'order': 1
                            }
                        ]
                    }
                ]
            }
        ]
    },
    {
        'name': 'AI/ML',
        'slug': 'ai-ml',
        'description': 'Build predictive machine learning models, understand deep learning architectures, and deploy AI APIs to production.',
        'courses': [
            {
                'title': 'Practical Machine Learning & Deep Learning',
                'description': 'From statistical regression to modern neural networks and scikit-learn pipelines.',
                'order': 1,
                'modules': [
                    {
                        'title': 'Supervised Machine Learning Algorithms',
                        'order': 1,
                        'lessons': [
                            {
                                'title': 'Linear & Logistic Regression from Scratch',
                                'video_embed_url': 'https://www.youtube.com/watch?v=4b4MUYve_U8',
                                'duration_minutes': 40,
                                'order': 1
                            }
                        ]
                    }
                ]
            }
        ]
    },
    {
        'name': 'Cloud Computing',
        'slug': 'cloud-computing',
        'description': 'Learn AWS, Microsoft Azure, Docker containers, and CI/CD automation for high-availability enterprise cloud systems.',
        'courses': [
            {
                'title': 'AWS Cloud Practitioner & Solutions Architecture',
                'description': 'Deploy scalable EC2 instances, S3 storage buckets, and VPC secure networks.',
                'order': 1,
                'modules': [
                    {
                        'title': 'AWS Core Infrastructure & Services',
                        'order': 1,
                        'lessons': [
                            {
                                'title': 'Configuring Virtual Private Cloud (VPC) & EC2',
                                'video_embed_url': 'https://www.youtube.com/watch?v=3hLmDS179YE',
                                'duration_minutes': 35,
                                'order': 1
                            }
                        ]
                    }
                ]
            }
        ]
    },
    {
        'name': 'Web Development',
        'slug': 'web-development',
        'description': 'Become a full-stack engineer mastering HTML5, CSS3, Tailwind CSS, JavaScript, Django, and modern frontend frameworks.',
        'courses': [
            {
                'title': 'Full Stack Web Engineering with Django & React',
                'description': 'Build real SaaS applications with authentication, databases, and responsive UI.',
                'order': 1,
                'modules': [
                    {
                        'title': 'Django Backend Architecture & REST APIs',
                        'order': 1,
                        'lessons': [
                            {
                                'title': 'Building Robust REST APIs with Django',
                                'video_embed_url': 'https://www.youtube.com/watch?v=F5mRW0jo-U4',
                                'duration_minutes': 45,
                                'order': 1
                            }
                        ]
                    }
                ]
            }
        ]
    },
    {
        'name': 'Cyber Security',
        'slug': 'cyber-security',
        'description': 'Ethical hacking, network vulnerability assessment, SOC operations, and enterprise defense strategies.',
        'courses': [
            {
                'title': 'Ethical Hacking & Network Defense Fundamentals',
                'description': 'Hands-on network analysis, packet inspection, and vulnerability remediation.',
                'order': 1,
                'modules': [
                    {
                        'title': 'Network Security & Traffic Analysis',
                        'order': 1,
                        'lessons': [
                            {
                                'title': 'Wireshark Packet Analysis & Nmap Scans',
                                'video_embed_url': 'https://www.youtube.com/watch?v=4t4kBkMsDbQ',
                                'duration_minutes': 30,
                                'order': 1
                            }
                        ]
                    }
                ]
            }
        ]
    },
]

for d_info in domains_data:
    domain, _ = Domain.objects.get_or_create(
        slug=d_info['slug'],
        defaults={'name': d_info['name'], 'description': d_info['description'], 'is_active': True}
    )
    domain.name = d_info['name']
    domain.description = d_info['description']
    domain.is_active = True
    domain.save()

    for c_info in d_info.get('courses', []):
        course, _ = Course.objects.get_or_create(
            domain=domain,
            title=c_info['title'],
            defaults={'description': c_info['description'], 'order': c_info['order'], 'is_active': True}
        )
        course.description = c_info['description']
        course.save()

        for m_info in c_info.get('modules', []):
            module, _ = Module.objects.get_or_create(
                course=course,
                title=m_info['title'],
                defaults={'order': m_info['order']}
            )

            for l_info in m_info.get('lessons', []):
                lesson, _ = Lesson.objects.get_or_create(
                    module=module,
                    title=l_info['title'],
                    defaults={
                        'video_embed_url': l_info['video_embed_url'],
                        'duration_minutes': l_info['duration_minutes'],
                        'order': l_info['order']
                    }
                )
                lesson.video_embed_url = l_info['video_embed_url']
                lesson.duration_minutes = l_info['duration_minutes']
                lesson.save()

# Seed study materials
python_course = Course.objects.filter(title__icontains='Python for Data Analysis').first()
if python_course:
    m1 = python_course.modules.first()
    mat1, _ = StudyMaterial.objects.get_or_create(
        course=python_course,
        module=m1,
        title='Pandas & NumPy Quick Cheatsheet (PDF)',
    )
    if not mat1.file:
        dummy_pdf_content = b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n3 0 obj<</Type/Page/MediaBox[0 0 612 792]/Parent 2 0 R/Resources<<>>>>endobj\nxref\n0 4\n0000000000 65535 f\n0000000009 00000 n\n0000000052 00000 n\n0000000101 00000 n\ntrailer<</Size 4/Root 1 0 R>>\nstartxref\n185\n%%EOF"
        mat1.file.save('pandas_numpy_cheatsheet.pdf', ContentFile(dummy_pdf_content), save=True)

    mat2, _ = StudyMaterial.objects.get_or_create(
        course=python_course,
        title='Data Cleaning Checklist & Common Methods',
    )
    if not mat2.file:
        mat2.file.save('data_cleaning_checklist.pdf', ContentFile(b"%PDF-1.4\n%%EOF"), save=True)

print("Catalog data seeded successfully!")
