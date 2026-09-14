from django import forms
from internships.models import InternshipProgram, Task, ProjectSubmission
from live_classes.models import LiveClass
from domains.models import Domain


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

