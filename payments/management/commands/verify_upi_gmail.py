from django.core.management.base import BaseCommand
from payments.upi_service import verify_upi_payments_via_gmail


class Command(BaseCommand):
    help = "Check Gmail IMAP for bank UPI credit alerts and mark matching Auto-UPI PaymentOffers as Paid."

    def add_arguments(self, parser):
        parser.add_argument('--days', type=int, default=2, help='Lookback window in days (default: 2).')

    def handle(self, *args, **options):
        days = max(1, int(options.get('days') or 2))
        checked, matched, msg = verify_upi_payments_via_gmail(throttle_seconds=0, lookback_days=days)
        if checked:
            self.stdout.write(self.style.SUCCESS(msg))
        else:
            self.stdout.write(self.style.WARNING(msg))
