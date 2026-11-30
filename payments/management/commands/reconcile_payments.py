import datetime
from django.core.management.base import BaseCommand
from django.utils import timezone
from payments.models import Order
from payments.razorpay_client import get_razorpay_client, is_placeholder_key
from payments.services import fulfill_order
from django.conf import settings


class Command(BaseCommand):
    help = 'Reconciles unfulfilled/pending Razorpay orders against gateway state.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--minutes',
            type=int,
            default=30,
            help='Look for pending orders older than N minutes (default: 30)'
        )
        parser.add_argument(
            '--limit',
            type=int,
            default=50,
            help='Maximum number of orders to inspect (default: 50)'
        )

    def handle(self, *args, **options):
        minutes = options['minutes']
        limit = options['limit']
        cutoff = timezone.now() - datetime.timedelta(minutes=minutes)

        pending_orders = Order.objects.filter(
            status='created',
            created_at__lte=cutoff
        ).order_by('created_at')[:limit]

        count = pending_orders.count()
        self.stdout.write(f"Found {count} pending order(s) older than {minutes} minutes.")

        if count == 0:
            return

        key_id = getattr(settings, 'RAZORPAY_KEY_ID', '')
        key_secret = getattr(settings, 'RAZORPAY_KEY_SECRET', '')

        if is_placeholder_key(key_id) or is_placeholder_key(key_secret):
            self.stdout.write(self.style.WARNING("Razorpay API credentials are not configured or placeholder. Skipping remote fetch."))
            return

        client = get_razorpay_client()
        reconciled = 0

        for order in pending_orders:
            try:
                rzp_order = client.order.fetch(order.razorpay_order_id)
                if rzp_order.get('status') == 'paid':
                    payments = client.order.payments(order.razorpay_order_id)
                    items = payments.get('items', [])
                    captured_payment = next((p for p in items if p.get('status') == 'captured'), None)
                    if captured_payment:
                        fulfill_order(
                            order_or_id=order,
                            razorpay_payment_id=captured_payment['id']
                        )
                        reconciled += 1
                        self.stdout.write(self.style.SUCCESS(f"Reconciled order #{order.razorpay_order_id} via payment {captured_payment['id']}"))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Error checking order #{order.razorpay_order_id}: {e}"))

        self.stdout.write(self.style.SUCCESS(f"Reconciliation complete. {reconciled} order(s) reconciled."))

