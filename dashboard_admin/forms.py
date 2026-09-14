from django import forms
from django.contrib.auth.models import User
from internships.models import InternshipProgram, Task, ProjectSubmission
from live_classes.models import LiveClass
from domains.models import Domain
from career_services.models import ResumeReview, MockInterviewSlot


class LiveClassAdminForm(forms.ModelForm):
    scheduled_datetime = forms.DateTimeField(
        widget=forms.DateTimeInput(
            attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
                'type': 'datetime-local'
            },
            format='%Y-%m-%dT%H:%M'
        ),
        input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M']
    )

    class Meta:
        model = LiveClass
        fields = (
            'domain',
            'title',
            'mentor_name',
            'scheduled_datetime',
            'duration_minutes',
            'meeting_link',
            'recording_url',
            'description',
            'is_completed',
        )
        widgets = {
            'domain': forms.Select(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800'
            }),
            'title': forms.TextInput(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
                'placeholder': 'e.g. Masterclass: Building Production REST APIs with Django & DRF'
            }),
            'mentor_name': forms.TextInput(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
                'placeholder': 'e.g. Rahul Sharma (Senior Backend Engineer)'
            }),
            'duration_minutes': forms.NumberInput(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
                'min': 15,
                'max': 300
            }),
            'meeting_link': forms.URLInput(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
                'placeholder': 'https://meet.google.com/xyz-abcd-efg or Zoom link'
            }),
            'recording_url': forms.URLInput(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
                'placeholder': 'https://youtu.be/... or Google Drive recording URL (optional)'
            }),
            'description': forms.Textarea(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
                'rows': 4,
                'placeholder': 'Agenda, prerequisites, key learning objectives, and interactive topics...'
            }),
            'is_completed': forms.CheckboxInput(attrs={
                'class': 'w-5 h-5 rounded text-indigo-600 focus:ring-indigo-500 border-slate-300'
            }),
        }



class InternshipProgramAdminForm(forms.ModelForm):
    class Meta:
        model = InternshipProgram
        fields = ('domain', 'title', 'description', 'duration_weeks', 'is_active')
        widgets = {
            'domain': forms.Select(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800'
            }),
            'title': forms.TextInput(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
                'placeholder': 'e.g. AI & Deep Learning Virtual Internship'
            }),
            'description': forms.Textarea(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
                'rows': 4,
                'placeholder': 'Overview of the internship track, industry tools, and expected outcomes...'
            }),
            'duration_weeks': forms.NumberInput(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
                'min': 1,
                'max': 52
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'w-5 h-5 rounded text-indigo-600 focus:ring-indigo-500 border-slate-300 rounded'
            }),
        }


class TaskAdminForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ('week_number', 'title', 'description', 'resource_links', 'due_date', 'order')
        widgets = {
            'week_number': forms.NumberInput(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
                'min': 1,
                'max': 52
            }),
            'title': forms.TextInput(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
                'placeholder': 'e.g. Data Preprocessing & Exploratory Analysis'
            }),
            'description': forms.Textarea(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
                'rows': 5,
                'placeholder': 'Detailed requirements, problem statement, datasets, and acceptance criteria...'
            }),
            'resource_links': forms.Textarea(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
                'rows': 3,
                'placeholder': 'One link per line (e.g. Starter Repo | https://github.com/naxivo/starter)'
            }),
            'due_date': forms.DateInput(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
                'type': 'date'
            }),
            'order': forms.NumberInput(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
                'min': 1
            }),
        }


class SubmissionReviewForm(forms.ModelForm):
    class Meta:
        model = ProjectSubmission
        fields = ('status', 'score', 'mentor_feedback')
        widgets = {
            'status': forms.Select(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800 font-semibold'
            }),
            'score': forms.NumberInput(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
                'min': 0,
                'max': 100,
                'placeholder': 'Score out of 100 (optional)'
            }),
            'mentor_feedback': forms.Textarea(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
                'rows': 5,
                'placeholder': 'Actionable feedback for the student: what was done well, code quality remarks, and suggestions for improvement...'
            }),
        }


