import datetime
import uuid
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.conf import settings
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Plan, Order, Enrollment
from .razorpay_client import create_razorpay_order, verify_razorpay_signature
from domains.models import Domain


def plans_view(request):
    plans = Plan.objects.filter(is_active=True).order_by('price')
    return render(request, 'payments/plans.html', {
        'plans': plans,
    })


@login_required
def checkout_view(request, plan_id):
    plan = get_object_or_404(Plan, id=plan_id, is_active=True)
    domains = Domain.objects.filter(is_active=True).order_by('name')

    # Selected domain from query or default to first
    selected_domain_slug = request.GET.get('domain', '')
    selected_domain = None
    if selected_domain_slug:
        selected_domain = Domain.objects.filter(slug=selected_domain_slug).first()
    if not selected_domain and domains.exists():
        selected_domain = domains.first()

    # Generate receipt reference
    receipt_ref = f"rcpt_{request.user.id}_{int(timezone.now().timestamp())}"

    # Create Razorpay Order via API / simulator
    rzp_order, is_mock = create_razorpay_order(
        amount_inr=plan.price,
        receipt_id=receipt_ref,
        notes={
            'student_id': request.user.id,
            'student_email': request.user.email,
            'plan_name': plan.name,
        }
    )

    # Save initial pending Order record in database
    order = Order.objects.create(
        student=request.user,
        plan=plan,
        domain=selected_domain,
        razorpay_order_id=rzp_order['id'],
        amount=plan.price,
        status='created'
    )

    context = {
        'plan': plan,
        'order': order,
        'domains': domains,
        'selected_domain': selected_domain,
        'razorpay_order_id': rzp_order['id'],
        'razorpay_key_id': getattr(settings, 'RAZORPAY_KEY_ID', 'rzp_test_placeholder'),
        'amount_paise': rzp_order['amount'],
        'is_mock': is_mock,
        'user': request.user,
    }
    return render(request, 'payments/checkout.html', context)


@login_required
@require_POST
def payment_verify_view(request):
    razorpay_order_id = request.POST.get('razorpay_order_id', '').strip()
    razorpay_payment_id = request.POST.get('razorpay_payment_id', '').strip()
    razorpay_signature = request.POST.get('razorpay_signature', '').strip()
    domain_id = request.POST.get('domain_id', '').strip()

    order = get_object_or_404(
        Order.objects.select_related('plan'),
        razorpay_order_id=razorpay_order_id,
        student=request.user
    )

    # Server-side signature verification
    is_valid = verify_razorpay_signature(
        razorpay_order_id=razorpay_order_id,
        razorpay_payment_id=razorpay_payment_id,
        razorpay_signature=razorpay_signature
    )

    if not is_valid:
        order.status = 'failed'
        order.save()
        messages.error(
            request,
            "Payment verification failed! The cryptographic signature could not be verified."
        )
        return redirect('payments:payment_failed')

    # Success: update order status
    order.status = 'paid'
    order.razorpay_payment_id = razorpay_payment_id
    order.razorpay_signature = razorpay_signature

    if domain_id:
        domain_obj = Domain.objects.filter(id=domain_id).first()
        if domain_obj:
            order.domain = domain_obj
    order.save()

    # Create or update student Enrollment
    start_date = timezone.now()
    duration = order.plan.duration_days if order.plan else 180
    expiry_date = start_date + datetime.timedelta(days=duration)

    enrollment = Enrollment.objects.filter(student=request.user, plan=order.plan).first()
    if enrollment:
        # Extend expiry if already active, otherwise reset from now
        if enrollment.expiry_date > timezone.now():
            enrollment.expiry_date += datetime.timedelta(days=duration)
        else:
            enrollment.start_date = start_date
            enrollment.expiry_date = expiry_date
        enrollment.domain = order.domain or enrollment.domain
        enrollment.order = order
        enrollment.is_active = True
        enrollment.save()
    else:
        Enrollment.objects.create(
            student=request.user,
            plan=order.plan,
            domain=order.domain,
            order=order,
            start_date=start_date,
            expiry_date=expiry_date,
            is_active=True
        )

    messages.success(
        request,
        f"Payment successful! You are now enrolled in the {order.plan.name if order.plan else 'Program'}."
    )
    return redirect('payments:payment_history')


def payment_failed_view(request):
    return render(request, 'payments/payment_failed.html')


@login_required
def payment_history_view(request):
    orders = request.user.orders.select_related('plan', 'domain').order_by('-created_at')
    enrollments = request.user.enrollments.select_related('plan', 'domain').order_by('-start_date')

    return render(request, 'payments/payment_history.html', {
        'orders': orders,
        'enrollments': enrollments,
    })
