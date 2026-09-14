from django.urls import path
from . import views

app_name = 'domains'

urlpatterns = [
    path('domains/', views.domain_list_view, name='domain_list'),
    path('domains/<slug:slug>/', views.domain_detail_view, name='domain_detail'),
    path('courses/<int:course_id>/', views.course_detail_view, name='course_detail'),
    path('lessons/<int:lesson_id>/', views.lesson_detail_view, name='lesson_detail'),
]