class CertificateIssueForm(forms.ModelForm):
    class Meta:
        from certificates.models import Certificate
        model = Certificate
        fields = (
            'student',
            'certificate_type',
            'related_internship',
            'related_course',
            'track_title',
            'duration_text',
            'issue_date',
            'is_verified',
        )
        widgets = {
            'student': forms.Select(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800 font-semibold'
            }),
            'certificate_type': forms.Select(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800'
            }),
            'related_internship': forms.Select(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800'
            }),
            'related_course': forms.Select(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800'
            }),
            'track_title': forms.TextInput(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
                'placeholder': 'e.g. Web Development or Data Analytics'
            }),
            'duration_text': forms.TextInput(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
                'placeholder': 'e.g. 1ST JUNE 2025 – 1ST JULY 2025'
            }),
            'issue_date': forms.DateInput(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
                'type': 'date'
            }),
            'is_verified': forms.CheckboxInput(attrs={
                'class': 'w-5 h-5 rounded text-indigo-600 focus:ring-indigo-500 border-slate-300'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['related_internship'].required = False
        self.fields['related_course'].required = False
        self.fields['track_title'].required = False
        self.fields['student'].label_from_instance = lambda obj: f"{obj.get_full_name() or obj.username} ({obj.email})"


class ResumeReviewAdminForm(forms.ModelForm):
    class Meta:
        model = ResumeReview
        fields = ['status', 'reviewed_resume_file', 'mentor_feedback']
        widgets = {
            'status': forms.Select(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800'
            }),
            'reviewed_resume_file': forms.FileInput(attrs={
                'class': 'block w-full text-sm text-slate-500 file:mr-4 file:py-2.5 file:px-4 file:rounded-xl file:border-0 file:text-sm file:font-semibold file:bg-indigo-50 file:text-indigo-700 hover:file:bg-indigo-100 border border-slate-200 rounded-xl cursor-pointer bg-slate-50 focus:outline-none',
                'accept': '.pdf,.docx,.doc'
            }),
            'mentor_feedback': forms.Textarea(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
                'rows': 5,
                'placeholder': 'Provide structured feedback: ATS readability, action verbs, project presentation, and clear recommendations...'
            }),
        }


class MockInterviewSlotAdminForm(forms.ModelForm):
    scheduled_datetime = forms.DateTimeField(
        widget=forms.DateTimeInput(
            attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
                'type': 'datetime-local'
            },
            format='%Y-%m-%dT%H:%M'
        ),
        input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M']
    )

    class Meta:
        model = MockInterviewSlot
        fields = [
            'student',
            'target_domain',
            'mentor_name',
            'scheduled_datetime',
            'meeting_link',
            'status',
            'feedback_notes'
        ]
        widgets = {
            'student': forms.Select(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800'
            }),
            'target_domain': forms.Select(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800'
            }),
            'mentor_name': forms.TextInput(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
                'placeholder': 'e.g. Mukesh Kumar (Tech Lead / Mentor)'
            }),
            'meeting_link': forms.URLInput(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
                'placeholder': 'https://meet.google.com/xyz-abcd-efg'
            }),
            'status': forms.Select(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800'
            }),
            'feedback_notes': forms.Textarea(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
                'rows': 4,
                'placeholder': 'Detailed evaluation: coding skills, system design answers, communication, and overall hire recommendation...'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['student'].label_from_instance = lambda obj: f"{obj.get_full_name() or obj.username} ({obj.email})"
        self.fields['target_domain'].required = False
        self.fields['target_domain'].empty_label = "-- Optional Domain --"
        self.fields['feedback_notes'].required = False


class AdminEmailBroadcastForm(forms.Form):
    SEGMENT_CHOICES = (
        ('all_students', 'All Registered Students'),
        ('all_enrolled', 'All Active Enrolled Students'),
        ('basic_plan', 'Basic Plan Students'),
        ('internship_plan', 'Internship Plan Students'),
        ('premium_plan', 'Premium Career Plan Students'),
        ('domain', 'Students by Specific Domain'),
        ('unverified', 'Unverified Accounts'),
        ('individual', 'Individual Student (specify email)'),
    )

    TEMPLATE_CHOICES = (
        ('custom', 'Custom / Blank Email'),
        ('welcome', 'Welcome & Onboarding Guide'),
        ('payment_confirmation', 'Payment Confirmation & Course Unlocked'),
        ('certificate_issued', 'Certificate Issued Announcement'),
        ('live_class_reminder', 'Live Masterclass Reminder'),
        ('task_checkin', 'Weekly Internship Milestone Check-in'),
    )

    recipient_segment = forms.ChoiceField(
        choices=SEGMENT_CHOICES,
        initial='all_enrolled',
        widget=forms.Select(attrs={
            'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800'
        })
    )
    domain = forms.ModelChoiceField(
        queryset=Domain.objects.filter(is_active=True),
        required=False,
        empty_label="-- Select Domain (Required if filtering by Domain) --",
        widget=forms.Select(attrs={
            'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800'
        })
    )
    individual_email = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
            'placeholder': 'student@example.com (Required if segment is Individual)'
        })
    )
    email_template = forms.ChoiceField(
        choices=TEMPLATE_CHOICES,
        initial='custom',
        widget=forms.Select(attrs={
            'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
            'id': 'template-selector'
        })
    )
    subject = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800',
            'placeholder': 'e.g. Important Update: Live Masterclass Schedule'
        })
    )
    body = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800 font-mono text-xs',
            'rows': 10,
            'placeholder': 'Write your email body here. Available variables: {name}, {email}, {domain}, {plan}, {website}'
        })
    )

    def clean(self):
        cleaned_data = super().clean()
        segment = cleaned_data.get('recipient_segment')
        if segment == 'individual':
            email = cleaned_data.get('individual_email', '').strip()
            if not email:
                self.add_error('individual_email', "Please enter a valid student email address for individual delivery.")
        elif segment == 'domain':
            domain = cleaned_data.get('domain')
            if not domain:
                self.add_error('domain', "Please select a target domain for domain-specific delivery.")
        return cleaned_data

