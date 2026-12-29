"""
Public views and APIs for KORLANCE World-Labs-Inspired 3D Homepage,
Dynamic Course/Domain Pages, Internship Lead Form, and Course Enrollment + Razorpay.
"""

import json
import os
import re
from decimal import Decimal
from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from core.models import SystemSetting
from core.security import (
    build_safe_base_url,
    extract_client_ip,
    is_rate_limited,
    record_rate_hit,
    validate_and_optimize_payment_screenshot,
)
from domains.models import Domain
from payments.domain_tools import get_domain_tools_bundle
from payments.models import PaymentOffer
from payments.upi_service import (
    allocate_unique_upi_amount,
    build_upi_app_links_for_amount,
    generate_upi_qr_data_uri,
    get_merchant_upi_id,
    is_merchant_upi_enabled,
    send_admin_utr_submitted_alert,
    validate_upi_utr,
    verify_upi_payments_via_gmail,
)
from payments.views import _grouped_partner_marquee_items
from portal.models import Course, CourseEnrollment, InternshipLead
from portal.receipts import build_receipt_context, generate_transaction_receipt_pdf
from portal.services import (
    create_razorpay_order_for_enrollment,
    get_razorpay_credentials,
    send_enrollment_confirmation_email,
    verify_razorpay_payment_signature,
)
from portal.sheets import append_lead_to_google_sheet


def _parse_payload(request):
    """Parse JSON body if sent as application/json, otherwise return POST dict."""
    content_type = request.META.get('CONTENT_TYPE', '')
    if 'application/json' in content_type:
        try:
            data = json.loads(request.body.decode('utf-8') or '{}')
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}
    return request.POST


def _client_ip(request):
    return extract_client_ip(request) or ''


def _approval_logo_slots():
    """
    Returns strictly the two logo slots for the Homepage 'Verified' section.
    Automatically prefers uploaded .png files over crisp bundled vector .svg emblems.
    Zero repeated approval text elsewhere on the platform.
    """
    static_root = settings.STATICFILES_DIRS[0]
    slots = []
    for base_name, placeholder in [
        ('aicte_logo', '[AICTE_LOGO_PLACEHOLDER]'),
        ('vtu_logo', '[VTU_LOGO_PLACEHOLDER]'),
    ]:
        png_path = os.path.join(static_root, 'img', f'{base_name}.png')
        svg_path = os.path.join(static_root, 'img', f'{base_name}.svg')
        if os.path.exists(png_path):
            has_file = True
            static_path = f'/static/img/{base_name}.png'
        elif os.path.exists(svg_path):
            has_file = True
            static_path = f'/static/img/{base_name}.svg'
        else:
            has_file = False
            static_path = ''
        slots.append({
            'has_file': has_file,
            'static_path': static_path,
            'placeholder_label': placeholder,
        })
    return slots


def _hero_video_exists():
    static_root = settings.STATICFILES_DIRS[0]
    return os.path.exists(os.path.join(static_root, 'video', 'korlance_vision.mp4'))


