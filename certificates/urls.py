from django.urls import path
from . import views

app_name = 'certificates'

urlpatterns = [
    path('certificates/', views.student_certificate_list, name='student_list'),
    path('certificates/<str:certificate_id>/download/', views.certificate_download, name='download'),
    path('verify/<str:certificate_id>/', views.public_verify_certificate, name='public_verify'),
    path('verify/', views.public_verify_certificate, name='public_verify_query'),
]
