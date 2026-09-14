from django.core.management.base import BaseCommand
from domains.models import Domain
from internships.models import InternshipProgram, Task
from datetime import date, timedelta


class Command(BaseCommand):
    help = 'Seeds initial 4-week internship programs and deliverables across all 5 career domains'

    def handle(self, *args, **options):
        programs_spec = [
            {
                'domain_name': 'Data Analytics',
                'title': 'Data Analytics & Business Intelligence Virtual Internship',
                'description': (
                    'Analyze real-world commercial datasets, build automated SQL extraction scripts, '
                    'engineer key performance metrics, and deliver executive dashboard presentations.'
                ),
                'duration_weeks': 4,
                'tasks': [
                    {
                        'week': 1,
                        'title': 'Data Cleaning & Exploratory Analysis with Python',
                        'desc': 'Clean e-commerce transaction data, handle nulls/anomalies, and compute monthly churn and retention metrics using Pandas.',
                        'links': 'Pandas Documentation | https://pandas.pydata.org/docs/\nKaggle E-Commerce Dataset | https://www.kaggle.com/',
                        'due_days': 7,
                    },
                    {
                        'week': 2,
                        'title': 'SQL Querying & Cohort Retention Analysis',
                        'desc': 'Write optimized multi-table JOINs, window functions (ROW_NUMBER, DENSE_RANK), and CTEs to segment customers by lifetime value.',
                        'links': 'PostgreSQL Window Functions Guide | https://www.postgresql.org/docs/current/tutorial-window.html',
                        'due_days': 14,
                    },
                    {
                        'week': 3,
                        'title': 'Interactive Executive Dashboard in Power BI or Streamlit',
                        'desc': 'Build a dynamic business dashboard showcasing revenue trends, regional performance heatmaps, and product category breakdowns.',
                        'links': 'Streamlit Dashboard Gallery | https://streamlit.io/gallery',
                        'due_days': 21,
                    },
                    {
                        'week': 4,
                        'title': 'Executive Business Brief & Strategic Recommendations',
                        'desc': 'Synthesize analytical findings into an executive PDF presentation with actionable marketing and operational recommendations.',
                        'links': 'HBR Guide to Data Storytelling | https://hbr.org',
                        'due_days': 28,
                    },
                ]
            },
            {
                'domain_name': 'AI/ML',
                'title': 'Machine Learning & AI Engineering Internship',
                'description': (
                    'Develop end-to-end predictive machine learning pipelines, evaluate classification/regression metrics, '
                    'and containerize an inference endpoint.'
                ),
                'duration_weeks': 4,
                'tasks': [
                    {
                        'week': 1,
                        'title': 'Exploratory Data Analysis & Feature Engineering',
                        'desc': 'Perform statistical correlation analysis, outlier clipping, and one-hot encoding on high-dimensional tabular datasets.',
                        'links': 'Scikit-Learn Preprocessing | https://scikit-learn.org/stable/modules/preprocessing.html',
                        'due_days': 7,
                    },
                    {
                        'week': 2,
                        'title': 'Supervised Predictive Modeling & Cross-Validation',
                        'desc': 'Train XGBoost and Random Forest classifiers. Optimize hyperparameters with GridSearchCV and evaluate ROC-AUC curves.',
                        'links': 'XGBoost Python Documentation | https://xgboost.readthedocs.io/',
                        'due_days': 14,
                    },
                    {
                        'week': 3,
                        'title': 'Deep Learning Neural Network / NLP Sentiment Pipeline',
                        'desc': 'Fine-tune a HuggingFace transformer model or build a PyTorch neural net for customer sentiment classification.',
                        'links': 'HuggingFace Transformers Quickstart | https://huggingface.co/docs/transformers',
                        'due_days': 21,
                    },
                    {
                        'week': 4,
                        'title': 'Inference API Service with FastAPI & Deployment',
                        'desc': 'Wrap the serialized ML model in a production FastAPI endpoint with request validation via Pydantic and Docker containerization.',
                        'links': 'FastAPI Tutorial | https://fastapi.tiangolo.com/',
                        'due_days': 28,
                    },
                ]
            },
            {
                'domain_name': 'Cloud Computing',
                'title': 'AWS Cloud Architecture & DevOps Virtual Internship',
                'description': (
                    'Architect highly-available cloud topologies on AWS, automate infrastructure as code, '
                    'and build scalable CI/CD pipelines.'
                ),
                'duration_weeks': 4,
                'tasks': [
                    {
                        'week': 1,
                        'title': 'VPC Network Topology & Security Hardening',
                        'desc': 'Design and provision a multi-AZ VPC with public and private subnets, NAT gateways, and least-privilege security groups.',
                        'links': 'AWS VPC Architecture Whitepaper | https://aws.amazon.com/vpc/',
                        'due_days': 7,
                    },
                    {
                        'week': 2,
                        'title': 'Auto-scaling EC2 Cluster with Application Load Balancer',
                        'desc': 'Configure launch templates, target groups, and dynamic CPU-based auto-scaling policies to handle high traffic surges.',
                        'links': 'AWS Auto Scaling Documentation | https://docs.aws.amazon.com/autoscaling/',
                        'due_days': 14,
                    },
                    {
                        'week': 3,
                        'title': 'Serverless Microservice with AWS Lambda & DynamoDB',
                        'desc': 'Deploy serverless REST endpoints with API Gateway, Python Lambda functions, and NoSQL data persistence in DynamoDB.',
                        'links': 'AWS Serverless Application Model | https://aws.amazon.com/serverless/',
                        'due_days': 21,
                    },
                    {
                        'week': 4,
                        'title': 'CI/CD Pipeline Automation with GitHub Actions',
                        'desc': 'Write automated workflow YAML scripts for linting, running unit tests, building Docker images, and deploying to AWS.',
                        'links': 'GitHub Actions Documentation | https://docs.github.com/en/actions',
                        'due_days': 28,
                    },
                ]
            },
            {
                'domain_name': 'Web Development',
                'title': 'Full-Stack Web Engineering Virtual Internship',
                'description': (
                    'Construct scalable web applications with relational databases, RESTful endpoints, '
                    'Tailwind design systems, and secure authentication flows.'
                ),
                'duration_weeks': 4,
                'tasks': [
                    {
                        'week': 1,
                        'title': 'Database Modeling & Authentication Architecture',
                        'desc': 'Design normalized PostgreSQL schemas with foreign keys, custom user models, and session management.',
                        'links': 'Django Database Optimization | https://docs.djangoproject.com/en/stable/topics/db/optimization/',
                        'due_days': 7,
                    },
                    {
                        'week': 2,
                        'title': 'REST API Development & Third-Party Integration',
                        'desc': 'Build CRUD API endpoints with pagination, token authentication, and external webhook integrations.',
                        'links': 'Django REST Framework | https://www.django-rest-framework.org/',
                        'due_days': 14,
                    },
                    {
                        'week': 3,
                        'title': 'Responsive UI Implementation with Tailwind CSS',
                        'desc': 'Implement component hierarchies, mobile-friendly navigation drawers, modal dialogues, and responsive dashboards.',
                        'links': 'Tailwind CSS Components | https://tailwindcss.com/',
                        'due_days': 21,
                    },
                    {
                        'week': 4,
                        'title': 'Production Containerization & Cloud Deployment',
                        'desc': 'Dockerize the application with Gunicorn and Nginx, configure environment variables, and deploy to cloud hosting.',
                        'links': 'Dockerizing Django Guide | https://docs.docker.com/',
                        'due_days': 28,
                    },
                ]
            },
            {
                'domain_name': 'Cyber Security',
                'title': 'Cyber Defense & Security Operations Virtual Internship',
                'description': (
                    'Conduct vulnerability assessments, analyze network packet captures, '
                    'simulate incident responses, and formulate mitigation playbooks.'
                ),
                'duration_weeks': 4,
                'tasks': [
                    {
                        'week': 1,
                        'title': 'Network Packet Analysis & Intrusion Detection',
                        'desc': 'Inspect PCAP captures in Wireshark, trace suspicious port scans, and extract payload artifacts from malicious sessions.',
                        'links': 'Wireshark User Guide | https://www.wireshark.org/docs/',
                        'due_days': 7,
                    },
                    {
                        'week': 2,
                        'title': 'Web Application Security Audit & OWASP Top 10',
                        'desc': 'Identify SQL injections, XSS vulnerabilities, and broken access controls on vulnerable lab targets with Burp Suite.',
                        'links': 'OWASP Top 10 Security Risks | https://owasp.org/Top10/',
                        'due_days': 14,
                    },
                    {
                        'week': 3,
                        'title': 'SIEM Log Correlation & Incident Response Playbook',
                        'desc': 'Analyze authentication failures, brute-force logs, and draft an incident response triage timeline.',
                        'links': 'NIST Computer Security Incident Handling Guide | https://csrc.nist.gov/',
                        'due_days': 21,
                    },
                    {
                        'week': 4,
                        'title': 'Comprehensive Threat Assessment & Remediation Report',
                        'desc': 'Deliver a formal security audit report detailing detected vulnerabilities, CVSS risk scores, and architectural hardening steps.',
                        'links': 'CVSS v3.1 Calculator | https://www.first.org/cvss/calculator/3.1',
                        'due_days': 28,
                    },
                ]
            },
        ]

        created_programs = 0
        created_tasks = 0

        today = date.today()

        for p_spec in programs_spec:
            # Try to match domain by name or slug
            domain = Domain.objects.filter(name__icontains=p_spec['domain_name']).first()
            if not domain:
                domain = Domain.objects.create(
                    name=p_spec['domain_name'],
                    description=f"{p_spec['domain_name']} Career Track",
                    is_active=True
                )

            prog, created = InternshipProgram.objects.get_or_create(
                domain=domain,
                title=p_spec['title'],
                defaults={
                    'description': p_spec['description'],
                    'duration_weeks': p_spec['duration_weeks'],
                    'is_active': True,
                }
            )
            if created:
                created_programs += 1

            for idx, t_spec in enumerate(p_spec['tasks'], start=1):
                task, t_created = Task.objects.get_or_create(
                    internship_program=prog,
                    week_number=t_spec['week'],
                    title=t_spec['title'],
                    defaults={
                        'description': t_spec['desc'],
                        'resource_links': t_spec['links'],
                        'due_date': today + timedelta(days=t_spec['due_days']),
                        'order': idx,
                    }
                )
                if t_created:
                    created_tasks += 1

        self.stdout.write(self.style.SUCCESS(
            f"Successfully seeded {created_programs} programs and {created_tasks} weekly tasks."
        ))
