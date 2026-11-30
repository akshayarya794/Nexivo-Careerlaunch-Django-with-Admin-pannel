from django.urls import path
from . import views

app_name = 'materials'

urlpatterns = [
    path('materials/', views.material_list_view, name='material_list'),
    path('materials/<int:material_id>/download/', views.material_download_view, name='material_download'),
]
