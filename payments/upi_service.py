"""
Native Auto-UPI QR Generation, Gmail IMAP Credit-Alert Verification,
YouPI-PG Webhook Verification, and Personal Gmail Reminder Services.
"""

import base64
import email
import hashlib
import hmac
import imaplib
import io
import json
import logging
import os
import re
import secrets
import time
from datetime import datetime, timedelta, timezone as dt_timezone
from decimal import Decimal, InvalidOperation
from email.header import decode_header
from email.utils import parsedate_to_datetime
from urllib.parse import quote, urlencode

import qrcode
from django.core.cache import cache
from django.core.signing import BadSignature, SignatureExpired, dumps as signing_dumps, loads as signing_loads
from django.utils import timezone
from django.utils.html import strip_tags

from core.models import SystemSetting
from email_service.mailer import dispatch_email_message

logger = logging.getLogger(__name__)

DEFAULT_MERCHANT_UPI_ID = 'heisenberg00@pytes'
DEFAULT_MERCHANT_UPI_NAME = 'BLUE ORIGIN PVT LTD'
DEFAULT_REMINDER_GMAIL = 'blueoriginhr@gmail.com'

STRICT_CREDIT_PHRASES = (
    'credited to',
    'credited with',
    'has been credited',
    'is credited',
    'amount credited',
    'credited by',
    'you have received',
    'received rs',
    'received inr',
    'received ₹',
    'payment received',
    'deposited in',
    'deposited to',
    'cr to a/c',
)
NON_CREDIT_EXCLUSIONS = (
    'debited',
    'withdrawn',
    'spent',
    'otp',
    'failed',
    'declined',
    'reversed',
    'refund',
    'request from',
    'collect request',
    'action needed',
    'did you receive',
    'submitted utr',
    'korlance',
    'reminder',
    'cashback',
    'win up to',
    'verify ₹',
    'auto-upi payment verified',
    'partial payment request',
)

# Prefer amounts directly tied to a credit/received verb before general currency mentions
CONTEXT_AMOUNT_PATTERNS = (
    re.compile(
        r'(?:credited(?:\s+with|\s+by|\s+for)?|received|deposited)\s*(?:rs\.?|inr|₹)\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)',
        re.IGNORECASE,
    ),
    re.compile(
        r'(?:rs\.?|inr|₹)\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)\s*(?:has\s+been\s+|is\s+)?(?:credited|received|deposited)',
        re.IGNORECASE,
    ),
)
AMOUNT_PATTERNS = (
    re.compile(r'(?:rs\.?|inr|₹)\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)', re.IGNORECASE),
    re.compile(r'([0-9][0-9,]*(?:\.[0-9]{1,2})?)\s*(?:rs\.?|inr|₹)', re.IGNORECASE),
)
UTR_PATTERN = re.compile(r'(?:utr|ref(?:erence)?(?:\s*no\.?)?|rrn|upi\s*ref|txn(?:\s*id)?)[:\s#-]*([0-9]{12})\b', re.IGNORECASE)


def get_merchant_upi_id():
    return (
        SystemSetting.get_value('UPI_MERCHANT_ID', '').strip()
        or os.environ.get('UPI_MERCHANT_ID', '').strip()
        or DEFAULT_MERCHANT_UPI_ID
    )


def get_merchant_upi_name():
    return (
        SystemSetting.get_value('UPI_MERCHANT_NAME', '').strip()
        or os.environ.get('UPI_MERCHANT_NAME', '').strip()
        or DEFAULT_MERCHANT_UPI_NAME
    )


def is_merchant_upi_enabled():
    """Return True only when Merchant/Business UPI ID is configured to allow mobile intent redirects."""
    raw = (
        SystemSetting.get_value('UPI_IS_MERCHANT', '').strip()
        or os.environ.get('UPI_IS_MERCHANT', '').strip()
        or 'False'
    )
    return raw.lower() in ('true', '1', 'yes', 'on')


def get_reminder_gmail():
    return (
        SystemSetting.get_value('ADMIN_NOTIFICATION_EMAIL', '').strip()
        or os.environ.get('ADMIN_DEFAULT_EMAIL', '').strip()
        or DEFAULT_REMINDER_GMAIL
    )


def get_upi_gmail_imap_credentials():
    gmail_user = (
        SystemSetting.get_value('UPI_GMAIL_USER', '').strip()
        or os.environ.get('UPI_GMAIL_USER', '').strip()
        or SystemSetting.get_value('SMTP_USER', '').strip()
        or os.environ.get('EMAIL_HOST_USER', '').strip()
        or get_reminder_gmail()
    )
    app_password = (
        SystemSetting.get_value('UPI_GMAIL_APP_PASSWORD', '').strip()
        or os.environ.get('UPI_GMAIL_APP_PASSWORD', '').strip()
        or SystemSetting.get_value('SMTP_PASSWORD', '').strip()
        or os.environ.get('EMAIL_HOST_PASSWORD', '').strip()
    )
    return gmail_user, app_password


