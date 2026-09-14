from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from .models import Profile


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    verbose_name_plural = 'Profile'
    fk_name = 'user'


class CustomUserAdmin(BaseUserAdmin):
    inlines = (ProfileInline,)
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff', 'get_phone', 'is_email_verified')

    def get_phone(self, instance):
        return instance.profile.phone_number if hasattr(instance, 'profile') else '-'
    get_phone.short_description = 'Phone'

    def is_email_verified(self, instance):
        return instance.profile.email_verified if hasattr(instance, 'profile') else False
    is_email_verified.boolean = True
    is_email_verified.short_description = 'Verified'


admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone_number', 'email_verified', 'college_name', 'graduation_year', 'city', 'created_at')
    list_filter = ('email_verified', 'graduation_year', 'city', 'created_at')
    search_fields = ('user__username', 'user__email', 'user__first_name', 'user__last_name', 'phone_number', 'college_name', 'city')
    date_hierarchy = 'created_at'


from .models import EmailOTP

@admin.register(EmailOTP)
class EmailOTPAdmin(admin.ModelAdmin):
    list_display = ('user', 'otp_code', 'created_at', 'expires_at', 'attempts', 'is_used')
    list_filter = ('is_used', 'created_at')
    search_fields = ('user__username', 'user__email', 'otp_code')
    readonly_fields = ('created_at',)
