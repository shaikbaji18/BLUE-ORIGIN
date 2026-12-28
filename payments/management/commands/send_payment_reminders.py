from django.core.management.base import BaseCommand
from django.utils import timezone
from django.utils.html import strip_tags

from email_service.mailer import dispatch_email_message
from payments.models import PaymentOffer
from payments.upi_service import get_reminder_gmail


class Command(BaseCommand):
    help = "Send a summary reminder of pending/unpaid PaymentOffers to the admin personal Gmail."

    def handle(self, *args, **options):
        recipient = get_reminder_gmail()
        pending = list(
            PaymentOffer.objects.select_related('student', 'student__domain')
            .filter(status__in=('sent', 'opened', 'failed'))
            .order_by('-updated_at')[:30]
        )
        if not pending:
            self.stdout.write(self.style.SUCCESS("No pending sent/opened offers right now."))
            return

        rows_html = "".join(
            f"<tr>"
            f"<td style='padding:6px;border-bottom:1px solid #e2e8f0;'>{o.student.full_name}</td>"
            f"<td style='padding:6px;border-bottom:1px solid #e2e8f0;'>{o.student.email}</td>"
            f"<td style='padding:6px;border-bottom:1px solid #e2e8f0;'>₹{o.upi_amount or o.discounted_price}</td>"
            f"<td style='padding:6px;border-bottom:1px solid #e2e8f0;'>{o.get_payment_method_display()}</td>"
            f"<td style='padding:6px;border-bottom:1px solid #e2e8f0;'>{o.get_status_display()}</td>"
            f"</tr>"
            for o in pending
        )
        subject = f"[KORLANCE] Pending Payment Reminder ({len(pending)} candidate(s))"
        html = f"""
        <div style="font-family: Arial, sans-serif; max-width: 680px; margin: 0 auto; padding: 18px;">
          <h2 style="margin-top:0; color:#1e293b;">KORLANCE Pending Payment Reminders</h2>
          <p style="color:#475569;">As of {timezone.localtime().strftime('%d %b %Y, %I:%M %p IST')}, the following {len(pending)} offer(s) are awaiting payment:</p>
          <table style="width:100%; border-collapse:collapse; font-size:13px;">
            <thead>
              <tr style="background:#f8fafc; text-align:left;">
                <th style="padding:8px;">Candidate</th>
                <th style="padding:8px;">Email</th>
                <th style="padding:8px;">Amount</th>
                <th style="padding:8px;">Mode</th>
                <th style="padding:8px;">Status</th>
              </tr>
            </thead>
            <tbody>{rows_html}</tbody>
          </table>
        </div>
        """
        ok, msg = dispatch_email_message(
            subject=subject,
            html_content=html,
            text_content=strip_tags(html),
            recipient_email=recipient,
            recipient_name='Korlance Admin',
            inline_logo=False,
        )
        if ok:
            self.stdout.write(self.style.SUCCESS(f"Reminder sent to {recipient} ({len(pending)} pending)."))
        else:
            self.stdout.write(self.style.ERROR(f"Failed to send reminder: {msg}"))
