from django.urls import path
from . import views

app_name = 'dashboard_admin'

urlpatterns = [
    path('', views.admin_dashboard_home, name='admin_dashboard'),
    path('internships/', views.internship_list, name='internship_list'),
    path('internships/create/', views.internship_create, name='internship_create'),
    path('internships/<int:program_id>/edit/', views.internship_edit, name='internship_edit'),
    path('internships/<int:program_id>/delete/', views.internship_delete, name='internship_delete'),
    path('internships/<int:program_id>/archive/', views.internship_archive_toggle, name='internship_archive_toggle'),
    path('internships/<int:program_id>/tasks/', views.task_list, name='task_list'),
    path('internships/<int:program_id>/tasks/create/', views.task_create, name='task_create'),
    path('tasks/<int:task_id>/edit/', views.task_edit, name='task_edit'),
    path('tasks/<int:task_id>/delete/', views.task_delete, name='task_delete'),
    path('submissions/', views.submission_queue, name='submission_queue'),
    path('submissions/<int:submission_id>/review/', views.submission_review, name='submission_review'),
    path('live-classes/', views.live_class_list, name='live_class_list'),
    path('live-classes/create/', views.live_class_create, name='live_class_create'),
    path('live-classes/<int:class_id>/edit/', views.live_class_edit, name='live_class_edit'),
    path('live-classes/<int:class_id>/delete/', views.live_class_delete, name='live_class_delete'),
    path('live-classes/<int:class_id>/toggle-complete/', views.live_class_toggle_complete, name='live_class_toggle_complete'),
    path('certificates/', views.certificate_list, name='certificate_list'),
    path('certificates/issue/', views.certificate_issue, name='certificate_issue'),
    path('certificates/<int:cert_id>/toggle-verify/', views.certificate_toggle_verify, name='certificate_toggle_verify'),
    path('certificates/<int:cert_id>/regenerate/', views.certificate_regenerate, name='certificate_regenerate'),
    path('career-services/', views.career_services_dashboard, name='career_services_dashboard'),
    path('career-services/resumes/<int:review_id>/review/', views.admin_resume_review, name='admin_resume_review'),
    path('career-services/mock-interviews/create/', views.admin_mock_interview_create, name='admin_mock_interview_create'),
    path('career-services/mock-interviews/<int:interview_id>/edit/', views.admin_mock_interview_edit, name='admin_mock_interview_edit'),
    path('career-services/mock-interviews/<int:interview_id>/delete/', views.admin_mock_interview_delete, name='admin_mock_interview_delete'),
    path('revenue/', views.revenue_analytics_dashboard, name='revenue_dashboard'),
    path('students/', views.student_list_view, name='student_list'),
    path('students/<int:student_id>/', views.student_detail_view, name='student_detail'),
    path('students/<int:student_id>/toggle-status/', views.student_toggle_status, name='student_toggle_status'),
    path('emails/', views.admin_email_broadcast, name='email_broadcast'),
]

