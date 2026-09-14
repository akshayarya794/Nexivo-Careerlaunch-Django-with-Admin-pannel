from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.utils.text import slugify


class Plan(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=100, unique=True, blank=True)
    tagline = models.CharField(max_length=255, blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2, help_text="Price in INR")
    original_price = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    duration_days = models.PositiveIntegerField(default=180, help_text="Validity in days (e.g., 90, 180, 365)")
    features = models.JSONField(default=list, help_text="List of feature bullet strings")
    is_popular = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['price']
        verbose_name = 'Pricing Plan'
        verbose_name_plural = 'Pricing Plans'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} (₹{self.price:,.0f})"


class Order(models.Model):
    STATUS_CHOICES = (
        ('created', 'Created'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    )

    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    plan = models.ForeignKey(Plan, on_delete=models.SET_NULL, null=True, related_name='orders')
    domain = models.ForeignKey('domains.Domain', on_delete=models.SET_NULL, null=True, blank=True, related_name='orders')
    razorpay_order_id = models.CharField(max_length=100, unique=True)
    razorpay_payment_id = models.CharField(max_length=100, blank=True, null=True)
    razorpay_signature = models.CharField(max_length=255, blank=True, null=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2, help_text="Amount in INR")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='created')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Order / Payment'
        verbose_name_plural = 'Orders & Payments'

    def __str__(self):
        return f"Order #{self.razorpay_order_id} - {self.student.username} (₹{self.amount} - {self.get_status_display()})"


class Enrollment(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='enrollments')
    plan = models.ForeignKey(Plan, on_delete=models.SET_NULL, null=True, related_name='enrollments')
    domain = models.ForeignKey('domains.Domain', on_delete=models.SET_NULL, null=True, blank=True, related_name='enrollments')
    order = models.ForeignKey(Order, on_delete=models.SET_NULL, null=True, blank=True, related_name='enrollment')
    start_date = models.DateTimeField(default=timezone.now)
    expiry_date = models.DateTimeField()
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-start_date']
        verbose_name = 'Student Enrollment'
        verbose_name_plural = 'Student Enrollments'

    def is_expired(self):
        return timezone.now() > self.expiry_date

    def days_left(self):
        delta = self.expiry_date - timezone.now()
        return max(0, delta.days)

    def __str__(self):
        domain_name = self.domain.name if self.domain else "All Domains"
        return f"{self.student.username} - {self.plan.name if self.plan else 'Active Plan'} ({domain_name})"