def allocate_unique_upi_amount(base_amount, exclude_offer_id=None, exclude_enrollment_id=None):
    """
    Return `base_amount` if no active unpaid UPI offer or enrollment is currently waiting for
    that exact amount; otherwise add +0.01 .. +0.99 to prevent concurrent amount collisions.
    """
    from payments.models import PaymentOffer
    from portal.models import CourseEnrollment

    base_dec = Decimal(str(base_amount)).quantize(Decimal('0.01'))
    qs = PaymentOffer.objects.filter(
        payment_method='upi_auto',
        status__in=('not_sent', 'sent', 'opened', 'failed'),
    )
    if exclude_offer_id:
        qs = qs.exclude(id=exclude_offer_id)

    enr_qs = CourseEnrollment.objects.filter(
        status='pending',
        razorpay_order_id__startswith='UPI_AUTO',
    )
    if exclude_enrollment_id:
        enr_qs = enr_qs.exclude(id=exclude_enrollment_id)

    active_amounts = set()
    for row_amt in qs.values_list('upi_amount', 'discounted_price'):
        val = row_amt[0] or row_amt[1]
        if val is not None:
            active_amounts.add(Decimal(val).quantize(Decimal('0.01')))
    for enr_amt in enr_qs.values_list('amount', flat=True):
        if enr_amt is not None:
            active_amounts.add(Decimal(enr_amt).quantize(Decimal('0.01')))

    if base_dec not in active_amounts:
        return base_dec

    for paise in range(1, 100):
        candidate = (base_dec + Decimal(paise) / Decimal('100')).quantize(Decimal('0.01'))
        if candidate not in active_amounts:
            return candidate
    return base_dec


def build_upi_uri_for_amount(amount, ref_code='', scheme='upi://pay', upi_id=''):
    """Build standard NPCI `upi://pay?...` or app-specific URI for any payable rupee amount."""
    target_upi_id = (upi_id or '').strip() or get_merchant_upi_id()
    payee_name = get_merchant_upi_name()
    amt = Decimal(str(amount)).quantize(Decimal('0.01'))
    raw_ref = re.sub(r'[^A-Za-z0-9 ]+', '', str(ref_code or ''))
    note = f"BLUE ORIGIN PVT LTD {raw_ref}".strip()[:40]
    params = {
        'pa': target_upi_id,
        'pn': payee_name,
        'am': f"{amt:.2f}",
        'cu': 'INR',
        'tn': note,
    }
    return f"{scheme}?{urlencode(params, quote_via=quote)}"


def build_upi_app_links_for_amount(amount, ref_code='', upi_id=''):
    """Return app-specific deep links for PhonePe, GPay, Paytm, BHIM, Amazon Pay, and generic UPI."""
    return {
        'upi': build_upi_uri_for_amount(amount, ref_code, 'upi://pay', upi_id=upi_id),
        'phonepe': build_upi_uri_for_amount(amount, ref_code, 'phonepe://pay', upi_id=upi_id),
        'gpay': build_upi_uri_for_amount(amount, ref_code, 'tez://upi/pay', upi_id=upi_id),
        'paytm': build_upi_uri_for_amount(amount, ref_code, 'paytmmp://pay', upi_id=upi_id),
        'bhim': build_upi_uri_for_amount(amount, ref_code, 'upi://pay', upi_id=upi_id),
        'amazonpay': build_upi_uri_for_amount(amount, ref_code, 'upi://pay', upi_id=upi_id),
    }


def build_upi_payment_uri(offer, scheme='upi://pay'):
    """Build standard NPCI `upi://pay?...` or app-specific URI for a PaymentOffer."""
    upi_id = get_merchant_upi_id() or (offer.upi_id or '').strip()
    amt = (offer.upi_amount or offer.current_payable_amount).quantize(Decimal('0.01'))
    ref_code = offer.offer_code or offer.offer_token[:8]
    return build_upi_uri_for_amount(amt, ref_code, scheme=scheme, upi_id=upi_id)


def build_upi_app_links(offer):
    """Return app-specific deep links for a PaymentOffer."""
    upi_id = get_merchant_upi_id() or (offer.upi_id or '').strip()
    amt = (offer.upi_amount or offer.current_payable_amount).quantize(Decimal('0.01'))
    ref_code = offer.offer_code or offer.offer_token[:8]
    return build_upi_app_links_for_amount(amt, ref_code, upi_id=upi_id)


