"""
Admin Views for Internship Leads, Course Enrollments, Payments, Analytics, and CSV/Excel Exports.
"""

import csv
import io
import os
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from core.models import SystemSetting
from core.security import build_safe_base_url, safe_redirect_target, sanitize_spreadsheet_cell
from payments.models import PaymentOffer
from payments.services import validate_razorpay_url
from payments.upi_service import send_admin_enrollment_upi_verified_alert, validate_upi_utr
from portal.services import send_enrollment_confirmation_email
from portal.link_monitor import get_all_payment_alert_recipients, maybe_run_daily_link_check, verify_all_payment_links_and_notify
from portal.models import Course, CourseEnrollment, InternshipLead, PaymentLinkHealthLog


def is_admin(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)


def _is_ajax(request):
    return (
        request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        or 'application/json' in request.META.get('HTTP_ACCEPT', '')
    )


def _filter_leads(request):
    qs = InternshipLead.objects.all()
    q = (request.GET.get('q') or '').strip()
    status = (request.GET.get('status') or '').strip()
    domain = (request.GET.get('domain') or '').strip()
    sort = (request.GET.get('sort') or 'newest').strip()

    if q:
        qs = qs.filter(
            Q(name__icontains=q)
            | Q(email__icontains=q)
            | Q(phone__icontains=q)
            | Q(college__icontains=q)
            | Q(usn__icontains=q)
            | Q(preferred_domain__icontains=q)
        )
    if status:
        qs = qs.filter(lead_status=status)
    if domain:
        qs = qs.filter(preferred_domain__icontains=domain)

    sort_map = {
        'newest': '-created_at',
        'oldest': 'created_at',
        'name': 'name',
        'status': 'lead_status',
    }
    qs = qs.order_by(sort_map.get(sort, '-created_at'))
    return qs


def _filter_enrollments(request, paid_only=False):
    qs = CourseEnrollment.objects.select_related('course').all()
    if paid_only:
        qs = qs.filter(status='paid')
    q = (request.GET.get('q') or '').strip()
    status = (request.GET.get('status') or '').strip()
    course_slug = (request.GET.get('course') or '').strip()
    sort = (request.GET.get('sort') or 'newest').strip()

    if q:
        qs = qs.filter(
            Q(name__icontains=q)
            | Q(email__icontains=q)
            | Q(phone__icontains=q)
            | Q(college__icontains=q)
            | Q(usn__icontains=q)
            | Q(razorpay_order_id__icontains=q)
            | Q(razorpay_payment_id__icontains=q)
            | Q(course__title__icontains=q)
        )
    if status and not paid_only:
        qs = qs.filter(status=status)
    if course_slug:
        qs = qs.filter(course__slug=course_slug)

    sort_map = {
        'newest': '-created_at',
        'oldest': 'created_at',
        'amount_desc': '-amount',
        'amount_asc': 'amount',
        'name': 'name',
    }
    qs = qs.order_by(sort_map.get(sort, '-created_at'))
    return qs