def home_view(request):
    """
    Continuous World-Labs-style 3D Blue Origin Homepage replacing legacy '/register/'.
    Displays Hero animated vision film, all 23 active domain courses (no price on cards),
    32 real tied-up partner company logos scrolling L->R, and the 10-field Internship Form.
    """
    courses = list(
        Course.objects.filter(is_active=True)
        .select_related('domain')
        .defer('syllabus_json', 'usp_json', 'deliverables_json', 'reviews_json')
        .order_by('display_order', 'title')
    )
    domains = list(Domain.objects.filter(is_active=True).exclude(slug='general-aptitude').order_by('name'))
    partners, _ = _grouped_partner_marquee_items()

    about_counters = [
        {'value': '3,450+', 'label': 'Students Mentored & Assessed'},
        {'value': '1,020+', 'label': 'Course Enrolled & Internship Students'},
        {'value': f'{len(partners)}+', 'label': 'Tied-Up Partner Companies'},
        {'value': f'{len(domains)}', 'label': 'Active Specialized Domains'},
    ]

    testimonials = [
        {
            'name': 'Ananya Deshmukh',
            'role': 'AI & ML Intern (3 Months) -> Placed at Tech Startup',
            'quote': 'My 3-month internship sprint took me from classroom notebooks to shipping an actual production FastAPI inference service reviewed weekly by senior engineers.',
            'rating': 5,
        },
        {
            'name': 'Karthikeya Reddy',
            'role': 'Full Stack Engineering Intern (2 Months)',
            'quote': 'Blue Origin internship reviews were practical and blunt—Git workflows, schema design, and live deployments made technical rounds effortless.',
            'rating': 5,
        },
        {
            'name': 'Priya Nair',
            'role': 'Robotics & Automation Intern (3 Months)',
            'quote': 'Having real hardware control deliverables and verified performance reports gave recruiters tangible proof of what I built during the internship.',
            'rating': 5,
        },
        {
            'name': 'Rohan Kulkarni',
            'role': 'Cybersecurity Intern (6 Months)',
            'quote': 'From threat-modeling labs to complete VAPT documentation, the mentorship pipeline prepared me straight for enterprise security audits.',
            'rating': 5,
        },
    ]

    faqs = [
        {
            'q': 'How does the Learn -> Intern -> Get Placed pathway progress?',
            'a': 'Students begin with guided engineering foundations, transition into live mentored project sprints during their internship window, and graduate with verified portfolio deliverables.',
        },
        {
            'q': 'How do I select a domain before applying?',
            'a': 'Explore our 6 featured flagship domains on the homepage or open All Domains to compare all 23 technical and management specializations.',
        },
        {
            'q': 'How is course enrollment checkout verified?',
            'a': 'Course checkout is powered by Razorpay (UPI, Cards, and Netbanking) with strict server-side HMAC-SHA256 signature verification. Payment card details are never stored on Blue Origin servers.',
        },
        {
            'q': 'What happens immediately after submitting the Internship Form?',
            'a': 'Your application is saved directly to our admissions database and synced in real time to our Google Sheet lead tracker with status and timestamp.',
        },
    ]

    featured_courses = courses[:6]

    context = {
        'courses': courses,
        'featured_courses': featured_courses,
        'domains': domains,
        'approval_slots': _approval_logo_slots(),
        'partners': partners,
        'has_hero_video': _hero_video_exists(),
        'about_counters': about_counters,
        'testimonials': testimonials,
        'faqs': faqs,
    }
    return render(request, 'portal/home.html', context)


def all_domains_view(request):
    """Dedicated showcase displaying all active specialization domains & tracks with live filtering."""
    courses = list(
        Course.objects.filter(is_active=True)
        .select_related('domain')
        .defer('syllabus_json', 'usp_json', 'deliverables_json', 'reviews_json')
        .order_by('display_order', 'title')
    )
    return render(
        request,
        'portal/all_domains.html',
        {
            'courses': courses,
            'has_hero_video': _hero_video_exists(),
        },
    )


def course_detail_view(request, course_slug):
    """
    Dynamic Course / Domain Page featuring themed 3D hero geometry,
    week-by-week syllabus timeline, USP cards, student reviews, editable deliverables,
    and a sticky Enroll CTA (zero pricing shown until Checkout).
    """
    course = get_object_or_404(Course.objects.select_related('domain'), slug=course_slug, is_active=True)
    other_courses = list(
        Course.objects.filter(is_active=True).exclude(id=course.id).order_by('display_order', 'id')[:4]
    )
    context = {
        'course': course,
        'syllabus': course.syllabus_json or [],
        'usps': course.usp_json or [],
        'deliverables': course.deliverables_json or [],
        'reviews': course.reviews_json or [],
        'other_courses': other_courses,
    }
    return render(request, 'portal/course_detail.html', context)


