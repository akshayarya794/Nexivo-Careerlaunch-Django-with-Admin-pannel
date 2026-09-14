from django import forms
from internships.models import InternshipProgram, Task, ProjectSubmission
from domains.models import Domain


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
