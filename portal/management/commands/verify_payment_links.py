from django.core.management.base import BaseCommand
from portal.link_monitor import verify_all_payment_links_and_notify


class Command(BaseCommand):
    help = 'Verify all active Razorpay payment links daily and alert all admin emails including shaikbaji1434@gmail.com if issues occur.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--always-notify',
            action='store_true',
            help='Send summary report email even when all links are healthy.',
        )

    def handle(self, *args, **options):
        summary = verify_all_payment_links_and_notify(
            triggered_by='daily_cron',
            always_send_summary=bool(options.get('always_notify')),
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Checked {summary['total_checked']} link(s): "
                f"{summary['healthy_count']} healthy, {summary['broken_count']} broken. "
                f"Alerts dispatched to {summary['emailed_count']} recipient(s): {', '.join(summary['recipients'])}"
            )
        )