@require_POST
def submit_internship_lead_api(request):
    """
    AJAX endpoint for Homepage Internship Application Form.
    Validates fields + honeypot spam protection + rate limiting, saves to DB, and appends to Google Sheets.
    """
    client_ip = extract_client_ip(request) or 'anon'
    if is_rate_limited('lead_apply', client_ip, limit=12):
        return JsonResponse(
            {'ok': False, 'message': 'Too many submissions received. Please wait a few minutes before trying again.'},
            status=429,
        )
    record_rate_hit('lead_apply', client_ip, window_seconds=600)

    data = _parse_payload(request)

    # Honeypot spam check: silently succeed for bots without storing data
    if (data.get('website_url') or data.get('company_fax') or '').strip():
        return JsonResponse({'ok': True, 'message': 'Application received.', 'sheet_synced': False})

    name = (data.get('full_name') or data.get('name') or '').strip()[:255]
    email = (data.get('email') or '').strip().lower()[:254]
    raw_phone = (data.get('phone') or '').strip()[:25]
    digits = re.sub(r'\D', '', raw_phone)
    phone = digits[-10:] if len(digits) >= 10 else raw_phone[:20]
    college = (data.get('college_name') or data.get('college') or '').strip()[:255]
    branch = (data.get('branch') or '').strip()[:150]
    year = (data.get('year_of_study') or data.get('year') or '').strip()[:50]
    usn = (data.get('usn') or '').strip().upper()[:80]
    preferred_domain = (data.get('preferred_domain') or '').strip()[:200]
    duration = (data.get('internship_duration') or data.get('duration') or '').strip()[:80]
    message = (data.get('message') or '').strip()[:2000]

    errors = {}
    if len(name) < 2:
        errors['full_name'] = 'Please enter your full name.'
    if not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', email):
        errors['email'] = 'Please enter a valid email address.'
    if len(digits) < 10:
        errors['phone'] = 'Please enter a valid 10-digit phone number.'
    if not college:
        errors['college_name'] = 'College name is required.'
    if not branch:
        errors['branch'] = 'Branch / Department is required.'
    if not year:
        errors['year_of_study'] = 'Year of study is required.'
    if not preferred_domain:
        errors['preferred_domain'] = 'Please select a preferred domain.'

    if errors:
        return JsonResponse(
            {
                'ok': False,
                'errors': errors,
                'message': next(iter(errors.values())),
            },
            status=400,
        )

    lead = InternshipLead.objects.create(
        name=name,
        email=email,
        phone=phone,
        college=college,
        branch=branch,
        year=year,
        usn=usn,
        preferred_domain=preferred_domain,
        duration=duration,
        message=message,
        lead_status='new',
        ip_address=extract_client_ip(request),
    )

    sheet_synced, sheet_note = append_lead_to_google_sheet(lead)
    lead.sheet_synced = bool(sheet_synced)
    lead.sheet_sync_note = (sheet_note or '')[:300]
    lead.save(update_fields=['sheet_synced', 'sheet_sync_note', 'updated_at'])

    return JsonResponse(
        {
            'ok': True,
            'lead_id': lead.id,
            'sheet_synced': sheet_synced,
            'sheet_note': sheet_note,
            'message': (
                f'Application submitted for {lead.preferred_domain} ({lead.duration})! '
                'Our Blue Origin admissions advisor will contact you shortly.'
            ),
        }
    )


def course_enroll_view(request, course_slug=None):
    """
    Interactive Course Enrollment + Razorpay Checkout page (UPI, Cards, Netbanking).
    Price appears strictly here at the checkout step, never on listing cards.
    """
    courses = list(
        Course.objects.filter(is_active=True)
        .select_related('domain')
        .defer('syllabus_json', 'usp_json', 'deliverables_json', 'reviews_json')
        .order_by('display_order', 'id')
    )
    slug = course_slug or (request.GET.get('course') or '').strip()
    selected_course = None
    if slug:
        selected_course = next((c for c in courses if c.slug == slug), None)
    if not selected_course and courses:
        selected_course = courses[0]

    rzp_key_id, _ = get_razorpay_credentials()
    course_tools_map = {
        str(c.id): get_domain_tools_bundle(c.domain if c.domain else c.slug)
        for c in courses
    }
    course_tools_list = [
        {"course_id": str(c.id), **bundle}
        for c, bundle in (
            (c, course_tools_map[str(c.id)]) for c in courses
        )
    ]
    selected_tools = course_tools_map.get(str(selected_course.id), get_domain_tools_bundle(None)) if selected_course else get_domain_tools_bundle(None)
    support_email = SystemSetting.get_value(
        'PAYMENT_SUPPORT_EMAIL',
        os.environ.get('ADMIN_DEFAULT_EMAIL', 'blueoriginhr@gmail.com'),
    )
    return render(
        request,
        'portal/course_enroll.html',
        {
            'courses': courses,
            'selected_course': selected_course,
            'razorpay_key_id': rzp_key_id,
            'has_razorpay_api': bool(rzp_key_id and get_razorpay_credentials()[1]),
            'course_tools_list': course_tools_list,
            'selected_tools': selected_tools,
            'support_email': support_email,
        },
    )


