from django.urls import path
from . import views

app_name = 'materials'

urlpatterns = [
    path('materials/', views.material_list_view, name='material_list'),
]