@user_passes_test(is_admin, login_url='admin_dashboard:login')
def admin_leads_enrollments_view(request):
    """
    Consolidated Admin Console for Internship Leads, Course Enrollments, and Payments
    with search, filters, sorting, pagination, live status updates, Chart.js stats, and CSV/Excel exports.
    """
    active_tab = request.GET.get('tab', 'leads').strip()
    if active_tab not in ('leads', 'enrollments', 'payments'):
        active_tab = 'leads'

    leads_qs = _filter_leads(request)
    enrollments_qs = _filter_enrollments(request, paid_only=False)
    payments_qs = _filter_enrollments(request, paid_only=True)
    if not payments_qs.exists():
        payments_qs = enrollments_qs

    page_num = request.GET.get('page', 1)
    leads_page = Paginator(leads_qs, 15).get_page(page_num if active_tab == 'leads' else 1)
    enrollments_page = Paginator(enrollments_qs, 15).get_page(page_num if active_tab == 'enrollments' else 1)
    payments_page = Paginator(payments_qs, 15).get_page(page_num if active_tab == 'payments' else 1)

    total_leads = InternshipLead.objects.count()
    new_leads = InternshipLead.objects.filter(lead_status='new').count()
    sheet_synced_leads = InternshipLead.objects.filter(sheet_synced=True).count()
    total_enrollments = CourseEnrollment.objects.count()
    paid_enrollments = CourseEnrollment.objects.filter(status='paid').count()
    course_revenue = float(
        CourseEnrollment.objects.filter(status='paid').aggregate(s=Sum('amount'))['s'] or 0
    )
    offer_revenue = float(
        PaymentOffer.objects.filter(status='paid').aggregate(s=Sum('discounted_price'))['s'] or 0
    )
    total_revenue = round(course_revenue + offer_revenue, 2)

    lead_domain_counts = defaultdict(int)
    for item in InternshipLead.objects.values_list('preferred_domain', flat=True):
        lead_domain_counts[item or 'Other'] += 1

    course_rev_map = defaultdict(float)
    for enr in CourseEnrollment.objects.filter(status='paid').select_related('course'):
        course_rev_map[enr.course.title] += float(enr.amount or 0)
    if not course_rev_map:
        for c in Course.objects.filter(is_active=True).order_by('display_order')[:6]:
            course_rev_map[c.title] = 0.0

    context = {
        'active_tab': active_tab,
        'q': (request.GET.get('q') or '').strip(),
        'status_filter': (request.GET.get('status') or '').strip(),
        'domain_filter': (request.GET.get('domain') or '').strip(),
        'course_filter': (request.GET.get('course') or '').strip(),
        'sort': (request.GET.get('sort') or 'newest').strip(),
        'leads_page': leads_page,
        'enrollments_page': enrollments_page,
        'payments_page': payments_page,
        'courses': Course.objects.filter(is_active=True).order_by('display_order', 'id'),
        'lead_domains': sorted({d for d in InternshipLead.objects.values_list('preferred_domain', flat=True) if d}),
        'total_leads': total_leads,
        'new_leads': new_leads,
        'sheet_synced_leads': sheet_synced_leads,
        'total_enrollments': total_enrollments,
        'paid_enrollments': paid_enrollments,
        'course_revenue': round(course_revenue, 2),
        'offer_revenue': round(offer_revenue, 2),
        'total_revenue': total_revenue,
        'lead_domain_labels': list(lead_domain_counts.keys())[:8] or ['No Leads Yet'],
        'lead_domain_values': list(lead_domain_counts.values())[:8] or [0],
        'course_rev_labels': list(course_rev_map.keys())[:8],
        'course_rev_values': [round(v, 2) for v in course_rev_map.values()][:8],
        'lead_status_choices': InternshipLead.LEAD_STATUS_CHOICES,
        'payment_status_choices': CourseEnrollment.STATUS_CHOICES,
    }
    return render(request, 'admin_portal/leads_enrollments.html', context)


@user_passes_test(is_admin, login_url='admin_dashboard:login')
@require_POST
def admin_lead_status_update_view(request, lead_id):
    lead = get_object_or_404(InternshipLead, id=lead_id)
    new_status = (request.POST.get('lead_status') or '').strip()
    valid = dict(InternshipLead.LEAD_STATUS_CHOICES)
    if new_status not in valid:
        if _is_ajax(request):
            return JsonResponse({'ok': False, 'message': 'Invalid lead status selected.'}, status=400)
        return redirect('admin_dashboard:leads_enrollments')

    lead.lead_status = new_status
    lead.save(update_fields=['lead_status', 'updated_at'])

    if _is_ajax(request):
        return JsonResponse(
            {
                'ok': True,
                'lead_id': lead.id,
                'lead_status': lead.lead_status,
                'message': f"Updated {lead.name}'s lead status to {valid[new_status]}.",
            }
        )
    return redirect(safe_redirect_target(request, request.META.get('HTTP_REFERER'), reverse('admin_dashboard:leads_enrollments')))