@require_POST
def create_enrollment_order_api(request):
    """
    Validates enrollment form and creates a Razorpay Order server-side.
    Never exposes key_secret or trusts client pricing.
    """
    client_ip = extract_client_ip(request) or 'anon'
    if is_rate_limited('enroll_order', client_ip, limit=12):
        return JsonResponse(
            {'ok': False, 'message': 'Too many checkout attempts. Please wait a few minutes and try again.'},
            status=429,
        )
    record_rate_hit('enroll_order', client_ip, window_seconds=600)

    data = _parse_payload(request)
    course_id = data.get('course_id')
    course = get_object_or_404(Course, id=course_id, is_active=True)

    name = (data.get('full_name') or data.get('name') or '').strip()[:255]
    email = (data.get('email') or '').strip().lower()[:254]
    raw_phone = (data.get('phone') or '').strip()[:25]
    digits = re.sub(r'\D', '', raw_phone)
    phone = digits[-10:] if len(digits) >= 10 else raw_phone[:20]
    college = (data.get('college_name') or data.get('college') or '').strip()[:255]
    branch = (data.get('branch') or '').strip()[:150]
    year = (data.get('year_of_study') or data.get('year') or '').strip()[:50]
    usn = (data.get('usn') or '').strip().upper()[:80]

    if len(name) < 2:
        return JsonResponse({'ok': False, 'message': 'Full Name is required.'}, status=400)
    if not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', email):
        return JsonResponse({'ok': False, 'message': 'Please enter a valid email address.'}, status=400)
    if len(digits) < 10:
        return JsonResponse({'ok': False, 'message': 'Please enter a valid 10-digit mobile number.'}, status=400)
    if not college:
        return JsonResponse({'ok': False, 'message': 'College / University name is required.'}, status=400)

    enrollment = CourseEnrollment.objects.create(
        course=course,
        name=name,
        email=email,
        phone=phone,
        college=college,
        branch=branch,
        year=year,
        usn=usn,
        amount=course.price,
        currency='INR',
        status='pending',
        razorpay_order_id='ENROLL_FUTURE_PAY',
        razorpay_raw_payload={'payment_method': 'future_payment'},
    )
    enrollment.razorpay_order_id = f"ENROLL_REQ:{enrollment.id}"
    enrollment.save(update_fields=['razorpay_order_id', 'updated_at'])

    return JsonResponse({
        'ok': True,
        'mode': 'future_payment',
        'enrollment_token': enrollment.enrollment_token,
        'course_title': course.title,
        'message': (
            f"Thank you, {enrollment.name}! Your enrollment request for {course.title} has been saved. "
            "We will accept online payments on this page in the future — meanwhile, our team will send your "
            "official offer & payment link directly via email."
        ),
    })


