"""
Validation, Rate Limiting, Email Rendering & Verified Razorpay Sync Services
for the BLUE ORIGIN Payment & Offer Module.
"""

import hmac
import hashlib
import os
import re
from datetime import timedelta
from decimal import Decimal, InvalidOperation
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import requests
from django.core.cache import cache
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.html import strip_tags

from core.models import SystemSetting
from email_service.mailer import (
    classify_email_error,
    dispatch_email_message,
    validate_recipient_email,
)
from email_service.models import EmailDeliveryLog

RAZORPAY_ALLOWED_HOSTS = {
    'rzp.io',
    'pages.razorpay.com',
    'links.razorpay.com',
    'razorpay.me',
    'razorpay.com',
}

OFFER_BENEFITS = [
    ("Offer Letter", "Official Blue Origin Pvt Ltd engagement & onboarding confirmation"),
    ("Joining Letter", "Scheduled joining authorization for your specialized track"),
    ("Internship Certificate", "Verified completion certificate backed by project review"),
    ("Credit Certificate", "Academic credit documentation aligned to university norms"),
    ("Performance Report", "Detailed multi-round scorecard & mentor skill evaluation"),
    ("Letter of Recommendation", "Personalized endorsement highlighting domain competencies"),
    ("Pre-Placement Assurance", "Structured placement preparation & startup interview connects"),
]

DUPLICATE_SEND_COOLDOWN_SECONDS = 60
MAX_ADMIN_SENDS_PER_MINUTE = 60

# Official 32 tied startup & technology partner companies across domains
PARTNER_CATALOG_32 = [
    ("Databricks", "Data & AI", "data-science-analytics", "databricks.com", "#FF3621"),
    ("Sarvam AI", "AI & Machine Learning", "ai-ml", "sarvam.ai", "#002080"),
    ("TrueFoundry", "AI & Cloud Ops", "cloud-computing", "truefoundry.com", "#2563EB"),
    ("Ema", "Generative AI", "ai-ml", "ema.co", "#7C3AED"),
    ("Acceldata", "Data Observability", "data-science-analytics", "acceldata.io", "#0284C7"),
    ("Pramaana Labs", "AI & Vision", "ai-ml", "", "#0070F8"),
    ("Enterpret", "Customer Analytics", "data-science-analytics", "enterpret.com", "#059669"),
    ("100ms", "Real-Time Web SDK", "full-stack-web-development", "100ms.live", "#1D4ED8"),
    ("AiPrise", "FinTech & Risk AI", "finance-fintech", "aiprise.com", "#0F766E"),
    ("Ninjacart", "AgriTech & Supply Chain", "agriculture-technology", "ninjacart.in", "#16A34A"),
    ("FamPay", "FinTech", "finance-fintech", "fampay.in", "#EA580C"),
    ("GoSats", "FinTech Rewards", "finance-fintech", "gosats.io", "#D97706"),
    ("Vegapay", "FinTech Infrastructure", "finance-fintech", "vegapay.tech", "#002080"),
    ("Exponent Energy", "EV & Embedded Tech", "hybrid-vehicles", "exponent.energy", "#0D9488"),
    ("Scimplify", "Specialty DeepTech", "business-management", "scimplify.com", "#0369A1"),
    ("Salad Days", "Consumer FoodTech", "food-technology", "saladdays.co", "#15803D"),
    ("Apna", "Career Tech & HR", "human-resources", "apna.co", "#0F766E"),
    ("Meesho", "E-Commerce Tech", "full-stack-web-development", "meesho.com", "#9D174D"),
    ("Mensa Brands", "D2C & Brand Tech", "digital-marketing", "mensabrands.com", "#312E81"),
    ("Vyapar", "Business SaaS", "business-management", "vyaparapp.in", "#DC2626"),
    ("Swiggy", "Consumer & Logistics", "full-stack-web-development", "swiggy.com", "#EA580C"),
    ("Codingal", "EdTech Coding", "python-data-science", "codingal.com", "#0070F8"),
    ("Razorpay", "Payments & FinTech", "finance-fintech", "razorpay.com", "#0B5ED7"),
    ("CRED", "FinTech & Mobile", "mobile-app-development", "cred.club", "#1F2937"),
    ("Groww", "WealthTech", "finance-fintech", "groww.in", "#00B386"),
    ("Cashfree Payments", "Payments Tech", "finance-fintech", "cashfree.com", "#0070F8"),
    ("Hevo Data", "Data Pipelines", "data-science-analytics", "hevodata.com", "#2563EB"),
    ("Sigmoid", "Data & Analytics", "data-science-analytics", "sigmoid.com", "#1E40AF"),
    ("Bolna", "Voice AI", "ai-ml", "bolna.ai", "#7E22CE"),
    ("Cyble", "Cyber Security", "cyber-security", "cyble.com", "#0F172A"),
    ("Astrome Technologies", "Space & Wireless IoT", "iot", "astrome.co", "#1E3A8A"),
    ("Analyze.ai", "AI & Analytics", "ai-ml", "analyze.ai", "#0070F8"),
    ("OLA Electronics", "IoT & Embedded Systems", "embedded-systems", "olaelectric.com", "#111827"),
    ("OLA Motors", "EV & Embedded Systems", "iot", "olaelectric.com", "#16A34A"),
    ("Ather Energy", "EV & Embedded IoT", "embedded-systems", "atherenergy.com", "#0D9488"),
    ("Euler Motors", "EV & IoT Systems", "iot", "eulermotors.com", "#2563EB"),
    ("Altizon", "Industrial IoT", "iot", "altizon.com", "#EA580C"),
    ("Cavli Wireless", "Cellular IoT & Embedded", "iot", "cavliwireless.com", "#0070F8"),
    ("STMicroelectronics", "Embedded Semiconductors", "embedded-systems", "st.com", "#0369A1"),
    ("Texas Instruments", "Embedded & Analog ICs", "embedded-systems", "ti.com", "#DC2626"),
]

