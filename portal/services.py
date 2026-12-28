"""
Course Enrollment & Razorpay Order/Signature Services for BLUE ORIGIN PRIVATE LIMITED.
Never stores card data; signature and payment verification stay strictly on the server.
"""

import hashlib
import hmac
import os
from decimal import Decimal

import requests
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.html import strip_tags

from core.models import SystemSetting
from email_service.mailer import dispatch_email_message
from email_service.models import EmailDeliveryLog


def get_razorpay_credentials():
    """Return server-only (key_id, key_secret) from environment or SystemSetting."""
    key_id = (os.environ.get('RAZORPAY_KEY_ID', '').strip() or SystemSetting.get_value('RAZORPAY_KEY_ID', '').strip())
    key_secret = (os.environ.get('RAZORPAY_KEY_SECRET', '').strip() or SystemSetting.get_value('RAZORPAY_KEY_SECRET', '').strip())
    return key_id, key_secret


def create_razorpay_order_for_enrollment(enrollment):
    """
    Create a Razorpay order via server-side API (supporting UPI, Cards, Netbanking).
    Returns (ok: bool, order_id_or_error: str, payload: dict).
    """
    key_id, key_secret = get_razorpay_credentials()
    if not key_id or not key_secret:
        return False, "Razorpay server API credentials (RAZORPAY_KEY_ID / RAZORPAY_KEY_SECRET) are not configured.", {}

    amount_paise = int((Decimal(enrollment.amount) * Decimal('100')).quantize(Decimal('1')))
    body = {
        'amount': amount_paise,
        'currency': enrollment.currency or 'INR',
        'receipt': f"blueorigin_enr_{enrollment.id}",
        'notes': {
            'enrollment_token': enrollment.enrollment_token,
            'course_slug': enrollment.course.slug,
            'email': enrollment.email,
        },
    }
    try:
        resp = requests.post(
            'https://api.razorpay.com/v1/orders',
            auth=(key_id, key_secret),
            json=body,
            timeout=10,
        )
        try:
            data = resp.json()
        except Exception:
            data = {}
        if resp.status_code in (200, 201) and isinstance(data, dict) and data.get('id'):
            return True, data['id'], data
        err_desc = ((data.get('error') or {}).get('description')) or f"HTTP {resp.status_code}"
        return False, f"Razorpay order creation failed: {err_desc}", data
    except Exception as exc:
        return False, f"Unable to connect to Razorpay Orders API: {exc}", {}


def verify_razorpay_payment_signature(order_id, payment_id, signature):
    """Verify Razorpay Checkout callback `HMAC_SHA256(order_id|payment_id, key_secret)` cleanly."""
    _, key_secret = get_razorpay_credentials()
    if not key_secret or not order_id or not payment_id or not signature:
        return False
    msg = f"{order_id}|{payment_id}".encode('utf-8')
    expected = hmac.new(key_secret.encode('utf-8'), msg, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature.strip())


def send_enrollment_confirmation_email(enrollment, base_url=''):
    """Send branded course enrollment confirmation email via Resend / Brevo / SMTP."""
    subject = f"Enrollment Confirmed: {enrollment.course.title} | BLUE ORIGIN PRIVATE LIMITED"
    context = {
        'enrollment': enrollment,
        'course': enrollment.course,
        'year': timezone.now().year,
        'COMPANY_NAME': 'BLUE ORIGIN PRIVATE LIMITED',
        'COMPANY_TAGLINE': 'BUILD TODAY, LEAD TOMORROW.',
        'support_email': SystemSetting.get_value(
            'PAYMENT_SUPPORT_EMAIL',
            os.environ.get('ADMIN_DEFAULT_EMAIL', 'blueoriginhr@gmail.com'),
        ),
        'base_url': base_url,
    }
    html_content = render_to_string('emails/course_enrollment_email.html', context)
    text_content = strip_tags(html_content)
    default_from = os.environ.get('DEFAULT_FROM_EMAIL', 'BLUE ORIGIN Recruitment <blueoriginhr@gmail.com>')
    from_email = SystemSetting.get_value('DEFAULT_FROM_EMAIL', default_from)

    log = EmailDeliveryLog.objects.create(
        recipient_email=enrollment.email,
        recipient_name=enrollment.name,
        email_type='course_enrollment',
        subject=subject,
        status='pending',
    )
    ok, msg = dispatch_email_message(
        subject=subject,
        html_content=html_content,
        text_content=text_content,
        recipient_email=enrollment.email,
        recipient_name=enrollment.name,
        from_email=from_email,
        inline_logo=False,
    )
    log.status = 'sent' if ok else 'failed'
    if not ok:
        log.error_message = str(msg)[:500]
    log.save()
    if ok:
        enrollment.confirmation_sent = True
        enrollment.save(update_fields=['confirmation_sent', 'updated_at'])
    return ok, msg
