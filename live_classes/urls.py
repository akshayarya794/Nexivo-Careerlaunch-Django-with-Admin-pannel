from django.urls import path
from . import views

app_name = 'live_classes'

urlpatterns = [
    path('live-classes/', views.live_class_list_view, name='live_class_list'),
]