def generate_upi_qr_data_uri(upi_uri):
    """Render a crisp base64 PNG data URI for the given UPI URI."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )
    qr.add_data(upi_uri)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0F172A", back_color="#FFFFFF")
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    b64 = base64.b64encode(buf.getvalue()).decode('ascii')
    return f"data:image/png;base64,{b64}"


DYNAMIC_QR_TTL_SECONDS = 300  # Rotate every 5 minutes and on every payment/rejection


def get_dynamic_qr_cache_key(offer_id):
    return f"korlance_dyn_qr:{offer_id}"


def invalidate_dynamic_upi_session(offer_id):
    """Destroy the active QR nonce so the next payment/retry always gets a brand-new QR."""
    if offer_id:
        cache.delete(get_dynamic_qr_cache_key(offer_id))


def get_or_rotate_dynamic_upi_session(offer, force_new=False):
    """
    Maintain a 5-minute rotating, payment-bound dynamic UPI QR session for `offer`.
    - Mints a fresh CSPRNG alphanumeric nonce every 300 seconds, on every force refresh,
      whenever amount/UPI ID changes, and after every payment/rejection.
    - Embeds the purely alphanumeric nonce inside `tn` (`KORLANCE <ref> <nonce>`) so
      every UPI app (GPay, PhonePe, Paytm, BHIM) scans cleanly without invalid-QR errors
      while visually changing the QR matrix on every rotation.
    - Returns an HMAC-signed `qr_token` verified on UTR submission to block replay/tampering.
    """
    live_upi_id = get_merchant_upi_id() or (offer.upi_id or '').strip()
    amt = (offer.upi_amount or offer.current_payable_amount).quantize(Decimal('0.01'))
    amt_str = f"{amt:.2f}"
    cache_key = get_dynamic_qr_cache_key(offer.id)
    now = int(time.time())
    state = None if force_new else cache.get(cache_key)

    needs_new = (
        not isinstance(state, dict)
        or not state.get('nonce')
        or now >= int(state.get('exp') or 0)
        or state.get('amt') != amt_str
        or state.get('upi') != live_upi_id
    )
    if needs_new:
        nonce = secrets.token_hex(4).upper()
        exp = now + DYNAMIC_QR_TTL_SECONDS
        state = {
            'nonce': nonce,
            'exp': exp,
            'amt': amt_str,
            'upi': live_upi_id,
            'created_at': now,
        }
        cache.set(cache_key, state, timeout=DYNAMIC_QR_TTL_SECONDS)

    base_ref = re.sub(r'[^A-Za-z0-9]+', '', str(offer.offer_code or offer.offer_token[:8]))[:10]
    dyn_ref = f"{base_ref} {state['nonce']}".strip()
    app_links = build_upi_app_links_for_amount(amt, ref_code=dyn_ref, upi_id=live_upi_id)
    upi_uri = app_links['upi']
    qr_data_uri = generate_upi_qr_data_uri(upi_uri)
    tr_code = f"{base_ref}-{state['nonce']}" if base_ref else state['nonce']
    expires_in = max(1, int(state['exp']) - now)
    qr_token = signing_dumps(
        {
            'oid': offer.id,
            'nonce': state['nonce'],
            'amt': amt_str,
            'upi': live_upi_id,
            'exp': int(state['exp']),
        },
        salt='korlance-dyn-qr',
    )
    return {
        'nonce': state['nonce'],
        'tr_code': tr_code,
        'expires_in': expires_in,
        'expires_at': int(state['exp']),
        'qr_token': qr_token,
        'upi_id': live_upi_id,
        'upi_amount': amt,
        'upi_uri': upi_uri,
        'upi_app_links': app_links,
        'qr_data_uri': qr_data_uri,
    }


def verify_dynamic_qr_token(offer, raw_token):
    """
    Cryptographically validate that submitted UTR/screenshot belongs to the currently active
    (non-expired, non-tampered, non-superseded) 5-minute QR for `offer`.
    Returns `(is_valid: bool, reason_code: str, message: str)`.
    """
    token_str = (raw_token or '').strip()
    if not token_str:
        return False, 'expired', 'QR session token missing or expired. A fresh dynamic QR code has been generated.'

    try:
        data = signing_loads(token_str, salt='korlance-dyn-qr', max_age=DYNAMIC_QR_TTL_SECONDS + 15)
    except SignatureExpired:
        return False, 'expired', 'This QR code expired after 5 minutes for your security. Please scan the newly generated QR code.'
    except BadSignature:
        return False, 'tampered', 'Security alert: tampered or forged QR signature rejected. Refreshing with a valid QR code.'

    if not isinstance(data, dict) or int(data.get('oid') or 0) != offer.id:
        return False, 'tampered', 'Security alert: QR token does not belong to this payment offer.'

    expected_upi = get_merchant_upi_id() or (offer.upi_id or '').strip()
    expected_amt = f"{(offer.upi_amount or offer.current_payable_amount).quantize(Decimal('0.01')):.2f}"
    if data.get('amt') != expected_amt or data.get('upi') != expected_upi:
        return False, 'tampered', 'Security alert: QR payment amount or UPI target changed. Please scan the refreshed QR code.'

    state = cache.get(get_dynamic_qr_cache_key(offer.id))
    now = int(time.time())
    if not isinstance(state, dict) or now >= int(state.get('exp') or 0):
        return False, 'expired', 'This dynamic QR expired after 5 minutes. A fresh QR code has been generated.'

    if not hmac.compare_digest(str(state.get('nonce') or ''), str(data.get('nonce') or '')):
        return False, 'superseded', 'This QR code was replaced by a newer dynamic QR. Please use the latest QR shown on screen.'

    return True, 'ok', ''


def _decode_mime_header(raw_val):
    if not raw_val:
        return ''
    parts = []
    for chunk, charset in decode_header(raw_val):
        if isinstance(chunk, bytes):
            parts.append(chunk.decode(charset or 'utf-8', errors='replace'))
        else:
            parts.append(str(chunk))
    return ''.join(parts)


def _extract_email_text(msg):
    """Extract clean plain-text content from a MIME email message."""
    chunks = []
    if msg.is_multipart():
        for part in msg.walk():
            ctype = (part.get_content_type() or '').lower()
            disp = str(part.get('Content-Disposition') or '').lower()
            if 'attachment' in disp:
                continue
            if ctype in ('text/plain', 'text/html'):
                payload = part.get_payload(decode=True)
                if payload is None:
                    continue
                charset = part.get_content_charset() or 'utf-8'
                text = payload.decode(charset, errors='replace')
                if ctype == 'text/html':
                    text = strip_tags(text)
                chunks.append(text)
    else:
        payload = msg.get_payload(decode=True)
        if payload is not None:
            charset = msg.get_content_charset() or 'utf-8'
            text = payload.decode(charset, errors='replace')
            if (msg.get_content_type() or '').lower() == 'text/html':
                text = strip_tags(text)
            chunks.append(text)
    return re.sub(r'\s+', ' ', ' '.join(chunks)).strip()


def _is_self_or_internal_email(sender_header, subject):
    """Reject any email sent by BLUE ORIGIN itself or the admin's own mailbox to prevent self-approval loops."""
    sender_lower = (sender_header or '').lower()
    subj_lower = (subject or '').lower()
    if '[korlance]' in subj_lower or '[action needed]' in subj_lower or 'korlance' in subj_lower:
        return True
    internal_markers = ('korlance.in', 'korlanceexam', 'inevitableskorlance@gmail.com', 'blueoriginhr@gmail.com')
    gmail_user, _ = get_upi_gmail_imap_credentials()
    if gmail_user and gmail_user.lower() in sender_lower:
        return True
    smtp_user = (SystemSetting.get_value('SMTP_USER', '') or os.environ.get('EMAIL_HOST_USER', '')).strip().lower()
    if smtp_user and smtp_user in sender_lower:
        return True
    return any(m in sender_lower for m in internal_markers)