@user_passes_test(is_admin, login_url='admin_dashboard:login')
@require_POST
def admin_enrollment_upi_action_view(request, enrollment_id):
    """Approve or reject a submitted CourseEnrollment UPI UTR + Screenshot directly from Admin."""
    from django.core.cache import cache as _dj_cache

    enr = get_object_or_404(CourseEnrollment.objects.select_related('course'), id=enrollment_id)
    decision = (request.POST.get('decision') or '').strip()
    pending_utr = ((enr.razorpay_raw_payload or {}).get('pending_utr') or '').strip()

    if enr.status == 'paid':
        messages.info(request, f"{enr.name} is already marked Paid ({enr.razorpay_payment_id}).")
    elif decision == 'approve':
        if pending_utr:
            ok_utr, _, utr_err = validate_upi_utr(pending_utr, enrollment=enr)
            if not ok_utr:
                messages.warning(request, f"{enr.name}: {utr_err}")
                return redirect(safe_redirect_target(request, request.META.get('HTTP_REFERER'), f"{reverse('admin_dashboard:leads_enrollments')}?tab=enrollments"))
        _dj_cache.delete(f"korlance_enroll_upi_rejected:{enr.id}")
        ref_id = f"UPI:{pending_utr}"[:100] if pending_utr else f"UPI:admin:{enr.id}"[:100]
        payload = dict(enr.razorpay_raw_payload or {})
        payload.update({'utr': pending_utr, 'approved_via': 'admin_dashboard'})
        enr.mark_paid(payment_id=ref_id, signature='upi_admin_approve', payload=payload)
        try:
            if not enr.confirmation_sent:
                send_enrollment_confirmation_email(enr, base_url=build_safe_base_url(request))
            send_admin_enrollment_upi_verified_alert(enr)
        except Exception:
            pass
        messages.success(request, f"Approved UPI enrollment for {enr.name} ({enr.course.title}).")
    elif decision == 'reject':
        _dj_cache.set(f"korlance_enroll_upi_rejected:{enr.id}", pending_utr or 'submitted', timeout=1800)
        messages.warning(request, f"Rejected UPI submission for {enr.name}.")

    return redirect(safe_redirect_target(request, request.META.get('HTTP_REFERER'), f"{reverse('admin_dashboard:leads_enrollments')}?tab=enrollments"))


