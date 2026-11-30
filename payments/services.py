import datetime
from django.db import transaction
from django.utils import timezone
from .models import Order, Enrollment, Refund


def fulfill_order(order_or_id, razorpay_payment_id, razorpay_signature=None, domain=None, actor=None):
    """
    Transaction-safe, idempotent order fulfillment service.
    Guarantees:
    - Atomicity with row locking (select_for_update).
    - Idempotency: If order.status == 'paid', exits immediately without re-extending duration.
    - Prevents duplicate active enrollments.
    - Preserves financial audit trail.

    Returns: (order, enrollment, is_new_fulfillment: bool)
    """
    with transaction.atomic():
        order_id = order_or_id.id if hasattr(order_or_id, 'id') else order_or_id
        order = Order.objects.select_for_update().select_related('plan', 'student', 'domain').get(id=order_id)

        # Idempotency Gate: Order already fulfilled
        if order.status == 'paid':
            enrollment = Enrollment.objects.filter(
                student=order.student,
                plan=order.plan
            ).first()
            return order, enrollment, False

        # First-time fulfillment transition
        order.status = 'paid'
        order.razorpay_payment_id = razorpay_payment_id
        if razorpay_signature:
            order.razorpay_signature = razorpay_signature
        if domain:
            order.domain = domain
        order.save()

        # Provision enrollment
        duration = order.plan.duration_days if order.plan else 180
        start_date = timezone.now()
        expiry_date = start_date + datetime.timedelta(days=duration)

        enrollment = Enrollment.objects.filter(
            student=order.student,
            plan=order.plan
        ).first()

        if enrollment:
            # Extend if currently active; reset window if expired
            if enrollment.expiry_date > timezone.now() and enrollment.is_active:
                enrollment.expiry_date += datetime.timedelta(days=duration)
            else:
                enrollment.start_date = start_date
                enrollment.expiry_date = expiry_date

            enrollment.domain = order.domain or enrollment.domain
            enrollment.order = order
            enrollment.is_active = True
            enrollment.save()
        else:
            enrollment = Enrollment.objects.create(
                student=order.student,
                plan=order.plan,
                domain=order.domain,
                order=order,
                start_date=start_date,
                expiry_date=expiry_date,
                is_active=True
            )

        return order, enrollment, True


def process_refund(order_or_id, amount=None, reason='', gateway_refund_id=None, processed_by=None):
    """
    Transaction-safe refund handling and enrollment revocation.
    - Records immutable Refund record.
    - Updates Order.status to 'refunded'.
    - Deactivates linked Enrollment access immediately.
    """
    with transaction.atomic():
        order_id = order_or_id.id if hasattr(order_or_id, 'id') else order_or_id
        order = Order.objects.select_for_update().get(id=order_id)

        refund_amount = amount if amount is not None else order.amount

        # Check if refund with this gateway id already exists
        if gateway_refund_id:
            existing_refund = Refund.objects.filter(gateway_refund_id=gateway_refund_id).first()
            if existing_refund:
                return existing_refund

        refund = Refund.objects.create(
            order=order,
            amount=refund_amount,
            currency=order.currency,
            reason=reason or 'Requested refund / gateway event',
            gateway_refund_id=gateway_refund_id,
            status='processed',
            processed_by=processed_by
        )

        order.status = 'refunded'
        order.save()

        # Revoke student enrollment access tied to this order
        Enrollment.objects.filter(order=order).update(is_active=False)

        return refund