PARTNER_BRAND_LOOKUP = {
    name.lower(): {"website_domain": web, "brand_color": color}
    for name, _, _, web, color in PARTNER_CATALOG_32
}

CANDIDATE_FEEDBACKS = [
    {
        "name": "Rohan Deshmukh",
        "domain": "AI & Machine Learning",
        "rating": 5,
        "quote": "The 30-MCQ evaluation and technical interview feedback were spot on. Unlocking the performance fee waiver made joining seamless and transparent.",
    },
    {
        "name": "Sneha Nair",
        "domain": "Data Science & Analytics",
        "rating": 5,
        "quote": "Receiving the Offer Letter, Credit Certificate, and detailed Performance Report together gave my resume real credibility during startup interviews.",
    },
    {
        "name": "Karthikeya Reddy",
        "domain": "Full Stack Web Development",
        "rating": 5,
        "quote": "Smooth process from Round 1 exam to the personalized offer page. Having mentorship plus connects to tied-up startups helped me land interviews fast.",
    },
    {
        "name": "Ananya Kulkarni",
        "domain": "Cyber Security",
        "rating": 4,
        "quote": "Clear fee breakdown after performance rounds and instant Razorpay checkout verification. Truly organized and candidate-friendly platform.",
    },
]


def validate_razorpay_url(raw_url):
    """Verify URL is a genuine HTTPS Razorpay payment or pages link."""
    url = (raw_url or '').strip()
    if not url:
        return False, "Razorpay payment link is required."
    parsed = urlparse(url)
    if parsed.scheme.lower() != 'https':
        return False, "Razorpay link must use HTTPS (e.g., https://rzp.io/...)."
    host = (parsed.hostname or '').lower()
    if not (
        host in RAZORPAY_ALLOWED_HOSTS
        or host.endswith('.razorpay.com')
        or host.endswith('.rzp.io')
    ):
        return False, "Link must point to a genuine Razorpay domain (rzp.io or *.razorpay.com)."
    if len((parsed.path or '').strip('/')) < 2:
        return False, "Razorpay link path looks incomplete."
    return True, url


def extract_razorpay_plink_id(raw_url, explicit_id=''):
    """Extract a `plink_...` identifier from an explicit value or Razorpay URL if present."""
    if explicit_id and explicit_id.strip().startswith('plink_'):
        return explicit_id.strip()
    m = re.search(r'(plink_[A-Za-z0-9]+)', raw_url or '')
    return m.group(1) if m else ''


