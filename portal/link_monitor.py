"""
Daily & On-Demand Payment Link Verification Engine + Multi-Admin Alert Notifier.
Always includes blueoriginhr@gmail.com alongside all configured admin emails whenever
any payment link is broken, unreachable, invalid, or reports issues.
"""

import os
import threading
from urllib.parse import urlparse

import requests
from django.contrib.auth.models import User
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.html import strip_tags

from core.models import SystemSetting
from email_service.mailer import dispatch_email_message
from email_service.models import EmailDeliveryLog
from payments.models import PaymentOffer
from portal.models import Course, PaymentLinkHealthLog


REQUIRED_ALERT_EMAIL = 'blueoriginhr@gmail.com'
VALID_RAZORPAY_HOSTS = ('rzp.io', 'pages.razorpay.com', 'razorpay.me', 'api.razorpay.com', 'razorpay.com')


def get_all_payment_alert_recipients():
    """
    Aggregate configured primary/admin/support emails cleanly.
    Falls back to REQUIRED_ALERT_EMAIL when no custom primary admin email is saved.
    """
    saved_admin = SystemSetting.get_value('ADMIN_NOTIFICATION_EMAIL', '').strip()
    saved_smtp = SystemSetting.get_value('SMTP_USER', '').strip()
    raw_candidates = [
        saved_admin,
        saved_smtp,
        SystemSetting.get_value('PAYMENT_SUPPORT_EMAIL', '').strip(),
        os.environ.get('PAYMENT_SUPPORT_EMAIL', ''),
        os.environ.get('ADMIN_DEFAULT_EMAIL', REQUIRED_ALERT_EMAIL),
    ]
    if not saved_admin and not saved_smtp:
        raw_candidates.append(REQUIRED_ALERT_EMAIL)

    extra_csv = SystemSetting.get_value('PAYMENT_ALERT_EMAILS', '') or os.environ.get('PAYMENT_ALERT_EMAILS', '')
    for part in extra_csv.replace(';', ',').split(','):
        if part.strip():
            raw_candidates.append(part.strip())

    for staff_email in User.objects.filter(is_active=True, is_staff=True).exclude(email='').values_list('email', flat=True):
        raw_candidates.append(staff_email)

    seen = set()
    cleaned = []
    for item in raw_candidates:
        em = (item or '').strip().lower()
        if em and '@' in em and em not in seen:
            seen.add(em)
            cleaned.append(em)
    return cleaned


def probe_payment_link(url):
    """
    Validate URL structure and perform live HTTP health check.
    Returns (is_healthy: bool, http_status: int|None, detail: str).
    """
    url_clean = (url or '').strip()
    if not url_clean:
        return False, None, 'Payment link URL is empty.'

    parsed = urlparse(url_clean)
    if parsed.scheme.lower() != 'https':
        return False, None, 'Payment link must start with https://'

    host = (parsed.hostname or '').lower()
    if not any(host == h or host.endswith('.' + h) for h in VALID_RAZORPAY_HOSTS):
        return False, None, f'Unrecognized payment host "{host}". Must point to Razorpay.'

    headers = {'User-Agent': 'KorlancePaymentLinkMonitor/1.0'}
    try:
        resp = requests.get(url_clean, timeout=8, allow_redirects=True, headers=headers)
        code = int(resp.status_code)
        if code >= 400:
            return False, code, f'HTTP {code} error returned when opening payment link.'
        body_lower = (resp.text or '')[:3000].lower()
        for bad_phrase in ('payment link expired', 'invalid payment link', 'link is no longer active', '404 not found'):
            if bad_phrase in body_lower:
                return False, code, f'Page returned warning: "{bad_phrase}".'
        return True, code, f'Healthy (HTTP {code})'
    except Exception as exc:
        return False, None, f'Connection / SSL check failed: {exc}'


