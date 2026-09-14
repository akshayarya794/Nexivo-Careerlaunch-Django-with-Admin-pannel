from django.contrib import admin
from .models import Plan, Order, Enrollment


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'original_price', 'duration_days', 'is_popular', 'is_active', 'created_at')
    list_filter = ('is_popular', 'is_active', 'duration_days')
    search_fields = ('name', 'tagline')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('razorpay_order_id', 'student', 'plan', 'domain', 'amount', 'status', 'created_at')
    list_filter = ('status', 'plan', 'created_at')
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