def _is_trusted_razorpay_host(host):
    h = (host or '').lower().split(':')[0].strip('.')
    if not h:
        return False
    return h in RAZORPAY_ALLOWED_HOSTS or any(h.endswith('.' + allowed) for allowed in RAZORPAY_ALLOWED_HOSTS)


def _expand_razorpay_short_url(url):
    """
    Safely resolve rzp.io short links to their underlying pages.razorpay.com/.../view URL
    so query parameters (`amount`, `name`, `email`, `phone`, `domain`, `em_code`) prefill fields.
    Only follows redirects to trusted Razorpay domains; caches hits for 1 hour.
    """
    parsed = urlparse(url)
    host = (parsed.hostname or '').lower()
    if not host.endswith('rzp.io'):
        return url

    cache_key = f"korlance_rzp_expand:{url}"
    cached = cache.get(cache_key)
    if cached:
        return cached

    current = url
    try:
        for _ in range(3):
            resp = requests.head(current, allow_redirects=False, timeout=2.5)
            loc = resp.headers.get('Location') or resp.headers.get('location')
            if not loc or resp.status_code not in (301, 302, 303, 307, 308):
                break
            if loc.startswith('/'):
                c_parsed = urlparse(current)
                loc = f"{c_parsed.scheme}://{c_parsed.netloc}{loc}"
            target_parsed = urlparse(loc)
            if target_parsed.scheme != 'https' or not _is_trusted_razorpay_host(target_parsed.hostname):
                break
            current = loc
            if 'pages.razorpay.com' in (target_parsed.hostname or '').lower():
                break
    except Exception:
        return url

    if current != url and 'razorpay.com' in (urlparse(current).hostname or '').lower():
        cache.set(cache_key, current, timeout=3600)
    return current


def build_prefilled_razorpay_url(
    base_url,
    name='',
    email='',
    phone='',
    domain='',
    amount=None,
    em_code='',
    resolve_short_link=True,
):
    """
    Append Razorpay Payment Page prefill query parameters (`name`, `email`, `phone`,
    `domain`, `amount`, `em_code`) cleanly to a validated Razorpay URL.
    """
    ok, clean_url = validate_razorpay_url(base_url)
    if not ok:
        return base_url

    target_url = _expand_razorpay_short_url(clean_url) if resolve_short_link else clean_url
    parsed = urlparse(target_url)
    query_items = dict(parse_qsl(parsed.query, keep_blank_values=True))

    clean_digits = re.sub(r'\D', '', str(phone or ''))
    clean_phone = clean_digits[-10:] if len(clean_digits) >= 10 else str(phone or '').strip()

    clean_amount = ''
    if amount is not None and str(amount).strip():
        try:
            amt_dec = Decimal(str(amount).strip()).quantize(Decimal('0.01'))
            clean_amount = str(int(amt_dec)) if amt_dec == amt_dec.to_integral_value() else str(amt_dec)
        except Exception:
            clean_amount = ''

    prefill_map = {
        'name': (name or '').strip()[:120],
        'email': (email or '').strip()[:254],
        'phone': clean_phone[:20],
        'domain': (domain or '').strip()[:120],
        'amount': clean_amount,
        'em_code': (em_code or '').strip()[:60],
    }
    for k, v in prefill_map.items():
        if v:
            query_items[k] = v

    return urlunparse((
        parsed.scheme,
        parsed.netloc,
        parsed.path,
        parsed.params,
        urlencode(query_items),
        parsed.fragment,
    ))


def validate_offer_prices(actual_raw, discounted_raw):
    """Validate actual and performance-based prices are positive and discounted <= actual."""
    try:
        actual = Decimal(str(actual_raw).strip()).quantize(Decimal('0.01'))
        discounted = Decimal(str(discounted_raw).strip()).quantize(Decimal('0.01'))
    except (InvalidOperation, ValueError, TypeError):
        return False, None, None, "Please enter valid numeric prices for Actual Price and Price After Performance."

    if actual <= 0 or discounted <= 0:
        return False, None, None, "Both prices must be greater than ₹0."
    if actual > Decimal('1000000.00') or discounted > Decimal('1000000.00'):
        return False, None, None, "Price exceeds the maximum supported limit."
    if discounted > actual:
        return False, None, None, "Price After Performance cannot exceed Actual Price."
    return True, actual, discounted, ""


