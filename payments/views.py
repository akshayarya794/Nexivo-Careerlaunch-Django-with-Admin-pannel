import json
import logging
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.conf import settings
from django.http import HttpResponse, HttpResponseBadRequest
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .models import Plan, Order, Enrollment, WebhookEvent, Refund
from .razorpay_client import (
    create_razorpay_order,
    verify_razorpay_signature,
    verify_razorpay_webhook_signature,
    fetch_razorpay_payment,
)
from .services import fulfill_order, process_refund
from domains.models import Domain

logger = logging.getLogger(__name__)


def plans_view(request):
    plans = Plan.objects.filter(is_active=True).order_by('price')
    return render(request, 'payments/plans.html', {
        'plans': plans,
    })


@login_required
def checkout_view(request, plan_id):
    """
    Initiates payment checkout:
    - Calculates price strictly on the server from the Plan database record.
    - Persists internal Order record before returning gateway checkout data.
    """
    plan = get_object_or_404(Plan, id=plan_id, is_active=True)
    domains = Domain.objects.filter(is_active=True).order_by('name')

    selected_domain_slug = request.GET.get('domain', '')
    selected_domain = None
    if selected_domain_slug:
        selected_domain = Domain.objects.filter(slug=selected_domain_slug).first()
    if not selected_domain and domains.exists():
        selected_domain = domains.first()

    receipt_ref = f"rcpt_{request.user.id}_{int(timezone.now().timestamp())}"

    rzp_order, is_mock = create_razorpay_order(
        amount_inr=plan.price,
        receipt_id=receipt_ref,
        notes={
            'student_id': request.user.id,
            'student_email': request.user.email,
            'plan_name': plan.name,
            'domain_id': selected_domain.id if selected_domain else None,
        }
    )

    # Persist pending internal Order record before checkout opens
    order = Order.objects.create(
        student=request.user,
        plan=plan,
        domain=selected_domain,
        razorpay_order_id=rzp_order['id'],
        amount=plan.price,
        currency='INR',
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
    """
    Browser return callback:
    - Cryptographically validates the client-submitted signature.
    - Verifies order ownership and association.
    - For live deployments, verifies payment status server-to-server with Razorpay API.
    - Idempotently delegates to fulfill_order without double-extending duration.
    """
    razorpay_order_id = request.POST.get('razorpay_order_id', '').strip()
    razorpay_payment_id = request.POST.get('razorpay_payment_id', '').strip()
    razorpay_signature = request.POST.get('razorpay_signature', '').strip()
    domain_id = request.POST.get('domain_id', '').strip()

    order = get_object_or_404(
        Order.objects.select_related('plan'),
        razorpay_order_id=razorpay_order_id,
        student=request.user
    )

    # Cryptographic signature verification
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

    # Release gate: in live mode, verify payment entity server-to-server
    live_mode = getattr(settings, 'RAZORPAY_LIVE_MODE', False)
    if live_mode:
        payment_entity = fetch_razorpay_payment(razorpay_payment_id)
        if not payment_entity:
            # Payment unverified via direct API call; do not grant immediate access
            messages.warning(
                request,
                "Your payment was received but is awaiting automated gateway confirmation. "
                "Your enrollment will activate shortly via webhook."
            )
            return redirect('payments:payment_history')

        # Validate order association, amount, and currency against gateway entity
        expected_amount_paise = int(order.amount * 100)
        actual_amount = payment_entity.get('amount')
        actual_currency = payment_entity.get('currency', 'INR')
        actual_order_id = payment_entity.get('order_id')
        status = payment_entity.get('status')

        if (
            status not in ['captured', 'authorized']
            or actual_amount != expected_amount_paise
            or actual_currency != order.currency
            or (actual_order_id and actual_order_id != order.razorpay_order_id)
        ):
            order.status = 'failed'
            order.save()
            messages.error(request, "Payment verification mismatch detected with gateway records.")
            return redirect('payments:payment_failed')

    selected_domain = None
    if domain_id:
        selected_domain = Domain.objects.filter(id=domain_id).first()

    # Idempotent order fulfillment
    order, enrollment, is_new = fulfill_order(
        order_or_id=order,
        razorpay_payment_id=razorpay_payment_id,
        razorpay_signature=razorpay_signature,
        domain=selected_domain or order.domain
    )

    if is_new:
        messages.success(
            request,
            f"Payment successful! You are now enrolled in the {order.plan.name if order.plan else 'Program'}."
        )
    else:
        messages.info(
            request,
            f"Your order #{order.razorpay_order_id} has already been verified and is active."
        )

    return redirect('payments:payment_history')


@csrf_exempt
@require_POST
def razorpay_webhook_view(request):
    """
    Authoritative Razorpay Webhook Endpoint:
    - Verifies HMAC SHA-256 webhook signature with RAZORPAY_WEBHOOK_SECRET.
    - Records raw webhook payload in WebhookEvent table.
    - Idempotently processes events (order.paid, payment.captured, payment.failed, refund.created).
    - Prevents duplicate enrollments or double duration extensions.
    - Returns HTTP 200 to acknowledge delivery.
    """
    signature = request.headers.get('X-Razorpay-Signature') or request.META.get('HTTP_X_RAZORPAY_SIGNATURE', '')
    raw_body = request.body

    if not signature:
        logger.warning("Razorpay webhook rejected: Missing X-Razorpay-Signature header")
        return HttpResponseBadRequest("Missing webhook signature header")

    # Cryptographic signature verification
    if not verify_razorpay_webhook_signature(raw_body, signature):
        logger.warning("Razorpay webhook rejected: Invalid signature")
        return HttpResponseBadRequest("Invalid webhook signature")

    try:
        data = json.loads(raw_body.decode('utf-8'))
    except Exception as e:
        logger.error(f"Failed to parse webhook JSON payload: {e}")
        return HttpResponseBadRequest("Malformed JSON payload")

    event_type = data.get('event', '')
    payload_content = data.get('payload', {})
    event_id = data.get('event_id') or f"evt_{hash(raw_body)}"

    # Webhook Event Deduplication / Idempotency check
    webhook_event, created = WebhookEvent.objects.get_or_create(
        event_id=event_id,
        defaults={
            'event_type': event_type,
            'payload': data,
            'status': 'received',
        }
    )

    if not created and webhook_event.status == 'processed':
        # Duplicate delivery already completed
        return HttpResponse("Event already processed", status=200)

    try:
        if event_type in ['order.paid', 'payment.captured']:
            payment_entity = payload_content.get('payment', {}).get('entity', {})
            order_entity = payload_content.get('order', {}).get('entity', {})

            rzp_order_id = payment_entity.get('order_id') or order_entity.get('id')
            rzp_payment_id = payment_entity.get('id')
            amount_paise = payment_entity.get('amount') or order_entity.get('amount')
            currency = payment_entity.get('currency', 'INR')

            if rzp_order_id:
                order = Order.objects.filter(razorpay_order_id=rzp_order_id).select_related('plan').first()
                if order:
                    # Validate currency and amount
                    expected_paise = int(order.amount * 100)
                    if amount_paise and int(amount_paise) != expected_paise:
                        logger.error(f"Webhook amount mismatch for order {order.id}: expected {expected_paise}, got {amount_paise}")
                        webhook_event.status = 'failed'
                        webhook_event.error_message = f"Amount mismatch: {amount_paise} != {expected_paise}"
                        webhook_event.save()
                        return HttpResponse("Amount mismatch", status=200)

                    fulfill_order(
                        order_or_id=order,
                        razorpay_payment_id=rzp_payment_id or order.razorpay_payment_id or 'webhook_verified',
                        razorpay_signature=signature
                    )

            webhook_event.status = 'processed'
            webhook_event.processed_at = timezone.now()
            webhook_event.save()

        elif event_type == 'payment.failed':
            payment_entity = payload_content.get('payment', {}).get('entity', {})
            rzp_order_id = payment_entity.get('order_id')
            if rzp_order_id:
                order = Order.objects.filter(razorpay_order_id=rzp_order_id).first()
                if order and order.status == 'created':
                    order.status = 'failed'
                    order.save()

            webhook_event.status = 'processed'
            webhook_event.processed_at = timezone.now()
            webhook_event.save()

        elif event_type in ['refund.created', 'refund.processed']:
            refund_entity = payload_content.get('refund', {}).get('entity', {})
            payment_entity = payload_content.get('payment', {}).get('entity', {})

            rzp_payment_id = refund_entity.get('payment_id') or payment_entity.get('id')
            gateway_refund_id = refund_entity.get('id')
            refund_amount_paise = refund_entity.get('amount', 0)

            if rzp_payment_id:
                order = Order.objects.filter(razorpay_payment_id=rzp_payment_id).first()
                if order:
                    process_refund(
                        order_or_id=order,
                        amount=refund_amount_paise / 100 if refund_amount_paise else order.amount,
                        reason=refund_entity.get('notes', {}).get('reason', 'Webhook refund'),
                        gateway_refund_id=gateway_refund_id
                    )

            webhook_event.status = 'processed'
            webhook_event.processed_at = timezone.now()
            webhook_event.save()

        else:
            # Unhandled or informational event
            webhook_event.status = 'ignored'
            webhook_event.save()

    except Exception as ex:
        logger.exception(f"Error processing webhook event {event_id}: {ex}")
        webhook_event.status = 'failed'
        webhook_event.error_message = str(ex)
        webhook_event.save()

    return HttpResponse("Webhook processed successfully", status=200)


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