def _parse_email_datetime(msg):
    """Parse RFC 2822 Date header into a timezone-aware UTC datetime, or None."""
    raw_date = msg.get('Date')
    if not raw_date:
        return None
    try:
        dt = parsedate_to_datetime(raw_date)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=dt_timezone.utc)
        return dt.astimezone(dt_timezone.utc)
    except Exception:
        return None


def parse_bank_credit_alert(subject, body_text, sender=''):
    """
    Strictly inspect an email to verify it is a genuine incoming UPI/bank credit alert.
    Rejects KORLANCE's own alert emails, debits, OTPs, promos, and collect requests.
    Returns `(is_credit: bool, amounts: list[Decimal], utr: str)`.
    """
    if _is_self_or_internal_email(sender, subject):
        return False, [], ''

    combined = f"{subject} {body_text}".strip()
    lower = combined.lower()

    # Must match a strict credit/received phrase (never bare "upi" or "account")
    if not any(phrase in lower for phrase in STRICT_CREDIT_PHRASES):
        return False, [], ''

    # Reject any exclusion keywords (debits, failures, promos, internal alerts, etc.)
    if any(bad in lower for bad in NON_CREDIT_EXCLUSIONS):
        return False, [], ''

    amounts = []
    for pat in CONTEXT_AMOUNT_PATTERNS:
        for match in pat.findall(combined):
            clean = match.replace(',', '').strip()
            try:
                dec = Decimal(clean).quantize(Decimal('0.01'))
                if dec > 0 and dec not in amounts:
                    amounts.append(dec)
            except (InvalidOperation, ValueError):
                continue

    if not amounts:
        return False, [], ''

    utr_match = UTR_PATTERN.search(combined)
    utr = utr_match.group(1) if utr_match else ''
    if utr and len(set(utr)) <= 2:
        utr = ''

    return True, amounts, utr