@require_POST
def verify_enrollment_payment_api(request):
    """
    Server-side Razorpay signature verification for course checkout.
    Marks CourseEnrollment as paid ONLY after HMAC-SHA256 verification and dispatches confirmation email.
    """
    data = _parse_payload(request)
    token = (data.get('enrollment_token') or '').strip()
    order_id = (data.get('razorpay_order_id') or '').strip()
    payment_id = (data.get('razorpay_payment_id') or '').strip()
    signature = (data.get('razorpay_signature') or '').strip()

    if not all([token, order_id, payment_id, signature]):
        return JsonResponse({'ok': False, 'message': 'Incomplete Razorpay verification parameters.'}, status=400)

    enrollment = get_object_or_404(CourseEnrollment, enrollment_token=token, razorpay_order_id=order_id)

    if enrollment.status == 'paid':
        return JsonResponse(
            {
                'ok': True,
                'payment_id': enrollment.razorpay_payment_id,
                'order_id': enrollment.razorpay_order_id,
                'enrollment_token': enrollment.enrollment_token,
                'email_sent': enrollment.confirmation_sent,
                'message': 'Enrollment already verified and confirmed.',
            }
        )

    if not verify_razorpay_payment_signature(order_id, payment_id, signature):
        return JsonResponse({'ok': False, 'message': 'Razorpay signature verification failed.'}, status=403)

    enrollment.mark_paid(payment_id=payment_id, signature=signature, payload=data)
    base_url = build_safe_base_url(request)
    email_ok, _ = send_enrollment_confirmation_email(enrollment, base_url=base_url)

    return JsonResponse(
        {
            'ok': True,
            'payment_id': enrollment.razorpay_payment_id,
            'order_id': enrollment.razorpay_order_id,
            'enrollment_token': enrollment.enrollment_token,
            'receipt_url': f"/receipt/course/{enrollment.enrollment_token}/",
            'receipt_pdf_url': f"/receipt/course/{enrollment.enrollment_token}/?format=pdf",
            'email_sent': email_ok,
            'message': f'Enrollment confirmed for {enrollment.course.title}! Payment ID: {enrollment.razorpay_payment_id}',
        }
    )


@never_cache
def course_upi_checkout_view(request, enrollment_token):
    """
    Direct homepage course checkout is paused for future payments; redirect safely back to /enroll/.
    (Admin Send Payment Link -> /offer/<token>/ -> /offer/<token>/upi/ remains active as usual.)
    """
    return redirect('portal:enroll')


def course_upi_status_view(request, enrollment_token):
    """
    JSON polling & instant 12-digit UTR verification endpoint for Course Enrollment UPI checkout.
    GET: throttled (3s) Gmail IMAP check.
    POST: validates UTR, runs immediate Gmail IMAP check, and alerts Admin for 1-tap approval.
    """
    enrollment = get_object_or_404(CourseEnrollment.objects.select_related('course'), enrollment_token=enrollment_token)
    from django.core.cache import cache as _dj_cache

    utr_submitted = ''
    screenshot_uploaded_url = ''
    if request.method == 'POST' and enrollment.status != 'paid':
        attempt_key = f"korlance_enroll_utr_attempts:{enrollment.id}"
        attempts = int(_dj_cache.get(attempt_key, 0) or 0)
        if attempts >= 5:
            return JsonResponse({
                'paid': False,
                'ok': False,
                'error': 'Too many UTR attempts. Please wait 15 minutes or contact support with your payment screenshot.',
            }, status=429)

        raw_utr = request.POST.get('upi_utr', '')
        if not raw_utr and request.body and 'multipart/form-data' not in (request.META.get('CONTENT_TYPE') or ''):
            try:
                body_json = json.loads(request.body.decode('utf-8'))
                raw_utr = body_json.get('upi_utr', '')
            except Exception:
                raw_utr = ''

        ok_utr, clean_utr, utr_err = validate_upi_utr(raw_utr, enrollment=enrollment)
        if not ok_utr:
            _dj_cache.set(attempt_key, attempts + 1, timeout=900)
            return JsonResponse({'paid': False, 'ok': False, 'error': utr_err}, status=400)

        uploaded_shot = request.FILES.get('upi_screenshot')
        if uploaded_shot:
            ok_img, opt_file, img_err = validate_and_optimize_payment_screenshot(
                uploaded_shot,
                prefix=f"enroll_{enrollment.id}",
            )
            if not ok_img:
                return JsonResponse({'paid': False, 'ok': False, 'error': img_err}, status=400)
            if enrollment.upi_screenshot:
                try:
                    enrollment.upi_screenshot.delete(save=False)
                except Exception:
                    pass
            enrollment.upi_screenshot.save(opt_file.name, opt_file, save=False)

        _dj_cache.set(attempt_key, attempts + 1, timeout=900)
        utr_submitted = clean_utr
        raw_payload = dict(enrollment.razorpay_raw_payload or {})
        raw_payload['pending_utr'] = utr_submitted
        if enrollment.upi_screenshot:
            try:
                screenshot_uploaded_url = enrollment.upi_screenshot.url
                raw_payload['pending_screenshot_url'] = screenshot_uploaded_url
            except Exception:
                screenshot_uploaded_url = ''
        enrollment.razorpay_raw_payload = raw_payload
        update_cols = ['razorpay_raw_payload', 'updated_at']
        if uploaded_shot:
            update_cols.append('upi_screenshot')
        enrollment.save(update_fields=update_cols)

    checked = False
    msg = ''
    rejected_utr = None
    if enrollment.status != 'paid':
        throttle = 0 if request.method == 'POST' else 3
        checked, _, msg = verify_upi_payments_via_gmail(throttle_seconds=throttle)
        enrollment.refresh_from_db()
        if request.method == 'POST' and enrollment.status != 'paid' and len(utr_submitted) == 12:
            _dj_cache.delete(f"korlance_enroll_upi_rejected:{enrollment.id}")
            try:
                send_admin_utr_submitted_alert(
                    utr=utr_submitted,
                    base_url=build_safe_base_url(request),
                    enrollment=enrollment,
                    screenshot_url=screenshot_uploaded_url,
                )
            except Exception:
                pass
        else:
            rejected_utr = _dj_cache.get(f"korlance_enroll_upi_rejected:{enrollment.id}")

    from payments.whatsapp_service import build_whatsapp_payment_share_url, format_whatsapp_display

    pending_utr = ((enrollment.razorpay_raw_payload or {}).get('pending_utr') or '')
    base_url = build_safe_base_url(request).rstrip('/')
    shot_rel = enrollment.upi_screenshot.url if enrollment.upi_screenshot else ''
    shot_abs = f"{base_url}{shot_rel}" if (base_url and shot_rel.startswith('/')) else shot_rel
    wa_url = build_whatsapp_payment_share_url(
        payer_name=enrollment.name,
        program=enrollment.course.title,
        amount=Decimal(str(enrollment.amount)).quantize(Decimal('0.01')),
        utr=pending_utr,
        screenshot_abs_url=shot_abs,
    )
    return JsonResponse({
        'paid': (enrollment.status == 'paid'),
        'rejected': bool(rejected_utr) and enrollment.status != 'paid',
        'rejected_utr': rejected_utr or '',
        'checked': checked,
        'status': enrollment.status,
        'upi_utr': enrollment.razorpay_payment_id or pending_utr,
        'screenshot_url': shot_rel,
        'whatsapp_share_url': wa_url,
        'whatsapp_display': format_whatsapp_display(),
        'message': msg,
        'redirect_url': f"/receipt/course/{enrollment.enrollment_token}/",
        'receipt_pdf_url': f"/receipt/course/{enrollment.enrollment_token}/?format=pdf",
    })


