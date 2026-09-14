import os
from django import forms
from django.utils import timezone
from .models import ResumeReview, MockInterviewSlot
from domains.models import Domain


class StudentResumeUploadForm(forms.ModelForm):
    class Meta:
        model = ResumeReview
        fields = ['resume_file', 'target_role', 'notes']
        widgets = {
            'resume_file': forms.FileInput(attrs={
                'class': 'block w-full text-sm text-slate-500 dark:text-slate-400 file:mr-4 file:py-2.5 file:px-4 file:rounded-xl file:border-0 file:text-sm file:font-semibold file:bg-emerald-50 file:text-emerald-700 hover:file:bg-emerald-100 dark:file:bg-emerald-950/50 dark:file:text-emerald-400 border border-slate-200 dark:border-slate-700 rounded-xl cursor-pointer bg-slate-50 dark:bg-slate-900 focus:outline-none',
                'accept': '.pdf,.docx,.doc'
            }),
            'target_role': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-800 dark:text-slate-100 focus:ring-2 focus:ring-emerald-500 focus:outline-none transition-all',
                'placeholder': 'e.g., Full Stack Python Developer, Data Scientist, Cloud Architect'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-800 dark:text-slate-100 focus:ring-2 focus:ring-emerald-500 focus:outline-none transition-all',
                'rows': 4,
                'placeholder': 'Mention specific questions, areas you want feedback on, or target dream companies...'
            }),
        }

    def clean_resume_file(self):
        file = self.cleaned_data.get('resume_file')
        if file:
            # Check extension
            ext = os.path.splitext(file.name)[1].lower()
            valid_extensions = ['.pdf', '.docx', '.doc']
            if ext not in valid_extensions:
                raise forms.ValidationError("Unsupported file format. Please upload a PDF or Word document (.pdf, .docx, .doc).")
            # Check size: 10MB limit
            if file.size > 10 * 1024 * 1024:
                raise forms.ValidationError("File size exceeds the 10MB limit. Please upload a smaller file.")
        return file


class StudentMockInterviewRequestForm(forms.ModelForm):
    topics_or_focus = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-800 dark:text-slate-100 focus:ring-2 focus:ring-emerald-500 focus:outline-none transition-all',
            'rows': 3,
            'placeholder': 'Specify topics to test (e.g. System Design, DSA, React hooks, Behavioral HR round)...'
        }),
        help_text="Provide notes on what topics or interview round you would like to simulate."
    )

    class Meta:
        model = MockInterviewSlot
        fields = ['target_domain', 'scheduled_datetime']
        widgets = {
            'target_domain': forms.Select(attrs={
                'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-800 dark:text-slate-100 focus:ring-2 focus:ring-emerald-500 focus:outline-none transition-all'
            }),
            'scheduled_datetime': forms.DateTimeInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-800 dark:text-slate-100 focus:ring-2 focus:ring-emerald-500 focus:outline-none transition-all',
                'type': 'datetime-local'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['target_domain'].queryset = Domain.objects.filter(is_active=True)
        self.fields['target_domain'].empty_label = "-- Select Domain --"

    def clean_scheduled_datetime(self):
        dt = self.cleaned_data.get('scheduled_datetime')
        if dt and dt < timezone.now():
            raise forms.ValidationError("Please select a future date and time for your mock interview.")
        return dt