def send_admin_upi_verified_alert(offer):
    """Send an instant confirmation/reminder email to the admin's personal Gmail."""
    recipient = get_reminder_gmail()
    if not recipient:
        return False, "No admin reminder Gmail configured."

    student = offer.student
    amt = (offer.upi_amount or offer.discounted_price).quantize(Decimal('0.01'))
    subject = f"[KORLANCE] UPI Payment Verified: ₹{amt} from {student.full_name}"
    html = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #e2e8f0; border-radius: 10px;">
      <h2 style="color: #0f766e; margin-top: 0;">Auto-UPI Payment Verified</h2>
      <p>A candidate UPI payment was automatically verified via your Gmail bank alert observer.</p>
      <table style="width: 100%; border-collapse: collapse; margin: 16px 0;">
        <tr><td style="padding: 6px 0; color: #64748b;">Candidate</td><td style="font-weight: bold;">{student.full_name} ({student.email})</td></tr>
        <tr><td style="padding: 6px 0; color: #64748b;">Domain</td><td>{student.domain.name if student.domain else '-'}</td></tr>
        <tr><td style="padding: 6px 0; color: #64748b;">Amount Paid</td><td style="font-weight: bold; color: #0f766e;">₹{amt}</td></tr>
        <tr><td style="padding: 6px 0; color: #64748b;">UPI ID</td><td>{offer.upi_id or get_merchant_upi_id()}</td></tr>
        <tr><td style="padding: 6px 0; color: #64748b;">UTR / Ref</td><td>{offer.upi_utr or offer.razorpay_payment_id or 'Matched by amount'}</td></tr>
        <tr><td style="padding: 6px 0; color: #64748b;">Verified At</td><td>{timezone.localtime(offer.paid_at).strftime('%d %b %Y, %I:%M %p IST') if offer.paid_at else '-'}</td></tr>
      </table>
      <p style="font-size: 13px; color: #475569;">Candidate status is now <strong>Paid</strong> in BLUE ORIGIN Admin.</p>
    </div>
    """
    return dispatch_email_message(
        subject=subject,
        html_content=html,
        text_content=strip_tags(html),
        recipient_email=recipient,
        recipient_name='Blue Origin Admin',
        inline_logo=False,
    )


def send_admin_enrollment_upi_verified_alert(enrollment):
    """Send an instant confirmation email to the admin's Gmail when a Course Enrollment UPI payment is verified."""
    recipient = get_reminder_gmail()
    if not recipient:
        return False, "No admin reminder Gmail configured."

    amt = Decimal(str(enrollment.amount)).quantize(Decimal('0.01'))
    subject = f"[KORLANCE] Course UPI Payment Verified: ₹{amt} from {enrollment.name}"
    html = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #e2e8f0; border-radius: 10px;">
      <h2 style="color: #0f766e; margin-top: 0;">Course Enrollment UPI Payment Verified</h2>
      <p>A student course enrollment UPI payment has been verified.</p>
      <table style="width: 100%; border-collapse: collapse; margin: 16px 0;">
        <tr><td style="padding: 6px 0; color: #64748b;">Student</td><td style="font-weight: bold;">{enrollment.name} ({enrollment.email})</td></tr>
        <tr><td style="padding: 6px 0; color: #64748b;">Program</td><td>{enrollment.course.title}</td></tr>
        <tr><td style="padding: 6px 0; color: #64748b;">Amount Paid</td><td style="font-weight: bold; color: #0f766e;">₹{amt}</td></tr>
        <tr><td style="padding: 6px 0; color: #64748b;">UPI ID</td><td>{get_merchant_upi_id()}</td></tr>
        <tr><td style="padding: 6px 0; color: #64748b;">Payment Ref / UTR</td><td>{enrollment.razorpay_payment_id or 'Matched by amount'}</td></tr>
        <tr><td style="padding: 6px 0; color: #64748b;">Verified At</td><td>{timezone.localtime(enrollment.paid_at).strftime('%d %b %Y, %I:%M %p IST') if enrollment.paid_at else '-'}</td></tr>
      </table>
      <p style="font-size: 13px; color: #475569;">Enrollment status is now <strong>Paid</strong> and official PDF receipt + confirmation email were issued.</p>
    </div>
    """
    return dispatch_email_message(
        subject=subject,
        html_content=html,
        text_content=strip_tags(html),
        recipient_email=recipient,
        recipient_name='Blue Origin Admin',
        inline_logo=False,
    )


def verify_upi_payments_via_gmail(throttle_seconds=3, lookback_days=2):
    """
    Poll Gmail IMAP (`imap.gmail.com`) for recent bank credit-alert emails and match them
    to active unpaid `upi_auto` PaymentOffers and CourseEnrollments.
    Caches already-inspected message IDs so repeated polls only inspect brand-new emails.
    Returns `(checked: bool, matched_count: int, message: str)`.
    """
    from payments.models import PaymentOffer
    from portal.models import CourseEnrollment
    from portal.services import send_enrollment_confirmation_email

    if throttle_seconds and not cache.add('korlance_upi_gmail_poll_lock', '1', timeout=throttle_seconds):
        return False, 0, "Recently checked Gmail."

    gmail_user, app_password = get_upi_gmail_imap_credentials()
    if not gmail_user or not app_password:
        return False, 0, "UPI Gmail IMAP credentials not configured (set UPI_GMAIL_APP_PASSWORD)."

    pending_offers = list(
        PaymentOffer.objects.select_related('student', 'student__domain').filter(
            payment_method='upi_auto',
            status__in=('not_sent', 'sent', 'opened', 'failed'),
        )
    )
    pending_enrollments = list(
        CourseEnrollment.objects.select_related('course').filter(
            status='pending',
            razorpay_order_id__startswith='UPI_AUTO',
        )
    )
    if not pending_offers and not pending_enrollments:
        return True, 0, "No pending UPI offers or enrollments to verify."

    amount_map = {}
    for offer in pending_offers:
        key_amt = (offer.upi_amount or offer.current_payable_amount).quantize(Decimal('0.01'))
        amount_map.setdefault(key_amt, []).append(('offer', offer))
    for enr in pending_enrollments:
        key_amt = Decimal(str(enr.amount)).quantize(Decimal('0.01'))
        amount_map.setdefault(key_amt, []).append(('enrollment', enr))

    matched_count = 0
    since_date = (timezone.now() - timedelta(days=lookback_days)).strftime('%d-%b-%Y')
    mail = None
    try:
        mail = imaplib.IMAP4_SSL('imap.gmail.com', 993, timeout=8)
        mail.login(gmail_user, app_password)
        mail.select('INBOX', readonly=True)
        status, data = mail.uid('search', None, f'(SINCE "{since_date}")')
        if status != 'OK' or not data or not data[0]:
            return True, 0, "No recent emails found in Gmail INBOX."

        uids = data[0].split()[-20:]  # inspect up to latest 20 messages
        for uid_bytes in reversed(uids):
            if not amount_map:
                break
            uid_str = uid_bytes.decode('ascii', errors='ignore')
            seen_key = f"korlance_imap_uid_seen:{gmail_user}:{uid_str}"
            if cache.get(seen_key):
                continue

            res_status, msg_data = mail.uid('fetch', uid_bytes, '(BODY.PEEK[])')
            if res_status != 'OK' or not msg_data or not msg_data[0]:
                continue
            raw_bytes = msg_data[0][1]
            if not isinstance(raw_bytes, (bytes, bytearray)):
                continue
            msg = email.message_from_bytes(raw_bytes)
            msg_id_hdr = (msg.get('Message-ID') or '').strip()[:255]
            sender_hdr = _decode_mime_header(msg.get('From', ''))
            subj = _decode_mime_header(msg.get('Subject', ''))
            email_dt = _parse_email_datetime(msg)
            if email_dt is None:
                cache.set(seen_key, '1', timeout=600)
                continue

            body = _extract_email_text(msg)
            is_credit, amounts, utr = parse_bank_credit_alert(subj, body, sender=sender_hdr)
            if not is_credit:
                cache.set(seen_key, '1', timeout=600)
                continue

            # Permanent DB deduplication: never reuse the same email or UTR on a second offer/enrollment
            from django.db.models import Q as _Q
            if msg_id_hdr and (
                PaymentOffer.objects.filter(
                    _Q(razorpay_raw_payload__imap_message_id=msg_id_hdr)
                    | _Q(razorpay_raw_payload__final_payment__imap_message_id=msg_id_hdr)
                    | _Q(razorpay_raw_payload__partial_payment__imap_message_id=msg_id_hdr)
                ).exists()
                or CourseEnrollment.objects.filter(
                    razorpay_raw_payload__imap_message_id=msg_id_hdr
                ).exists()
            ):
                cache.set(seen_key, '1', timeout=3600)
                continue
            if utr and (
                PaymentOffer.objects.filter(
                    _Q(upi_utr=utr) | _Q(razorpay_payment_id__icontains=utr) | _Q(partial_payment_ref__icontains=utr)
                ).exists()
                or CourseEnrollment.objects.filter(
                    razorpay_payment_id__icontains=utr
                ).exists()
            ):
                cache.set(seen_key, '1', timeout=3600)
                continue

            matched_here = False
            for amt in amounts:
                candidates = amount_map.get(amt)
                if not candidates:
                    continue
                # Only match an email received AFTER the offer/enrollment was created/sent (with 60s clock-skew buffer)
                eligible_idx = None
                for idx, (cand_kind, cand_obj) in enumerate(candidates):
                    ref_ts = (cand_obj.sent_at or cand_obj.created_at) if cand_kind == 'offer' else cand_obj.created_at
                    if ref_ts is None:
                        continue
                    ref_utc = ref_ts.astimezone(dt_timezone.utc) if ref_ts.tzinfo else ref_ts.replace(tzinfo=dt_timezone.utc)
                    if email_dt >= (ref_utc - timedelta(seconds=60)):
                        eligible_idx = idx
                        break
                if eligible_idx is None:
                    continue

                cand_kind, cand_obj = candidates.pop(eligible_idx)
                if not candidates:
                    amount_map.pop(amt, None)
                matched_payload = {
                    'payment_method': 'upi_auto',
                    'subject': subj[:250],
                    'sender': sender_hdr[:150],
                    'amount': str(amt),
                    'utr': utr,
                    'imap_message_id': msg_id_hdr,
                    'email_date_utc': email_dt.isoformat(),
                    'gmail_user': gmail_user,
                }
                if cand_kind == 'offer':
                    cand_obj.mark_paid_from_upi(
                        utr=utr,
                        source='gmail_imap',
                        payload=matched_payload,
                    )
                    try:
                        send_admin_upi_verified_alert(cand_obj)
                    except Exception as mail_exc:
                        logger.warning("Failed sending admin UPI confirmation alert: %s", mail_exc)
                else:
                    ref_id = f"UPI:{utr}"[:100] if utr else f"UPI:gmail_imap:{int(timezone.now().timestamp())}"[:100]
                    cand_obj.mark_paid(
                        payment_id=ref_id,
                        signature='upi_gmail_imap',
                        payload=matched_payload,
                    )
                    try:
                        if not cand_obj.confirmation_sent:
                            send_enrollment_confirmation_email(cand_obj)
                        send_admin_enrollment_upi_verified_alert(cand_obj)
                    except Exception as mail_exc:
                        logger.warning("Failed sending enrollment UPI confirmation alert: %s", mail_exc)
                matched_count += 1
                matched_here = True
                break

            if matched_here:
                cache.set(seen_key, '1', timeout=3600)

        return True, matched_count, f"Checked Gmail INBOX; matched {matched_count} payment(s)."
    except Exception as exc:
        logger.warning("Gmail IMAP UPI verification error: %s", exc)
        return False, matched_count, f"Gmail IMAP check failed: {exc}"
    finally:
        if mail is not None:
            try:
                mail.logout()
            except Exception:
                pass


UPI_ACTION_SALT = 'korlance-upi-admin-action'


def sign_upi_admin_action(offer_id, utr, action, enrollment_id=None):
    """Create a 100% URL-safe, unforgeable, expiring signed token for 1-tap iPhone email Approve/Reject."""
    if enrollment_id is not None:
        payload = {'enrollment_id': int(enrollment_id), 'utr': str(utr), 'action': str(action)}
    else:
        payload = {'offer_id': int(offer_id), 'utr': str(utr), 'action': str(action)}
    # signing.dumps base64url-encodes the JSON so Gmail/iOS Mail never corrupts {, }, ", or :
    return signing_dumps(payload, salt=UPI_ACTION_SALT)


def verify_upi_admin_action_token(signed_token, max_age=86400):
    """Validate and decode a signed 1-tap UPI Approve/Reject token (default 24h expiry)."""
    from urllib.parse import unquote

    token = unquote(str(signed_token or '')).strip()
    try:
        data = signing_loads(token, salt=UPI_ACTION_SALT, max_age=max_age)
        if (
            not isinstance(data, dict)
            or data.get('action') not in ('approve', 'reject')
            or ('offer_id' not in data and 'enrollment_id' not in data)
        ):
            return None, 'Invalid action.'
        return data, ''
    except SignatureExpired:
        return None, 'This verification link has expired (older than 24 hours).'
    except (BadSignature, ValueError, TypeError):
        return None, 'Invalid or tampered verification link.'


def validate_upi_utr(raw_utr, offer=None, enrollment=None):
    """
    Guard against fake, repeated, sequential, or already-used 12-digit UPI UTR numbers.
    Checks uniqueness across BOTH PaymentOffer and CourseEnrollment records.
    Returns `(is_valid: bool, clean_utr: str, error_message: str)`.
    """
    from django.db.models import Q
    from payments.models import PaymentOffer
    from portal.models import CourseEnrollment

    clean = ''.join(ch for ch in str(raw_utr or '') if ch.isdigit())
    if len(clean) != 12:
        return False, '', 'Please enter a valid 12-digit UPI UTR / Reference number from your payment receipt.'

    # Reject repeated single-digit fakes (e.g. 000000000000, 111111111111)
    if len(set(clean)) <= 2:
        return False, '', 'This does not look like a real UPI UTR number. Please copy the exact 12-digit UTR from your UPI app.'

    # Reject simple ascending/descending sequential fakes (e.g. 123456789012, 987654321098)
    if clean in '01234567890123456789' or clean in '98765432109876543210':
        return False, '', 'This does not look like a real UPI UTR number. Please copy the exact 12-digit UTR from your UPI app.'

    # Prevent reusing a UTR already recorded on any offer, partial payment, or course enrollment
    dup_qs = PaymentOffer.objects.filter(
        Q(upi_utr=clean)
        | Q(razorpay_payment_id__icontains=clean)
        | Q(partial_payment_ref__icontains=clean)
    )
    if offer is not None:
        if offer.partial_payment_ref and clean in offer.partial_payment_ref:
            return False, '', 'This UTR was already used for your earlier partial payment. Enter the new transaction UTR.'
        dup_qs = dup_qs.exclude(id=offer.id)

    enr_dup_qs = CourseEnrollment.objects.filter(razorpay_payment_id__icontains=clean)
    if enrollment is not None:
        enr_dup_qs = enr_dup_qs.exclude(id=enrollment.id)

    if dup_qs.exists() or enr_dup_qs.exists():
        return False, '', 'This UTR has already been used for another payment. Please enter the unique 12-digit UTR for this transaction.'

    return True, clean, ''


def send_admin_utr_submitted_alert(offer=None, utr='', base_url='', enrollment=None, screenshot_url=''):
    """
    Notify admin's Gmail immediately (attaching the optimized payment screenshot JPEG directly)
    with signed 1-tap Approve / Reject buttons, and push to Admin WhatsApp (+91 9494422654)
    when WhatsApp Cloud API is configured.
    """
    from payments.whatsapp_service import send_whatsapp_auto_notification

    recipient = get_reminder_gmail()
    if not recipient or not utr or (offer is None and enrollment is None):
        return False, "Missing recipient, target, or UTR."

    shot_fs_path = None
    if enrollment is not None:
        cache_key = f"korlance_enroll_utr_alert:{enrollment.id}:{utr}"
        payer_name = enrollment.name
        payer_email = enrollment.email
        program_name = enrollment.course.title
        amt = Decimal(str(enrollment.amount)).quantize(Decimal('0.01'))
        upi_id = ((enrollment.razorpay_raw_payload or {}).get('upi_id') or '').strip() or get_merchant_upi_id()
        role_label = 'Student'
        approve_tok = sign_upi_admin_action(0, utr, 'approve', enrollment_id=enrollment.id)
        reject_tok = sign_upi_admin_action(0, utr, 'reject', enrollment_id=enrollment.id)
        if getattr(enrollment, 'upi_screenshot', None):
            try:
                if not screenshot_url:
                    screenshot_url = enrollment.upi_screenshot.url
                shot_fs_path = enrollment.upi_screenshot.path
            except Exception:
                shot_fs_path = None
    else:
        cache_key = f"korlance_utr_alert:{offer.id}:{utr}"
        student = offer.student
        payer_name = student.full_name
        payer_email = student.email
        program_name = student.domain.name if student.domain else 'Internship Program'
        amt = (offer.upi_amount or offer.discounted_price).quantize(Decimal('0.01'))
        upi_id = offer.upi_id or get_merchant_upi_id()
        role_label = 'Candidate'
        approve_tok = sign_upi_admin_action(offer.id, utr, 'approve')
        reject_tok = sign_upi_admin_action(offer.id, utr, 'reject')
        if getattr(offer, 'upi_screenshot', None):
            try:
                if not screenshot_url:
                    screenshot_url = offer.upi_screenshot.url
                shot_fs_path = offer.upi_screenshot.path
            except Exception:
                shot_fs_path = None

    if shot_fs_path and not os.path.exists(shot_fs_path):
        shot_fs_path = None

    if not cache.add(cache_key, '1', timeout=300):
        return True, "Alert recently sent."

    clean_base = (base_url or '').rstrip('/')
    approve_url = f"{clean_base}/upi/admin-action/{approve_tok}/"
    reject_url = f"{clean_base}/upi/admin-action/{reject_tok}/"
    abs_shot_url = f"{clean_base}{screenshot_url}" if screenshot_url and screenshot_url.startswith('/') else screenshot_url
    shot_row = (
        f'<tr><td style="padding: 6px 0; color: #64748b;">Screenshot</td>'
        f'<td><a href="{abs_shot_url}" style="color:#2563eb;font-weight:bold;">View Uploaded Screenshot &rarr;</a> (attached below)</td></tr>'
        if abs_shot_url
        else '<tr><td style="padding: 6px 0; color: #64748b;">Screenshot</td><td style="color:#64748b;">Not uploaded (UTR only)</td></tr>'
    )

    try:
        wa_caption = (
            f"BLUE ORIGIN Payment Verification\n"
            f"{role_label}: {payer_name} ({payer_email})\n"
            f"Program: {program_name}\n"
            f"Amount: Rs.{amt}\n"
            f"UTR: {utr}\n"
            f"Approve: {approve_url}\n"
            f"Reject: {reject_url}"
        )
        send_whatsapp_auto_notification(
            wa_caption,
            image_url=abs_shot_url,
            image_path=shot_fs_path or '',
        )
    except Exception:
        pass

    subject = f"[ACTION NEEDED] Verify ₹{amt} from {payer_name} (UTR: {utr})"
    html = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 22px; border: 1px solid #e2e8f0; border-radius: 12px; background: #ffffff;">
      <div style="font-size: 12px; font-weight: bold; color: #2563eb; text-transform: uppercase; letter-spacing: 0.5px;">BLUE ORIGIN PVT LTD &middot; Quick Payment Verification</div>
      <h2 style="color: #0f172a; margin: 8px 0 12px;">Did you receive ₹{amt} in Paytm?</h2>
      <table style="width: 100%; border-collapse: collapse; margin-bottom: 18px; font-size: 14px;">
        <tr><td style="padding: 6px 0; color: #64748b;">{role_label}</td><td style="font-weight: bold; color: #0f172a;">{payer_name}</td></tr>
        <tr><td style="padding: 6px 0; color: #64748b;">Email</td><td>{payer_email}</td></tr>
        <tr><td style="padding: 6px 0; color: #64748b;">Amount</td><td style="font-weight: bold; color: #16a34a; font-size: 16px;">₹{amt}</td></tr>
        <tr><td style="padding: 6px 0; color: #64748b;">UPI Ref / UTR</td><td style="font-family: monospace; font-weight: bold;">{utr}</td></tr>
        <tr><td style="padding: 6px 0; color: #64748b;">UPI ID</td><td>{upi_id}</td></tr>
        {shot_row}
      </table>
      <p style="font-size: 13px; color: #475569; margin-bottom: 18px;">
        Check your Paytm popup &amp; the attached screenshot for <strong>₹{amt}</strong>, then tap a button below. The payer's screen updates in 2–3 seconds.
      </p>
      <div style="margin: 18px 0;">
        <a href="{approve_url}" style="display: inline-block; background: #16a34a; color: #ffffff; text-decoration: none; font-weight: bold; padding: 13px 24px; border-radius: 8px; margin-right: 10px; margin-bottom: 8px;">
          &#10003; Approve Payment (₹{amt})
        </a>
        <a href="{reject_url}" style="display: inline-block; background: #dc2626; color: #ffffff; text-decoration: none; font-weight: bold; padding: 13px 20px; border-radius: 8px; margin-bottom: 8px;">
          &#10005; Not Received / Reject
        </a>
      </div>
      <p style="font-size: 11px; color: #94a3b8; margin-top: 16px;">
        Secured signed link &middot; expires in 24 hours.
      </p>
    </div>
    """
    return dispatch_email_message(
        subject=subject,
        html_content=html,
        text_content=strip_tags(html),
        recipient_email=recipient,
        recipient_name='Blue Origin Admin',
        attachment_path=shot_fs_path,
        attachment_mime='image/jpeg',
        inline_logo=False,
    )


