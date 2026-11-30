from django.contrib import admin
from .models import Plan, Order, Enrollment, WebhookEvent, Refund


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'original_price', 'duration_days', 'is_popular', 'is_active', 'created_at')
    list_filter = ('is_popular', 'is_active', 'duration_days')
    search_fields = ('name', 'tagline')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('razorpay_order_id', 'student', 'plan', 'domain', 'amount', 'currency', 'status', 'created_at')
    list_filter = ('status', 'currency', 'plan', 'created_at')
    search_fields = ('razorpay_order_id', 'razorpay_payment_id', 'student__username', 'student__email')
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'created_at'


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ('student', 'plan', 'domain', 'start_date', 'expiry_date', 'is_active', 'get_days_left')
    list_filter = ('is_active', 'plan', 'domain', 'start_date')
    search_fields = ('student__username', 'student__email', 'plan__name', 'domain__name')
    date_hierarchy = 'start_date'

    def get_days_left(self, obj):
        return f"{obj.days_left()} days"
    get_days_left.short_description = 'Days Left'


@admin.register(WebhookEvent)
class WebhookEventAdmin(admin.ModelAdmin):
    list_display = ('event_id', 'event_type', 'status', 'received_at', 'processed_at')
    list_filter = ('status', 'event_type', 'received_at')
    search_fields = ('event_id', 'event_type', 'error_message')
    readonly_fields = ('received_at', 'processed_at', 'payload')
    date_hierarchy = 'received_at'


@admin.register(Refund)
class RefundAdmin(admin.ModelAdmin):
    list_display = ('order', 'amount', 'currency', 'status', 'gateway_refund_id', 'processed_by', 'created_at')
    list_filter = ('status', 'currency', 'created_at')
    search_fields = ('order__razorpay_order_id', 'gateway_refund_id', 'reason')
    readonly_fields = ('created_at',)
    date_hierarchy = 'created_at'
