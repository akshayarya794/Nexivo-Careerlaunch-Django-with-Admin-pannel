from django.urls import path
from . import views

app_name = 'career_services'

urlpatterns = [
    path('career-services/', views.career_services_hub, name='hub'),
    path('career-services/resume/upload/', views.resume_upload_view, name='resume_upload'),
    path('career-services/resumes/<int:review_id>/download/', views.resume_download_view, name='resume_download'),
    path('career-services/mock-interview/request/', views.mock_interview_request_view, name='mock_interview_request'),
]