def validate_phone_number(raw_phone):
    """Normalize and verify a valid 10-digit Indian/standard contact phone number."""
    digits = re.sub(r'\D', '', str(raw_phone or ''))
    if len(digits) == 12 and digits.startswith('91'):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith('0'):
        digits = digits[1:]
    if len(digits) != 10:
        return False, "", "Please provide a valid 10-digit phone number."
    return True, digits, ""


def build_payment_offer_email_context(offer, base_url=''):
    """Build exact template context used by both preview modal and email dispatcher."""
    student = offer.student
    offer_url = f"{base_url}/offer/{offer.offer_token}/" if base_url else f"/offer/{offer.offer_token}/"
    support_email = SystemSetting.get_value(
        'PAYMENT_SUPPORT_EMAIL',
        SystemSetting.get_value(
            'ADMIN_NOTIFICATION_EMAIL',
            os.environ.get('ADMIN_DEFAULT_EMAIL', 'blueoriginhr@gmail.com'),
        ),
    )
    support_phone = SystemSetting.get_value(
        'PAYMENT_SUPPORT_PHONE',
        os.environ.get('KORLANCE_SUPPORT_PHONE', ''),
    )
    return {
        'offer': offer,
        'student': student,
        'domain': student.domain,
        'offer_url': offer_url,
        'benefits': OFFER_BENEFITS,
        'support_email': support_email,
        'support_phone': support_phone,
        'year': timezone.now().year,
        'COMPANY_NAME': 'BLUE ORIGIN PRIVATE LIMITED',
        'COMPANY_TAGLINE': 'BUILD TODAY, LEAD TOMORROW.',
        'LOGO_URL': f"{base_url}/static/images/korlance_logo.png" if base_url else '/static/images/korlance_logo.png',
    }


def render_payment_offer_email_html(offer, base_url=''):
    """Render official responsive Payment & Offer email HTML."""
    context = build_payment_offer_email_context(offer, base_url=base_url)
    return render_to_string('emails/payment_offer_email.html', context)


def check_offer_send_guard(offer, admin_user_id=None, allow_resend=False):
    """
    Prevent accidental duplicate dispatches and enforce per-minute sending limits.
    Explicit admin Resend requests (`allow_resend=True`) bypass the accidental-double-click cooldown.
    Returns (allowed: bool, reason: str).
    """
    if offer.status == 'paid':
        return False, f"{offer.student.email} is already verified as Paid."

    if not allow_resend and offer.sent_at and offer.status in ('sent', 'opened'):
        elapsed = (timezone.now() - offer.sent_at).total_seconds()
        if elapsed < DUPLICATE_SEND_COOLDOWN_SECONDS:
            wait_s = int(DUPLICATE_SEND_COOLDOWN_SECONDS - elapsed) + 1
            return False, f"Duplicate guard: offer email for {offer.student.email} was just sent ({wait_s}s cooldown remaining)."

    rate_key = f"korlance_payment_offer_rate:{admin_user_id or 'anon'}"
    sent_recent = cache.get(rate_key, 0)
    if sent_recent >= MAX_ADMIN_SENDS_PER_MINUTE:
        return False, "Rate limit reached (60 emails/minute). Please wait a moment before sending more."
    return True, ""


def _record_admin_send_tick(admin_user_id=None):
    rate_key = f"korlance_payment_offer_rate:{admin_user_id or 'anon'}"
    current = cache.get(rate_key, 0)
    cache.set(rate_key, current + 1, timeout=60)