def verify_all_payment_links_and_notify(triggered_by='manual', always_send_summary=False):
    """
    Verify all configured Course payment links, global default link, and active Offer links.
    Whenever ANY issue is found (or always_send_summary=True), dispatches an alert email to
    all admin email addresses AND blueoriginhr@gmail.com.
    Returns summary dict.
    """
    targets = []

    default_link = SystemSetting.get_value('COURSE_DEFAULT_PAYMENT_LINK', '').strip()
    if default_link:
        targets.append(('default_setting', 'Default Course Payment Link', default_link))

    for course in Course.objects.filter(is_active=True).order_by('display_order', 'title'):
        if course.payment_link_url:
            targets.append(('course', f'Course: {course.title}', course.payment_link_url))

    for offer in PaymentOffer.objects.exclude(status='paid').select_related('student'):
        if offer.razorpay_link:
            targets.append(('candidate_offer', f'Offer: {offer.student.full_name} ({offer.student.email})', offer.razorpay_link))

    results = []
    broken_items = []
    recipients = get_all_payment_alert_recipients()
    recipients_str = ', '.join(recipients)

    for src, label, url in targets:
        ok, status_code, detail = probe_payment_link(url)
        row = {
            'source': src,
            'label': label,
            'url': url,
            'is_healthy': ok,
            'http_status': status_code,
            'detail': detail,
        }
        results.append(row)
        if not ok:
            broken_items.append(row)

    should_email = bool(broken_items) or always_send_summary
    emailed_count = 0
    if should_email and recipients:
        subject = (
            f"[ACTION REQUIRED] {len(broken_items)} Payment Link Issue(s) Detected | BLUE ORIGIN"
            if broken_items
            else f"[DAILY VERIFIED] All {len(results)} Payment Links Healthy | BLUE ORIGIN"
        )
        html_body = render_to_string(
            'emails/payment_link_alert_email.html',
            {
                'triggered_by': triggered_by,
                'checked_at': timezone.localtime(timezone.now()),
                'total_checked': len(results),
                'broken_items': broken_items,
                'results': results,
                'recipients': recipients,
            },
        )
        text_body = strip_tags(html_body)
        default_from = os.environ.get('DEFAULT_FROM_EMAIL', 'BLUE ORIGIN Recruitment <blueoriginhr@gmail.com>')
        from_email = SystemSetting.get_value('DEFAULT_FROM_EMAIL', default_from)

        for rcpt in recipients:
            log = EmailDeliveryLog.objects.create(
                recipient_email=rcpt,
                recipient_name='Blue Origin Admin Alert',
                email_type='payment_link_alert',
                subject=subject,
                status='pending',
            )
            sent_ok, sent_msg = dispatch_email_message(
                subject=subject,
                html_content=html_body,
                text_content=text_body,
                recipient_email=rcpt,
                recipient_name='Blue Origin Administrator',
                from_email=from_email,
                inline_logo=True,
            )
            log.status = 'sent' if sent_ok else 'failed'
            if not sent_ok:
                log.error_message = str(sent_msg)[:500]
            log.save()
            if sent_ok:
                emailed_count += 1

    # Save audit rows
    for row in results:
        PaymentLinkHealthLog.objects.create(
            source=row['source'],
            label=row['label'][:200],
            url=row['url'][:500],
            is_healthy=row['is_healthy'],
            http_status=row['http_status'],
            error_detail=row['detail'][:500],
            alert_sent=(not row['is_healthy'] and emailed_count > 0) or (always_send_summary and emailed_count > 0),
            alert_recipients=recipients_str if should_email else '',
        )

    SystemSetting.set_value('LAST_DAILY_LINK_CHECK_DATE', timezone.localdate().isoformat())

    return {
        'total_checked': len(results),
        'healthy_count': len(results) - len(broken_items),
        'broken_count': len(broken_items),
        'broken_items': broken_items,
        'results': results,
        'recipients': recipients,
        'emailed_count': emailed_count,
    }


def maybe_run_daily_link_check():
    """
    Lightweight once-per-day background trigger when Admin portal runs,
    ensuring daily checks run even without an external scheduler.
    """
    today_str = timezone.localdate().isoformat()
    last_date = SystemSetting.get_value('LAST_DAILY_LINK_CHECK_DATE', '')
    if last_date == today_str:
        return False

    SystemSetting.set_value('LAST_DAILY_LINK_CHECK_DATE', today_str)

    def _runner():
        try:
            verify_all_payment_links_and_notify(triggered_by='auto_daily_admin_check', always_send_summary=False)
        except Exception:
            pass

    threading.Thread(target=_runner, daemon=True).start()
    return True