def send_admin_partial_request_alert(offer, requested_amount):
    """Notify admin's personal Gmail immediately when a candidate requests a partial payment."""
    recipient = get_reminder_gmail()
    if not recipient:
        return False, "Missing recipient."
    student = offer.student
    req_amt = Decimal(str(requested_amount)).quantize(Decimal('0.01'))
    rem_after = max(Decimal('0.00'), (offer.remaining_amount - req_amt).quantize(Decimal('0.01')))
    subject = f"[ACTION NEEDED] Partial Payment Request (₹{req_amt}) — {student.full_name}"
    html = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #e2e8f0; border-radius: 10px;">
      <h3 style="color: #7c3aed; margin-top: 0;">Partial Payment Request</h3>
      <p><strong>{student.full_name}</strong> ({student.email}) requested to pay <strong>₹{req_amt}</strong> now (Remaining balance: <strong>₹{rem_after}</strong> out of ₹{offer.remaining_amount}).</p>
      <p style="font-size: 13px; color: #475569;">Open <strong>BLUE ORIGIN Admin → Send Payment Link</strong> to approve or reject this request in the popup.</p>
    </div>
    """
    return dispatch_email_message(
        subject=subject,
        html_content=html,
        text_content=strip_tags(html),
        recipient_email=recipient,
        recipient_name='Blue Origin Admin',
        inline_logo=False,
    )


def verify_youpi_webhook_signature(raw_body, signature_header, webhook_secret):
    """Constant-time verification of YouPI-PG `X-Gateway-Signature` HMAC-SHA256."""
    if not webhook_secret or not signature_header or not raw_body:
        return False
    sig = signature_header.strip()
    if sig.startswith('sha256='):
        sig = sig[7:]
    expected = hmac.new(
        webhook_secret.encode('utf-8'),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, sig)