def send_payment_offer_email(
    offer,
    base_url='',
    admin_user_id=None,
    smtp_connection=None,
    http_session=None,
    allow_resend=False,
):
    """
    Validate, guard against duplicates/rate limits, render, and dispatch
    the personalized Payment & Offer email to a single candidate.
    """
    student = offer.student
    subject = f"Korlance Internship Onboarding & Offer Details – {student.full_name} ({student.domain.name})"

    allowed, guard_err = check_offer_send_guard(offer, admin_user_id=admin_user_id, allow_resend=allow_resend)
    if not allowed:
        return False, guard_err

    is_valid, val_err = validate_recipient_email(student.email)
    if not is_valid:
        offer.status = 'failed'
        offer.last_error = f"Wrong Email Address: {val_err}"[:500]
        offer.save(update_fields=['status', 'last_error', 'updated_at'])
        EmailDeliveryLog.objects.create(
            student=student,
            recipient_email=student.email,
            recipient_name=student.full_name,
            email_type='payment_offer',
            subject=subject,
            status='failed',
            error_message=offer.last_error,
        )
        return False, offer.last_error

    # Refresh expiry when sending so the candidate always receives an active window
    if not offer.expires_at or offer.expires_at <= timezone.now():
        offer.expires_at = timezone.now() + timedelta(days=7)

    html_content = render_payment_offer_email_html(offer, base_url=base_url)
    text_content = strip_tags(html_content)
    default_from = os.environ.get('DEFAULT_FROM_EMAIL', 'BLUE ORIGIN Recruitment <blueoriginhr@gmail.com>')
    from_email = SystemSetting.get_value('DEFAULT_FROM_EMAIL', default_from)

    log = EmailDeliveryLog.objects.create(
        student=student,
        recipient_email=student.email,
        recipient_name=student.full_name,
        email_type='payment_offer',
        subject=subject,
        status='pending',
    )

    success, msg = dispatch_email_message(
        subject=subject,
        html_content=html_content,
        text_content=text_content,
        recipient_email=student.email,
        recipient_name=student.full_name,
        from_email=from_email,
        inline_logo=False,
        smtp_connection=smtp_connection,
        http_session=http_session,
    )

    if success:
        log.status = 'sent'
        log.sent_at = timezone.now()
        log.save()
        if offer.status != 'opened':
            offer.status = 'sent'
        offer.sent_at = timezone.now()
        offer.send_count = (offer.send_count or 0) + 1
        offer.last_error = ''
        offer.save(update_fields=['status', 'sent_at', 'send_count', 'last_error', 'expires_at', 'updated_at'])
        _record_admin_send_tick(admin_user_id=admin_user_id)
        return True, f"Payment offer sent to {student.email}."

    tagged = classify_email_error(msg)
    log.status = 'failed'
    log.error_message = tagged[:500]
    log.save()
    offer.status = 'failed'
    offer.last_error = tagged[:500]
    offer.save(update_fields=['status', 'last_error', 'updated_at'])
    return False, tagged


def send_offer_letter_release_email(
    offer,
    letter_ctx,
    pdf_bytes,
    base_url='',
    smtp_connection=None,
    http_session=None,
):
    """
    Dispatch official 6-Month Internship Offer Letter email with attached signed & sealed 3-page PDF,
    log to EmailDeliveryLog, mark PaymentOffer released, and sync OfferLetterRecord.
    """
    student = offer.student
    subject = f"Korlance 6-Month Internship Offer Letter ({student.domain.name}) – {letter_ctx['offer_code']}"

    is_valid, val_err = validate_recipient_email(student.email)
    if not is_valid:
        tagged = f"Wrong Email Address: {val_err}"[:500]
        EmailDeliveryLog.objects.create(
            student=student,
            recipient_email=student.email,
            recipient_name=student.full_name,
            email_type='offer_letter_release',
            subject=subject,
            status='failed',
            error_message=tagged,
        )
        return False, tagged

    base_ctx = build_payment_offer_email_context(offer, base_url=base_url)
    ctx = {
        **base_ctx,
        'letter': letter_ctx,
    }
    html_content = render_to_string('emails/offer_letter_release_email.html', ctx)
    text_content = strip_tags(html_content)
    default_from = os.environ.get('DEFAULT_FROM_EMAIL', 'BLUE ORIGIN Recruitment <blueoriginhr@gmail.com>')
    from_email = SystemSetting.get_value('DEFAULT_FROM_EMAIL', default_from)

    safe_name = ''.join(ch if ch.isalnum() else '_' for ch in student.full_name).strip('_') or 'Candidate'
    pdf_filename = f"BlueOrigin_Offer_Letter_{safe_name}.pdf"

    log = EmailDeliveryLog.objects.create(
        student=student,
        recipient_email=student.email,
        recipient_name=student.full_name,
        email_type='offer_letter_release',
        subject=subject,
        status='pending',
    )

    success, msg = dispatch_email_message(
        subject=subject,
        html_content=html_content,
        text_content=text_content,
        recipient_email=student.email,
        recipient_name=student.full_name,
        from_email=from_email,
        attachment_bytes=pdf_bytes,
        attachment_filename=pdf_filename,
        attachment_mime='application/pdf',
        inline_logo=False,
        smtp_connection=smtp_connection,
        http_session=http_session,
    )

    if success:
        now = timezone.now()
        log.status = 'sent'
        log.sent_at = now
        log.save()
        offer.offer_letter_released = True
        offer.offer_letter_released_at = now
        offer.offer_letter_release_count = (offer.offer_letter_release_count or 0) + 1
        offer.save(update_fields=[
            'offer_letter_released',
            'offer_letter_released_at',
            'offer_letter_release_count',
            'updated_at',
        ])
        from payments.models import sync_offer_letter_record_from_offer
        sync_offer_letter_record_from_offer(offer, letter_ctx, increment_pdf=True)
        return True, f"Offer Letter released & emailed to {student.email}."

    tagged = classify_email_error(msg)
    log.status = 'failed'
    log.error_message = tagged[:500]
    log.save()
    return False, tagged


