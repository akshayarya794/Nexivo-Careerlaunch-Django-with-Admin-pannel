from django.urls import path
from . import views

app_name = 'payments'

urlpatterns = [
    path('plans/', views.plans_view, name='plans'),
    path('checkout/<int:plan_id>/', views.checkout_view, name='checkout'),
    path('payments/verify/', views.payment_verify_view, name='payment_verify'),
    path('payments/webhook/', views.razorpay_webhook_view, name='razorpay_webhook'),
    path('webhook/', views.razorpay_webhook_view, name='webhook'),
    path('payments/failed/', views.payment_failed_view, name='payment_failed'),
    path('payments/history/', views.payment_history_view, name='payment_history'),
]