def course_receipt_view(request, enrollment_token):
    """Official HTML & downloadable PDF Receipt for Course Enrollment transactions."""
    enrollment = get_object_or_404(CourseEnrollment.objects.select_related('course'), enrollment_token=enrollment_token)
    ctx = build_receipt_context('course', enrollment)
    if request.GET.get('format') == 'pdf':
        if enrollment.status != 'paid':
            return HttpResponse('Official PDF receipt is only issued for verified Paid transactions.', status=403)
        pdf_bytes = generate_transaction_receipt_pdf(ctx)
        resp = HttpResponse(pdf_bytes, content_type='application/pdf')
        resp['Content-Disposition'] = f'attachment; filename="BlueOrigin_Receipt_{ctx["receipt_no"]}.pdf"'
        return resp
    return render(request, 'portal/receipt.html', {'receipt': ctx})


def offer_receipt_view(request, offer_token):
    """Official HTML & downloadable PDF Receipt for Candidate Offer payment transactions."""
    offer = get_object_or_404(PaymentOffer.objects.select_related('student', 'student__domain'), offer_token=offer_token)
    ctx = build_receipt_context('offer', offer)
    if request.GET.get('format') == 'pdf':
        if offer.status != 'paid':
            return HttpResponse('Official PDF receipt is only issued for verified Paid transactions.', status=403)
        pdf_bytes = generate_transaction_receipt_pdf(ctx)
        resp = HttpResponse(pdf_bytes, content_type='application/pdf')
        resp['Content-Disposition'] = f'attachment; filename="BlueOrigin_Receipt_{ctx["receipt_no"]}.pdf"'
        return resp
    return render(request, 'portal/receipt.html', {'receipt': ctx})


