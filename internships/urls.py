from django.urls import path
from . import views

app_name = 'internships'

urlpatterns = [
    path('internship/', views.internship_home_view, name='internship_home'),
    path('internship/tasks/<int:task_id>/', views.task_detail_view, name='task_detail'),
    path('internship/tasks/<int:task_id>/submit/', views.task_submit_view, name='task_submit'),
    path('internship/submissions/<int:submission_id>/download/', views.submission_download_view, name='submission_download'),
]