def _excel_response(filename, headers, rows):
    wb = Workbook()
    ws = wb.active
    ws.title = 'Korlance Export'

    header_fill = PatternFill(start_color='0F172A', end_color='0F172A', fill_type='solid')
    header_font = Font(color='FFFFFF', bold=True)
    ws.append(headers)
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center')

    for r in rows:
        ws.append([sanitize_spreadsheet_cell(val) for val in r])

    for col in ws.columns:
        max_len = max(len(str(c.value or '')) for c in col)
        ws.column_dimensions[col[0].column_letter].width = min(max(max_len + 4, 12), 42)

    buf = io.BytesIO()
    wb.save(buf)
    resp = HttpResponse(
        buf.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    resp['Content-Disposition'] = f'attachment; filename="{filename}"'
    return resp


def _csv_response(filename, headers, rows):
    resp = HttpResponse(content_type='text/csv; charset=utf-8')
    resp['Content-Disposition'] = f'attachment; filename="{filename}"'
    resp.write('\ufeff')
    writer = csv.writer(resp)
    writer.writerow(headers)
    for r in rows:
        writer.writerow([sanitize_spreadsheet_cell(val) for val in r])
    return resp


@user_passes_test(is_admin, login_url='admin_dashboard:login')
def admin_export_leads_view(request, fmt='csv'):
    leads = _filter_leads(request)
    headers = [
        'ID', 'Timestamp', 'Full Name', 'Email', 'Phone', 'College',
        'Branch', 'Year', 'USN', 'Preferred Domain', 'Duration',
        'Lead Status', 'Google Sheet Synced', 'Message',
    ]
    rows = [
        [
            l.id,
            timezone.localtime(l.created_at).strftime('%Y-%m-%d %H:%M'),
            l.name,
            l.email,
            l.phone,
            l.college,
            l.branch,
            l.year,
            l.usn,
            l.preferred_domain,
            l.duration,
            l.get_lead_status_display(),
            'Yes' if l.sheet_synced else 'No',
            l.message,
        ]
        for l in leads
    ]
    stamp = timezone.localdate().strftime('%Y%m%d')
    if fmt == 'xlsx':
        return _excel_response(f'korlance_leads_{stamp}.xlsx', headers, rows)
    return _csv_response(f'korlance_leads_{stamp}.csv', headers, rows)


@user_passes_test(is_admin, login_url='admin_dashboard:login')
def admin_export_enrollments_view(request, fmt='csv'):
    enrollments = _filter_enrollments(request, paid_only=False)
    headers = [
        'ID', 'Date', 'Student Name', 'Email', 'Phone', 'College',
        'Branch', 'Year', 'USN', 'Course', 'Amount (INR)',
        'Status', 'Razorpay Order ID', 'Razorpay Payment ID', 'Paid At',
    ]
    rows = [
        [
            e.id,
            timezone.localtime(e.created_at).strftime('%Y-%m-%d %H:%M'),
            e.name,
            e.email,
            e.phone,
            e.college,
            e.branch,
            e.year,
            e.usn,
            e.course.title,
            float(e.amount),
            e.get_status_display(),
            e.razorpay_order_id,
            e.razorpay_payment_id,
            timezone.localtime(e.paid_at).strftime('%Y-%m-%d %H:%M') if e.paid_at else '',
        ]
        for e in enrollments
    ]
    stamp = timezone.localdate().strftime('%Y%m%d')
    if fmt == 'xlsx':
        return _excel_response(f'korlance_enrollments_{stamp}.xlsx', headers, rows)
    return _csv_response(f'korlance_enrollments_{stamp}.csv', headers, rows)


@user_passes_test(is_admin, login_url='admin_dashboard:login')
def admin_export_payments_view(request, fmt='csv'):
    enrollments = _filter_enrollments(request, paid_only=False)
    headers = [
        'Source', 'Date', 'Candidate / Student', 'Email', 'Course / Domain',
        'Amount (INR)', 'Status', 'Order ID', 'Payment ID', 'Paid Timestamp',
    ]
    rows = [
        [
            'Course Enrollment',
            timezone.localtime(e.created_at).strftime('%Y-%m-%d %H:%M'),
            e.name,
            e.email,
            e.course.title,
            float(e.amount),
            e.get_status_display(),
            e.razorpay_order_id,
            e.razorpay_payment_id,
            timezone.localtime(e.paid_at).strftime('%Y-%m-%d %H:%M') if e.paid_at else '',
        ]
        for e in enrollments
    ]
    for off in PaymentOffer.objects.select_related('student', 'student__domain').all():
        rows.append([
            'Offer Payment',
            timezone.localtime(off.created_at).strftime('%Y-%m-%d %H:%M'),
            off.student.full_name,
            off.student.email,
            off.student.domain.name,
            float(off.discounted_price),
            off.get_status_display(),
            off.razorpay_payment_link_id,
            off.razorpay_payment_id,
            timezone.localtime(off.paid_at).strftime('%Y-%m-%d %H:%M') if off.paid_at else '',
        ])
    stamp = timezone.localdate().strftime('%Y%m%d')
    if fmt == 'xlsx':
        return _excel_response(f'korlance_payments_{stamp}.xlsx', headers, rows)
    return _csv_response(f'korlance_payments_{stamp}.csv', headers, rows)


@user_passes_test(is_admin, login_url='admin_dashboard:login')
def admin_payment_links_view(request):
    """
    Dedicated Admin Payment Link Manager & Daily Verification Console.
    Allows editing per-course payment links, default fallback payment link,
    offer links, alert recipients (including blueoriginhr@gmail.com), and running health checks.
    """
    if request.method == 'POST':
        action = (request.POST.get('action') or '').strip()
        if action == 'save_global_settings':
            default_link = (request.POST.get('default_payment_link') or '').strip()
            checkout_mode = (request.POST.get('checkout_mode') or 'razorpay_api').strip()
            alert_emails = (request.POST.get('payment_alert_emails') or '').strip()
            if default_link:
                ok_url, clean_or_err = validate_razorpay_url(default_link)
                if not ok_url:
                    if _is_ajax(request):
                        return JsonResponse({'ok': False, 'message': clean_or_err}, status=400)
                    messages.error(request, clean_or_err)
                    return redirect('admin_dashboard:payment_links')
                default_link = clean_or_err
            if checkout_mode not in ('razorpay_api', 'direct_link', 'upi_auto'):
                checkout_mode = 'razorpay_api'
            SystemSetting.set_value('COURSE_DEFAULT_PAYMENT_LINK', default_link)
            SystemSetting.set_value('COURSE_CHECKOUT_MODE', checkout_mode)
            SystemSetting.set_value('PAYMENT_ALERT_EMAILS', alert_emails)
            if _is_ajax(request):
                return JsonResponse({'ok': True, 'message': 'Global payment link configuration saved cleanly.'})
        elif action == 'save_course_link':
            course_id = request.POST.get('course_id')
            course = get_object_or_404(Course, id=course_id)
            new_link = (request.POST.get('payment_link_url') or '').strip()
            new_price = (request.POST.get('price') or '').strip()
            if new_link:
                ok_url, clean_or_err = validate_razorpay_url(new_link)
                if not ok_url:
                    if _is_ajax(request):
                        return JsonResponse({'ok': False, 'message': clean_or_err}, status=400)
                    messages.error(request, clean_or_err)
                    return redirect('admin_dashboard:payment_links')
                new_link = clean_or_err
            course.payment_link_url = new_link
            if new_price:
                try:
                    parsed_price = Decimal(new_price).quantize(Decimal('0.01'))
                    if parsed_price <= 0 or parsed_price > Decimal('1000000.00'):
                        raise ValueError("Out of bounds price")
                    course.price = parsed_price
                except (InvalidOperation, ValueError):
                    err_p = "Course price must be between ₹1 and ₹10,00,000."
                    if _is_ajax(request):
                        return JsonResponse({'ok': False, 'message': err_p}, status=400)
                    messages.error(request, err_p)
                    return redirect('admin_dashboard:payment_links')
            course.save()
            if _is_ajax(request):
                return JsonResponse({'ok': True, 'message': f'Updated payment link for {course.title}.'})
        elif action == 'save_offer_link':
            offer_id = request.POST.get('offer_id')
            offer = get_object_or_404(PaymentOffer, id=offer_id)
            new_link = (request.POST.get('razorpay_link') or '').strip()
            if new_link:
                ok_url, clean_or_err = validate_razorpay_url(new_link)
                if not ok_url:
                    if _is_ajax(request):
                        return JsonResponse({'ok': False, 'message': clean_or_err}, status=400)
                    messages.error(request, clean_or_err)
                    return redirect('admin_dashboard:payment_links')
                offer.razorpay_link = clean_or_err
                offer.save(update_fields=['razorpay_link', 'updated_at'])
            if _is_ajax(request):
                return JsonResponse({'ok': True, 'message': f'Updated offer payment link for {offer.student.full_name}.'})

        return redirect('admin_dashboard:payment_links')

    courses = list(Course.objects.all().order_by('display_order', 'title'))
    offers = list(PaymentOffer.objects.select_related('student', 'student__domain').order_by('-updated_at')[:30])
    health_logs = list(PaymentLinkHealthLog.objects.all()[:40])
    return render(
        request,
        'admin_portal/payment_links.html',
        {
            'courses': courses,
            'offers': offers,
            'health_logs': health_logs,
            'default_payment_link': SystemSetting.get_value('COURSE_DEFAULT_PAYMENT_LINK', ''),
            'checkout_mode': SystemSetting.get_value('COURSE_CHECKOUT_MODE', 'razorpay_api'),
            'payment_alert_emails': SystemSetting.get_value('PAYMENT_ALERT_EMAILS', ''),
            'alert_recipients': get_all_payment_alert_recipients(),
            'last_check_date': SystemSetting.get_value('LAST_DAILY_LINK_CHECK_DATE', 'Never'),
        },
    )


@user_passes_test(is_admin, login_url='admin_dashboard:login')
@require_POST
def admin_verify_payment_links_now_view(request):
    """Run immediate payment link health verification & notify alert recipients on any issue."""
    always_notify = request.POST.get('always_notify') == '1'
    summary = verify_all_payment_links_and_notify(
        triggered_by='manual_admin',
        always_send_summary=always_notify,
    )
    if _is_ajax(request):
        return JsonResponse(
            {
                'ok': summary['broken_count'] == 0,
                'title': 'Link Verification Complete',
                'message': (
                    f"Checked {summary['total_checked']} links: {summary['healthy_count']} healthy, "
                    f"{summary['broken_count']} broken. Alerts emailed: {summary['emailed_count']}."
                ),
                'summary': summary,
            }
        )
    return redirect('admin_dashboard:payment_links')