def domains_api_view(request):
    """Public read-only API listing all active career domains (no sensitive data)."""
    domains = list(
        Domain.objects.filter(is_active=True)
        .order_by('name')
        .values('id', 'name', 'slug', 'description')
    )
    return JsonResponse({'ok': True, 'count': len(domains), 'domains': domains})


def reviews_list_api_view(request):
    """Public read-only API returning approved student reviews and aggregate rating."""
    from django.db.models import Avg
    from portal.models import StudentReview

    qs = StudentReview.objects.filter(is_approved=True).order_by('-created_at')
    avg_val = qs.aggregate(avg=Avg('rating'))['avg']
    avg_rating = round(float(avg_val), 1) if avg_val is not None else 0.0
    reviews = [
        {
            'id': r.id,
            'name': r.name,
            'role': r.role,
            'domain': r.domain_name,
            'rating': r.rating,
            'quote': r.quote,
            'created_at': r.created_at.isoformat(),
        }
        for r in qs[:60]
    ]
    return JsonResponse({
        'ok': True,
        'count': qs.count(),
        'average_rating': avg_rating,
        'reviews': reviews,
    })


@require_POST
def reviews_submit_api_view(request):
    """
    Rate-limited public review submission endpoint with server-side auto-moderation.
    Blocks profanity, spam URLs, misleading claims, and gibberish automatically.
    """
    from core.security import moderate_student_review
    from portal.models import ReviewModerationLog, StudentReview

    ip = _client_ip(request) or 'anon'
    if is_rate_limited('review_submit', ip, limit=5):
        return JsonResponse(
            {'ok': False, 'error': 'Too many review submissions. Please try again in a few minutes.'},
            status=429,
        )
    record_rate_hit('review_submit', ip, window_seconds=600)

    data = _parse_payload(request)
    name = (data.get('name') or '').strip()[:120]
    role = (data.get('role') or 'Student Learner').strip()[:160]
    domain_name = (data.get('domain') or data.get('track') or '').strip()[:200]
    quote = (data.get('quote') or '').strip()

    try:
        rating = int(data.get('rating', 5))
    except (TypeError, ValueError):
        rating = 5
    rating = max(1, min(5, rating))

    allowed, severity, reason, flagged_terms = moderate_student_review(name, quote)
    if not allowed:
        ReviewModerationLog.objects.create(
            author_name=name or 'Anonymous',
            severity=severity or 'spam',
            reason=reason,
            flagged_terms=', '.join(flagged_terms)[:300],
            excerpt=quote[:240],
            ip_address=_client_ip(request),
        )
        return JsonResponse(
            {'ok': False, 'moderated': True, 'severity': severity, 'error': reason},
            status=400,
        )

    review = StudentReview.objects.create(
        name=name,
        role=role or 'Student Learner',
        domain_name=domain_name,
        rating=rating,
        quote=quote,
        is_approved=True,
        ip_address=_client_ip(request),
    )
    return JsonResponse(
        {
            'ok': True,
            'message': 'Review passed moderation and is now published.',
            'review': {
                'id': review.id,
                'name': review.name,
                'role': review.role,
                'domain': review.domain_name,
                'rating': review.rating,
                'quote': review.quote,
                'created_at': review.created_at.isoformat(),
            },
        },
        status=201,
    )


def reviews_moderation_log_api_view(request):
    """Admin-only endpoint for monitoring automatically blocked/removed reviews."""
    from portal.models import ReviewModerationLog

    if not (request.user.is_authenticated and request.user.is_staff):
        return JsonResponse({'ok': False, 'error': 'Administrator authentication required.'}, status=403)

    logs = [
        {
            'id': log.id,
            'author_name': log.author_name,
            'severity': log.severity,
            'reason': log.reason,
            'flagged_terms': log.flagged_terms,
            'excerpt': log.excerpt,
            'created_at': log.created_at.isoformat(),
        }
        for log in ReviewModerationLog.objects.all()[:50]
    ]
    return JsonResponse({'ok': True, 'count': len(logs), 'logs': logs})
