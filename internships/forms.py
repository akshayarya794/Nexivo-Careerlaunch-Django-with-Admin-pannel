from django import forms
from .models import ProjectSubmission


class ProjectSubmissionForm(forms.ModelForm):
    class Meta:
        model = ProjectSubmission
        fields = ('submission_type', 'link_url', 'file', 'submission_content')
        widgets = {
            'submission_type': forms.Select(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition-all font-medium text-slate-800'
            }),
            'link_url': forms.URLInput(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition-all text-slate-800',
                'placeholder': 'https://github.com/username/project-repo or https://drive.google.com/...'
            }),
            'file': forms.FileInput(attrs={
                'class': 'w-full text-xs text-slate-500 file:mr-4 file:py-2.5 file:px-4 file:rounded-xl file:border-0 file:text-xs file:font-bold file:bg-indigo-50 file:text-indigo-700 hover:file:bg-indigo-100 transition-all'
            }),
            'submission_content': forms.Textarea(attrs={
                'class': 'w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm bg-white focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition-all text-slate-800',
                'rows': 4,
                'placeholder': 'Provide a summary of your implementation, architecture highlights, instructions to run the project, or specific questions for your mentor.'
            }),
        }

    def clean(self):
        cleaned_data = super().clean()
        submission_type = cleaned_data.get('submission_type')
        link_url = cleaned_data.get('link_url')
        file_obj = cleaned_data.get('file')

        if submission_type == 'url' and not link_url:
            self.add_error('link_url', 'Please provide a valid project URL (GitHub, Google Drive, or Live Demo).')

        if submission_type == 'file' and not file_obj:
            self.add_error('file', 'Please upload your project file (ZIP, PDF, or documentation).')

        if submission_type == 'both':
            if not link_url and not file_obj:
                self.add_error('link_url', 'Please provide either a project URL, a file upload, or both.')

        return cleaned_data