def verify_razorpay_webhook_signature(raw_body, signature_header, webhook_secret):
    """Constant-time verification of Razorpay `X-Razorpay-Signature` HMAC-SHA256."""
    if not webhook_secret or not signature_header or not raw_body:
        return False
    expected = hmac.new(
        webhook_secret.encode('utf-8'),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature_header.strip())


def sync_offer_from_razorpay_api(offer):
    """
    Query Razorpay Payment Links API from the server using RAZORPAY_KEY_ID & RAZORPAY_KEY_SECRET.
    Only marks an offer as Paid if Razorpay confirms status == 'paid'.
    """
    if offer.status == 'paid':
        return True, "Already verified as Paid via Razorpay."

    key_id = os.environ.get('RAZORPAY_KEY_ID', '').strip() or SystemSetting.get_value('RAZORPAY_KEY_ID', '').strip()
    key_secret = os.environ.get('RAZORPAY_KEY_SECRET', '').strip() or SystemSetting.get_value('RAZORPAY_KEY_SECRET', '').strip()
    if not key_id or not key_secret:
        return False, "Server Razorpay API keys (RAZORPAY_KEY_ID / RAZORPAY_KEY_SECRET) are not configured."

    plink_id = extract_razorpay_plink_id(offer.razorpay_link, offer.razorpay_payment_link_id)
    if not plink_id:
        return False, "No Razorpay Payment Link ID (plink_...) found for this link; status updates automatically once Razorpay webhook arrives."

    try:
        resp = requests.get(
            f"https://api.razorpay.com/v1/payment_links/{plink_id}",
            auth=(key_id, key_secret),
            timeout=10,
        )
        if resp.status_code != 200:
            return False, f"Razorpay API returned HTTP {resp.status_code}."
        data = resp.json()
    except Exception as exc:
        return False, f"Unable to reach Razorpay verification API: {exc}"

    rzp_status = str(data.get('status', '')).lower()
    rzp_currency = str(data.get('currency', 'INR') or 'INR').upper()
    rzp_amount_paid = data.get('amount_paid') if data.get('amount_paid') is not None else data.get('amount')
    expected_paise = int((offer.discounted_price * Decimal('100')).quantize(Decimal('1')))
    if rzp_status == 'paid':
        if rzp_currency != 'INR':
            return False, f"Razorpay currency mismatch ({rzp_currency}); expected INR."
        if rzp_amount_paid is not None and int(rzp_amount_paid) < expected_paise:
            return False, f"Razorpay paid amount ({int(rzp_amount_paid)/100:.2f}) is less than offer fee ({offer.discounted_price})."
        payments_list = data.get('payments') or []
        payment_id = payments_list[0].get('payment_id', '') if payments_list and isinstance(payments_list[0], dict) else ''
        offer.mark_paid_from_razorpay(
            payment_id=payment_id,
            payment_link_id=plink_id,
            payload=data,
        )
        return True, f"Verified Paid via Razorpay API ({plink_id})."

    return False, f"Razorpay reports current link status as '{rzp_status or 'unpaid'}' (not paid yet)."
