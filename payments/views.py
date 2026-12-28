"""
Views for:
1. Admin "Send Payment Link" management & dispatch console
2. Candidate Offer Page (/offer/<token>/) & Terms-gated Razorpay redirect
3. Verified Razorpay Webhook (/webhooks/razorpay/) & Server-Side Sync
"""

import csv
import io
import json
import os
from decimal import Decimal
from datetime import datetime

from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.db.models import Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from admin_dashboard.excel_service import match_domain_intelligently
from admin_dashboard.views import is_admin
from core.models import SystemSetting
from core.security import (
    build_safe_base_url,
    validate_and_optimize_payment_screenshot,
    validate_uploaded_partner_image,
    validate_uploaded_spreadsheet,
)
from domains.models import Domain
from email_service.mailer import validate_recipient_email
from payments.models import (
    OfferLetterRecord,
    PartnerLogo,
    PaymentOffer,
    PaymentTransactionRecord,
    sync_offer_letter_record_from_offer,
    sync_payment_record_for_offer,
)
from payments.domain_tools import build_offer_letter_defaults, get_domain_tools_bundle
from payments.offer_letter_pdf import generate_offer_letter_pdf_bytes
from payments.services import (
    CANDIDATE_FEEDBACKS,
    OFFER_BENEFITS,
    PARTNER_BRAND_LOOKUP,
    build_prefilled_razorpay_url,
    extract_razorpay_plink_id,
    render_payment_offer_email_html,
    send_offer_letter_release_email,
    send_payment_offer_email,
    sync_offer_from_razorpay_api,
    validate_offer_prices,
    validate_phone_number,
    validate_razorpay_url,
    verify_razorpay_webhook_signature,
)
from payments.upi_service import (
    allocate_unique_upi_amount,
    build_upi_app_links,
    build_upi_payment_uri,
    generate_upi_qr_data_uri,
    get_dynamic_qr_cache_key,
    get_merchant_upi_id,
    get_or_rotate_dynamic_upi_session,
    invalidate_dynamic_upi_session,
    is_merchant_upi_enabled,
    send_admin_enrollment_upi_verified_alert,
    send_admin_partial_request_alert,
    send_admin_upi_verified_alert,
    send_admin_utr_submitted_alert,
    validate_upi_utr,
    verify_dynamic_qr_token,
    verify_upi_admin_action_token,
    verify_upi_payments_via_gmail,
    verify_youpi_webhook_signature,
)
from students.models import Student


def _base_url(request):
    return build_safe_base_url(request)


def _upsert_offer_for_student(student, razorpay_link, actual_raw, discounted_raw):
    """
    Validate payment inputs and create/update the student's active PaymentOffer.
    If `razorpay_link` is omitted, automatically configure Auto-UPI QR checkout.
    """
    raw_link = (razorpay_link or '').strip()
    if raw_link:
        ok_url, clean_url_or_err = validate_razorpay_url(raw_link)
        if not ok_url:
            return None, clean_url_or_err
        payment_method = 'razorpay'
        clean_link = clean_url_or_err
    else:
        payment_method = 'upi_auto'
        clean_link = ''

    clean_actual = (str(actual_raw or '').strip() or '7999')
    ok_price, actual, discounted, price_err = validate_offer_prices(clean_actual, discounted_raw)
    if not ok_price:
        return None, price_err

    offer = student.payment_offers.first()
    if offer and offer.status == 'paid':
        return offer, f"{student.email} is already verified as Paid; offer locked."

    plink_id = extract_razorpay_plink_id(clean_link) if clean_link else ''
    upi_id = get_merchant_upi_id() if payment_method == 'upi_auto' else ''
    upi_amount = (
        allocate_unique_upi_amount(discounted, exclude_offer_id=offer.id if offer else None)
        if payment_method == 'upi_auto'
        else None
    )

    if offer:
        offer.payment_method = payment_method
        offer.razorpay_link = clean_link
        offer.razorpay_payment_link_id = plink_id
        offer.upi_id = upi_id
        offer.upi_amount = upi_amount
        offer.actual_price = actual
        offer.discounted_price = discounted
        offer.save()
    else:
        offer = PaymentOffer.objects.create(
            student=student,
            payment_method=payment_method,
            razorpay_link=clean_link,
            razorpay_payment_link_id=plink_id,
            upi_id=upi_id,
            upi_amount=upi_amount,
            actual_price=actual,
            discounted_price=discounted,
        )
    sync_payment_record_for_offer(offer)
    sync_offer_letter_record_from_offer(offer)
    return offer, ''


def _build_candidate_offer_rows(query='', domain_slug='', status_filter=''):
    """Assemble existing candidates paired with their latest PaymentOffer and filtered summary counts."""
    qs = Student.objects.select_related('domain').prefetch_related('payment_offers').order_by('-created_at')
    if query:
        qs = qs.filter(
            Q(full_name__icontains=query)
            | Q(email__icontains=query)
            | Q(mobile_number__icontains=query)
            | Q(college_name__icontains=query)
        )
    if domain_slug:
        qs = qs.filter(domain__slug=domain_slug)

    counts = {'total': 0, 'not_sent': 0, 'sent': 0, 'failed': 0, 'opened': 0, 'paid': 0}
    rows = []
    for student in qs:
        offer = student.payment_offers.first()
        st = offer.status if offer else 'not_sent'
        counts['total'] += 1
        if st in counts:
            counts[st] += 1
        if status_filter and st != status_filter:
            continue
        rows.append({'student': student, 'offer': offer, 'status': st})
    return rows, counts


@user_passes_test(is_admin, login_url='admin_dashboard:login')
def send_payment_link_view(request):
    """Admin Page 1: Manage candidates, per-candidate Razorpay links/pricing, CSV import & partner logos."""
    query = request.GET.get('q', '').strip()
    domain_slug = request.GET.get('domain', '').strip()
    status_filter = request.GET.get('status', '').strip()

    if request.method == 'POST':
        action = request.POST.get('action', '').strip()
        redirect_url = request.get_full_path()

        if action == 'add_candidate':
            full_name = request.POST.get('full_name', '').strip()
            email = request.POST.get('email', '').strip().lower()
            phone_raw = request.POST.get('phone', '').strip()
            domain_id = request.POST.get('domain_id', '').strip()
            razorpay_link = request.POST.get('razorpay_link', '').strip()
            actual_raw = request.POST.get('actual_price', '').strip()
            discounted_raw = request.POST.get('discounted_price', '').strip()

            email_ok, email_err = validate_recipient_email(email)
            phone_ok, phone_clean, phone_err = validate_phone_number(phone_raw)
            if not full_name or not domain_id:
                messages.error(request, "Full Name and Domain are required.")
            elif not email_ok:
                messages.error(request, f"Invalid email: {email_err}")
            elif not phone_ok:
                messages.error(request, phone_err)
            elif Student.objects.filter(email=email).exists():
                messages.error(request, f"A candidate with email '{email}' already exists. Edit their row directly.")
            else:
                domain = get_object_or_404(Domain, id=domain_id)
                new_student = Student.objects.create(
                    full_name=full_name,
                    email=email,
                    mobile_number=phone_clean,
                    domain=domain,
                    source='manual_admin',
                )
                if razorpay_link or actual_raw or discounted_raw:
                    offer, err = _upsert_offer_for_student(new_student, razorpay_link, actual_raw, discounted_raw)
                    if err:
                        messages.warning(request, f"Candidate added, but payment offer setup had an issue: {err}")
                    else:
                        messages.success(request, f"Added {new_student.full_name} with Razorpay offer configuration.")
                else:
                    messages.success(request, f"Candidate {new_student.full_name} added to Payment & Offer roster.")
            return redirect(redirect_url)

        elif action == 'edit_candidate':
            student_id = request.POST.get('student_id')
            student = get_object_or_404(Student, id=student_id)
            full_name = request.POST.get('full_name', '').strip()
            email = request.POST.get('email', '').strip().lower()
            phone_raw = request.POST.get('phone', '').strip()
            domain_id = request.POST.get('domain_id', '').strip()

            email_ok, email_err = validate_recipient_email(email)
            phone_ok, phone_clean, phone_err = validate_phone_number(phone_raw)
            if not full_name or not domain_id:
                messages.error(request, "Full Name and Domain are required.")
            elif not email_ok:
                messages.error(request, f"Invalid email: {email_err}")
            elif not phone_ok:
                messages.error(request, phone_err)
            elif Student.objects.filter(email=email).exclude(id=student.id).exists():
                messages.error(request, f"Another candidate already uses '{email}'.")
            else:
                student.full_name = full_name
                student.email = email
                student.mobile_number = phone_clean
                student.domain = get_object_or_404(Domain, id=domain_id)
                student.save()

                payment_override = (request.POST.get('payment_status_override') or '').strip().lower()
                resend_now = (request.POST.get('resend_payment_email') == 'on')
                offer = student.payment_offers.first()
                extra_msg = ''

                if offer and payment_override == 'unpaid' and offer.status == 'paid':
                    offer.status = 'not_sent'
                    offer.paid_at = None
                    offer.upi_utr = ''
                    offer.razorpay_payment_id = ''
                    offer.razorpay_verified_at = None
                    offer.amount_paid_so_far = Decimal('0.00')
                    offer.partial_status = 'none'
                    offer.partial_requested_amount = None
                    offer.partial_paid_at = None
                    offer.partial_payment_ref = ''
                    if offer.payment_method == 'upi_auto' or not (offer.razorpay_link or '').strip():
                        offer.upi_amount = allocate_unique_upi_amount(offer.discounted_price, exclude_offer_id=offer.id)
                    offer.last_error = 'Marked Unpaid by Admin'
                    offer.save()

                    student.is_paid = False
                    student.paid_amount = Decimal('0.00')
                    student.paid_at = None
                    student.save(update_fields=['is_paid', 'paid_amount', 'paid_at'])
                    sync_payment_record_for_offer(offer)
                    extra_msg = " Payment reset to Unpaid."
                elif offer and payment_override == 'paid' and offer.status != 'paid':
                    offer.mark_paid_from_upi(utr=offer.upi_utr or '', source='manual_admin')
                    extra_msg = " Payment marked as Paid."

                if offer and resend_now and offer.status != 'paid':
                    ok_send, send_msg = send_payment_offer_email(
                        offer,
                        base_url=_base_url(request),
                        admin_user_id=getattr(request.user, 'id', None),
                        allow_resend=True,
                    )
                    extra_msg += f" Resend email: {send_msg}" if ok_send else f" Resend warning: {send_msg}"

                messages.success(request, f"Updated candidate details for {student.full_name}.{extra_msg}")
            return redirect(redirect_url)

        elif action == 'delete_candidate':
            student = get_object_or_404(Student, id=request.POST.get('student_id'))
            name = student.full_name
            student.delete()
            messages.success(request, f"Deleted candidate '{name}' and their payment offers.")
            return redirect(redirect_url)

        elif action == 'save_offer_row':
            student = get_object_or_404(Student, id=request.POST.get('student_id'))
            offer, err = _upsert_offer_for_student(
                student,
                request.POST.get('razorpay_link', ''),
                request.POST.get('actual_price', ''),
                request.POST.get('discounted_price', ''),
            )
            if err:
                messages.error(request, err)
            else:
                messages.success(request, f"Saved Razorpay link & fee pricing for {student.full_name}.")
            return redirect(redirect_url)

        elif action == 'import_csv':
            csv_file = request.FILES.get('csv_file')
            if not csv_file:
                messages.error(request, "Please select a CSV file to upload.")
                return redirect(redirect_url)
            ok_csv, csv_err = validate_uploaded_spreadsheet(csv_file)
            if not ok_csv:
                messages.error(request, csv_err)
                return redirect(redirect_url)

            try:
                raw_text = csv_file.read().decode('utf-8-sig')
            except UnicodeDecodeError:
                raw_text = csv_file.read().decode('latin-1', errors='replace')

            reader = csv.DictReader(io.StringIO(raw_text))
            if not reader.fieldnames:
                messages.error(request, "Uploaded CSV appears empty or missing header columns.")
                return redirect(redirect_url)

            domains_all = Domain.objects.all()
            domains_map = {d.name.lower(): d for d in domains_all}
            domains_slug_map = {d.slug.lower(): d for d in domains_all}

            created_cnt = 0
            updated_cnt = 0
            err_rows = []
            for row_num, raw_row in enumerate(reader, start=2):
                norm = {(k or '').strip().lower(): (v or '').strip() for k, v in raw_row.items()}
                c_name = norm.get('name') or norm.get('full_name') or norm.get('student_name') or ''
                c_email = (norm.get('email') or norm.get('email_id') or '').lower()
                c_phone = norm.get('phone') or norm.get('mobile') or norm.get('mobile_number') or ''
                c_domain_raw = norm.get('domain') or norm.get('course') or norm.get('stream') or ''
                c_link = norm.get('razorpay_link') or norm.get('payment_link') or ''
                c_actual = norm.get('actual_price') or ''
                c_disc = norm.get('discounted_price') or norm.get('price_after_performance') or norm.get('performance_price') or ''

                email_ok, email_err = validate_recipient_email(c_email)
                phone_ok, phone_clean, phone_err = validate_phone_number(c_phone)
                dom_obj = match_domain_intelligently(c_domain_raw, domains_map, domains_slug_map)

                if not c_name or not email_ok or not phone_ok or not dom_obj:
                    err_rows.append(f"Row {row_num}: invalid name/email/phone/domain")
                    continue

                student_obj = Student.objects.filter(email=c_email).first()
                if student_obj:
                    student_obj.full_name = c_name
                    student_obj.mobile_number = phone_clean
                    student_obj.domain = dom_obj
                    student_obj.save()
                    updated_cnt += 1
                else:
                    student_obj = Student.objects.create(
                        full_name=c_name,
                        email=c_email,
                        mobile_number=phone_clean,
                        domain=dom_obj,
                        source='excel_import',
                    )
                    created_cnt += 1

                if c_link or c_actual or c_disc:
                    _, offer_err = _upsert_offer_for_student(student_obj, c_link, c_actual, c_disc)
                    if offer_err:
                        err_rows.append(f"Row {row_num} ({c_email} offer): {offer_err}")

            if created_cnt or updated_cnt:
                messages.success(request, f"CSV import finished: {created_cnt} added, {updated_cnt} updated.")
            if err_rows:
                messages.warning(request, "Some rows were skipped or had invalid offer values: " + "; ".join(err_rows[:3]))
            return redirect(redirect_url)

        elif action == 'save_partner_logo':
            p_name = request.POST.get('partner_name', '').strip()
            p_domain_id = request.POST.get('partner_domain_id', '').strip()
            p_domain_label = request.POST.get('partner_domain_label', '').strip()
            p_image = request.FILES.get('logo_image')
            if not p_name:
                messages.error(request, "Partner name is required.")
            else:
                if p_image:
                    ok_img, img_err = validate_uploaded_partner_image(p_image)
                    if not ok_img:
                        messages.error(request, img_err)
                        return redirect(redirect_url)
                dom = Domain.objects.filter(id=p_domain_id).first() if p_domain_id else None
                partner, _ = PartnerLogo.objects.get_or_create(name=p_name)
                partner.domain = dom
                partner.domain_label = p_domain_label or (dom.name if dom else partner.domain_label)
                if p_image:
                    partner.logo_image = p_image
                partner.is_active = True
                partner.save()
                messages.success(request, f"Partner '{partner.name}' saved.")
            return redirect(redirect_url)

        elif action == 'delete_partner_logo':
            partner = get_object_or_404(PartnerLogo, id=request.POST.get('partner_id'))
            pname = partner.name
            partner.delete()
            messages.success(request, f"Removed partner '{pname}'.")
            return redirect(redirect_url)

    rows, counts = _build_candidate_offer_rows(query=query, domain_slug=domain_slug, status_filter=status_filter)
    domains = Domain.objects.filter(is_active=True).order_by('name')
    partners = PartnerLogo.objects.filter(is_active=True).select_related('domain')
    sent_banner_count = request.session.pop('payment_offer_success_banner', None)
    pending_partial_requests = list(
        PaymentOffer.objects.select_related('student', 'student__domain')
        .filter(partial_status='requested')
        .exclude(status='paid')
        .order_by('-updated_at')
    )

    return render(request, 'admin_portal/send_payment_link.html', {
        'rows': rows,
        'counts': counts,
        'domains': domains,
        'partners': partners,
        'q': query,
        'selected_domain': domain_slug,
        'selected_status': status_filter,
        'sent_banner_count': sent_banner_count,
        'pending_partial_requests': pending_partial_requests,
    })


def _collect_offers_from_post(request):
    """
    Validate selected candidates and their row inputs (Razorpay link, Actual Price, Performance Price).
    Supports both single-candidate row dispatch and batch selected checkboxes.
    """
    selected_ids = request.POST.getlist('selected_students')
    if not selected_ids:
        single_id = request.POST.get('single_student_id')
        if single_id:
            selected_ids = [single_id]

    if not selected_ids:
        return [], ["Please select at least one candidate first."]

    offers = []
    errors = []
    for sid in selected_ids:
        student = Student.objects.select_related('domain').filter(id=sid).first()
        if not student:
            errors.append(f"Candidate #{sid} not found.")
            continue

        link_val = (request.POST.get(f'razorpay_link_{sid}') or '').strip()
        actual_val = (request.POST.get(f'actual_price_{sid}') or '').strip()
        disc_val = (request.POST.get(f'discounted_price_{sid}') or '').strip()

        if link_val or actual_val or disc_val:
            offer, err = _upsert_offer_for_student(student, link_val, actual_val, disc_val)
            if err:
                errors.append(f"{student.full_name}: {err}")
                continue
        else:
            offer = student.payment_offers.first()
            if not offer:
                errors.append(f"{student.full_name}: Enter a Razorpay HTTPS link and fees before sending.")
                continue

        if offer.status == 'paid':
            errors.append(f"{student.full_name} is already verified Paid.")
            continue

        offers.append(offer)
    return offers, errors


@user_passes_test(is_admin, login_url='admin_dashboard:login')
@require_POST
def preview_payment_offer_email_view(request):
    """JSON endpoint returning validated candidate summary and live HTML email preview."""
    offers, errors = _collect_offers_from_post(request)
    if errors or not offers:
        return JsonResponse({
            'ok': False,
            'error': errors[0] if errors else "No valid candidates selected.",
            'errors': errors,
        }, status=400)

    sample_offer = offers[0]
    preview_html = render_payment_offer_email_html(sample_offer, base_url=_base_url(request))
    return JsonResponse({
        'ok': True,
        'count': len(offers),
        'candidate_name': sample_offer.student.full_name,
        'candidate_email': sample_offer.student.email,
        'actual_price': str(sample_offer.actual_price),
        'discounted_price': str(sample_offer.discounted_price),
        'preview_html': preview_html,
    })


@user_passes_test(is_admin, login_url='admin_dashboard:login')
@require_POST
def send_payment_offer_batch_view(request):
    """Send or explicitly Resend Payment Offer emails for validated selected candidates."""
    offers, errors = _collect_offers_from_post(request)
    base_url = _base_url(request)
    admin_uid = getattr(request.user, 'id', None)
    allow_resend = (request.POST.get('force_resend') == '1')

    from email_service.mailer import run_email_batch

    def _send_offer_task(offer_obj, smtp_connection=None, http_session=None):
        return offer_obj, send_payment_offer_email(
            offer_obj,
            base_url=base_url,
            admin_user_id=admin_uid,
            allow_resend=allow_resend,
            smtp_connection=smtp_connection,
            http_session=http_session,
        )

    sent_count = 0
    failed_msgs = list(errors)
    batch_results = run_email_batch(offers, _send_offer_task, max_workers=4)
    for _, (ok, msg) in batch_results:
        if ok:
            sent_count += 1
        else:
            failed_msgs.append(msg)

    is_ajax = (
        request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        or 'application/json' in request.META.get('HTTP_ACCEPT', '')
    )
    if is_ajax:
        if sent_count:
            summary_msg = f"Dispatched {sent_count} official Payment & Offer email(s)."
            if failed_msgs:
                summary_msg += " Warnings: " + " | ".join(failed_msgs[:2])
            return JsonResponse({
                'ok': True,
                'sent_count': sent_count,
                'title': 'Offer Email Dispatched',
                'message': summary_msg,
                'level': 'success',
            })
        return JsonResponse({
            'ok': False,
            'sent_count': 0,
            'title': 'Offer Dispatch Notice',
            'message': " | ".join(failed_msgs[:3]) or 'No valid offers selected.',
            'level': 'error',
        }, status=400)

    if sent_count:
        request.session['payment_offer_success_banner'] = sent_count
    if failed_msgs:
        messages.error(request, " | ".join(failed_msgs[:3]))

    return redirect('admin_dashboard:send_payment_link')


@user_passes_test(is_admin, login_url='admin_dashboard:login')
@require_POST
def release_offer_letter_view(request):
    """
    Release and email the official 6-Month Internship Offer Letter (with signed & sealed 3-page PDF)
    immediately on admin click without requiring payment status confirmation.
    """
    target_offers = []
    errors = []

    offer_id_param = (request.POST.get('offer_id') or '').strip()
    if offer_id_param:
        offer_obj = get_object_or_404(PaymentOffer.objects.select_related('student', 'student__domain'), id=offer_id_param)
        target_offers.append(offer_obj)
    else:
        selected_ids = request.POST.getlist('selected_students')
        if not selected_ids:
            single_id = (request.POST.get('single_student_id') or '').strip()
            if single_id:
                selected_ids = [single_id]
        if not selected_ids:
            errors.append("Please select at least one candidate to release an Offer Letter.")

        for sid in selected_ids:
            student = Student.objects.select_related('domain').filter(id=sid).first()
            if not student:
                errors.append(f"Candidate #{sid} not found.")
                continue
            offer = student.payment_offers.first()
            link_val = (request.POST.get(f'razorpay_link_{sid}') or '').strip()
            actual_val = (request.POST.get(f'actual_price_{sid}') or '').strip()
            disc_val = (request.POST.get(f'discounted_price_{sid}') or '').strip()

            if not offer and (link_val or actual_val or disc_val):
                offer, err = _upsert_offer_for_student(student, link_val or 'https://rzp.io/l/korlance', actual_val or '7999', disc_val or '4999')
                if err:
                    errors.append(f"{student.full_name}: {err}")
                    continue
            elif not offer:
                defaults = build_offer_letter_defaults(None)
                offer = PaymentOffer.objects.create(
                    student=student,
                    razorpay_link='https://rzp.io/l/korlance',
                    actual_price=Decimal('7999.00'),
                    discounted_price=Decimal('4999.00'),
                    internship_start_date=defaults['start_date'],
                    internship_end_date=defaults['end_date'],
                    offer_issue_date=defaults['issue_date'],
                    stipend_monthly=15000,
                )
                sync_payment_record_for_offer(offer)
            target_offers.append(offer)

    base_url = _base_url(request)
    released_count = 0
    for offer in target_offers:
        letter_ctx = _build_letter_ctx(offer, request.POST if offer_id_param else None)
        pdf_bytes = generate_offer_letter_pdf_bytes(letter_ctx)
        ok, msg = send_offer_letter_release_email(offer, letter_ctx, pdf_bytes, base_url=base_url)
        if ok:
            released_count += 1
        else:
            errors.append(f"{offer.student.full_name}: {msg}")

    is_ajax = (
        request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        or 'application/json' in request.META.get('HTTP_ACCEPT', '')
    )
    if is_ajax:
        if released_count:
            summary_msg = f"Released & emailed {released_count} official 6-Month Offer Letter PDF(s)."
            if errors:
                summary_msg += " Warnings: " + " | ".join(errors[:2])
            return JsonResponse({
                'ok': True,
                'released_count': released_count,
                'title': 'Offer Letter Released',
                'message': summary_msg,
                'level': 'success',
            })
        return JsonResponse({
            'ok': False,
            'released_count': 0,
            'title': 'Release Notice',
            'message': " | ".join(errors[:3]) or 'Could not release Offer Letter.',
            'level': 'error',
        }, status=400)

    if released_count:
        messages.success(request, f"Released & emailed {released_count} official 6-Month Offer Letter PDF(s) cleanly.")
    if errors:
        messages.error(request, " | ".join(errors[:3]))

    if offer_id_param and target_offers:
        return redirect('admin_dashboard:offer_letter_detail', offer_id=target_offers[0].id)
    return redirect('admin_dashboard:send_payment_link')


@user_passes_test(is_admin, login_url='admin_dashboard:login')
@require_POST
def admin_partial_action_view(request):
    """Admin popup action to Approve or Reject a candidate's ₹500 / ₹1000 partial payment request."""
    offer = get_object_or_404(PaymentOffer.objects.select_related('student'), id=request.POST.get('offer_id'))
    decision = (request.POST.get('decision') or '').strip().lower()
    is_ajax = (
        request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        or 'application/json' in request.META.get('HTTP_ACCEPT', '')
    )

    if offer.status == 'paid':
        msg = f"{offer.student.full_name} is already fully Paid."
        if is_ajax:
            return JsonResponse({'ok': True, 'title': 'Already Paid', 'message': msg, 'level': 'info'})
        messages.info(request, msg)
        return redirect('admin_dashboard:send_payment_link')

    if decision == 'approve' and offer.partial_requested_amount:
        target_amt = min(offer.partial_requested_amount, offer.remaining_amount).quantize(Decimal('0.01'))
        offer.partial_status = 'approved'
        offer.upi_id = (offer.upi_id or '').strip() or get_merchant_upi_id()
        offer.upi_amount = allocate_unique_upi_amount(target_amt, exclude_offer_id=offer.id)
        offer.save(update_fields=['partial_status', 'upi_id', 'upi_amount', 'updated_at'])
        invalidate_dynamic_upi_session(offer.id)
        msg = f"Approved partial payment of ₹{target_amt} for {offer.student.full_name}. Their checkout QR now updates automatically."
        if is_ajax:
            return JsonResponse({
                'ok': True,
                'title': 'Partial Payment Approved',
                'message': msg,
                'level': 'success',
                'new_amount': str(offer.upi_amount),
            })
        messages.success(request, msg)
    elif decision == 'reject':
        offer.partial_status = 'rejected'
        offer.partial_requested_amount = None
        offer.upi_amount = allocate_unique_upi_amount(offer.remaining_amount, exclude_offer_id=offer.id)
        offer.save(update_fields=['partial_status', 'partial_requested_amount', 'upi_amount', 'updated_at'])
        invalidate_dynamic_upi_session(offer.id)
        msg = f"Rejected partial payment request for {offer.student.full_name}."
        if is_ajax:
            return JsonResponse({'ok': True, 'title': 'Partial Request Rejected', 'message': msg, 'level': 'warning'})
        messages.warning(request, msg)
    elif is_ajax:
        return JsonResponse({'ok': False, 'title': 'Partial Action Notice', 'message': 'Invalid partial request or decision.', 'level': 'error'}, status=400)
    return redirect('admin_dashboard:send_payment_link')


@require_POST
def candidate_request_partial_view(request, token):
    """AJAX endpoint for a candidate to request ₹500 or ₹1000 partial payment approval from Admin."""
    from django.core.cache import cache as _dj_cache

    offer = get_object_or_404(PaymentOffer.objects.select_related('student', 'student__domain'), offer_token=token)
    if offer.status == 'paid':
        return JsonResponse({'ok': False, 'error': 'Offer is already fully paid.'}, status=400)
    if offer.is_expired:
        return JsonResponse({'ok': False, 'error': 'Offer link has expired.'}, status=410)
    if offer.partial_status in ('requested', 'approved'):
        return JsonResponse({'ok': False, 'error': 'A partial payment request is already pending or approved for this offer.'}, status=400)

    rate_key = f"korlance_partial_req_limit:{offer.id}"
    req_count = int(_dj_cache.get(rate_key, 0) or 0)
    if req_count >= 3:
        return JsonResponse({'ok': False, 'error': 'Too many partial payment requests. Please wait 30 minutes.'}, status=429)

    raw_amt = request.POST.get('amount', '')
    if not raw_amt and request.body:
        try:
            raw_amt = json.loads(request.body.decode('utf-8')).get('amount', '')
        except Exception:
            raw_amt = ''
    try:
        req_amt = Decimal(str(raw_amt)).quantize(Decimal('0.01'))
    except Exception:
        return JsonResponse({'ok': False, 'error': 'Invalid partial amount.'}, status=400)

    if req_amt not in (Decimal('500.00'), Decimal('1000.00')):
        return JsonResponse({'ok': False, 'error': 'Only ₹500 or ₹1,000 partial payment requests are supported.'}, status=400)
    if req_amt >= offer.remaining_amount:
        return JsonResponse({'ok': False, 'error': f'Remaining balance (₹{offer.remaining_amount}) must be greater than ₹{req_amt}.'}, status=400)

    _dj_cache.set(rate_key, req_count + 1, timeout=1800)
    offer.partial_status = 'requested'
    offer.partial_requested_amount = req_amt
    offer.save(update_fields=['partial_status', 'partial_requested_amount', 'updated_at'])
    try:
        send_admin_partial_request_alert(offer, req_amt)
    except Exception:
        pass
    return JsonResponse({
        'ok': True,
        'partial_status': 'requested',
        'partial_requested_amount': str(req_amt),
        'message': f'Partial payment request of ₹{req_amt} sent to Admin. Once approved, your QR amount updates automatically.',
    })


@user_passes_test(is_admin, login_url='admin_dashboard:login')
@require_POST
def admin_offer_upi_action_view(request):
    """Approve or reject a candidate's UPI payment directly from Admin (supports offer_id or student_id)."""
    from django.core.cache import cache as _dj_cache

    offer_id = (request.POST.get('offer_id') or '').strip()
    student_id = (request.POST.get('student_id') or '').strip()
    decision = (request.POST.get('decision') or '').strip()

    if offer_id:
        offer = get_object_or_404(PaymentOffer.objects.select_related('student'), id=offer_id)
    elif student_id:
        student = get_object_or_404(Student.objects.select_related('domain'), id=student_id)
        offer = student.payment_offers.first()
        if not offer:
            if decision != 'approve':
                messages.warning(request, f"{student.full_name}: No payment offer exists yet to reject.")
                return redirect('admin_dashboard:send_payment_link')
            defaults = build_offer_letter_defaults(None)
            offer = PaymentOffer.objects.create(
                student=student,
                razorpay_link='',
                payment_method='upi_auto',
                upi_id=get_merchant_upi_id(),
                actual_price=Decimal('7999.00'),
                discounted_price=Decimal('4999.00'),
                upi_amount=Decimal('4999.00'),
                internship_start_date=defaults['start_date'],
                internship_end_date=defaults['end_date'],
                offer_issue_date=defaults['issue_date'],
                stipend_monthly=15000,
            )
            sync_payment_record_for_offer(offer)
    else:
        return HttpResponseBadRequest("Missing offer_id or student_id.")

    is_ajax = (
        request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        or 'application/json' in request.META.get('HTTP_ACCEPT', '')
    )
    if decision == 'approve':
        utr = (offer.upi_utr or '').strip()
        if utr:
            ok_utr, _, utr_err = validate_upi_utr(utr, offer=offer)
            if not ok_utr:
                msg = f"{offer.student.full_name}: {utr_err}"
                if is_ajax:
                    return JsonResponse({'ok': False, 'title': 'UPI Approval Blocked', 'message': msg, 'level': 'warning'}, status=400)
                messages.warning(request, msg)
                return redirect('admin_dashboard:send_payment_link')
        _dj_cache.delete(f"korlance_upi_rejected:{offer.id}")
        offer.mark_paid_from_upi(
            utr=utr,
            source='admin_panel_approve',
            payload={
                'utr': utr,
                'approved_via': 'admin_dashboard',
                'screenshot_url': offer.upi_screenshot.url if offer.upi_screenshot else '',
            },
        )
        try:
            send_admin_upi_verified_alert(offer)
        except Exception:
            pass
        msg = f"Approved UPI payment for {offer.student.full_name} (UTR: {utr or 'Verified'})."
        if is_ajax:
            return JsonResponse({'ok': True, 'title': 'UPI Payment Approved', 'message': msg, 'level': 'success'})
        messages.success(request, msg)
    elif decision == 'reject':
        _dj_cache.set(f"korlance_upi_rejected:{offer.id}", offer.upi_utr or 'submitted', timeout=1800)
        invalidate_dynamic_upi_session(offer.id)
        msg = f"Rejected UPI submission for {offer.student.full_name}."
        if is_ajax:
            return JsonResponse({'ok': True, 'title': 'UPI Submission Rejected', 'message': msg, 'level': 'warning'})
        messages.warning(request, msg)

    return redirect('admin_dashboard:send_payment_link')


@user_passes_test(is_admin, login_url='admin_dashboard:login')
def admin_pending_approvals_api_view(request):
    """
    Lightweight live-polling endpoint for the Admin Portal global notification & popup modal.
    Returns all pending partial payment requests and pending UPI UTR/screenshot approvals.
    """
    from django.core.cache import cache as _dj_cache
    from django.urls import reverse

    pending_partials = []
    for req in (
        PaymentOffer.objects.select_related('student', 'student__domain')
        .filter(partial_status='requested')
        .exclude(status='paid')
        .order_by('-updated_at')[:15]
    ):
        pending_partials.append({
            'offer_id': req.id,
            'student_id': req.student_id,
            'student_name': req.student.full_name,
            'student_email': req.student.email,
            'domain_name': req.student.domain.name if req.student.domain else '',
            'remaining_amount': str(req.remaining_amount),
            'requested_amount': str((req.partial_requested_amount or Decimal('0.00')).quantize(Decimal('0.01'))),
            'key': f"partial:{req.id}:{req.partial_requested_amount}",
        })

    pending_upis = []
    for off in (
        PaymentOffer.objects.select_related('student', 'student__domain')
        .exclude(status='paid')
        .filter(Q(upi_utr__gt='') | Q(upi_screenshot__gt=''))
        .order_by('-updated_at')[:15]
    ):
        if _dj_cache.get(f"korlance_upi_rejected:{off.id}"):
            continue
        shot_url = ''
        if off.upi_screenshot:
            try:
                shot_url = off.upi_screenshot.url
            except Exception:
                shot_url = ''
        amt = (off.upi_amount or off.current_payable_amount).quantize(Decimal('0.01'))
        pending_upis.append({
            'offer_id': off.id,
            'student_id': off.student_id,
            'student_name': off.student.full_name,
            'student_email': off.student.email,
            'domain_name': off.student.domain.name if off.student.domain else '',
            'amount': str(amt),
            'utr': off.upi_utr or '',
            'screenshot_url': shot_url,
            'key': f"upi:{off.id}:{off.upi_utr}:{shot_url}",
        })

    return JsonResponse({
        'ok': True,
        'total_count': len(pending_partials) + len(pending_upis),
        'pending_partials': pending_partials,
        'pending_upis': pending_upis,
        'partial_action_url': reverse('admin_dashboard:admin_partial_action'),
        'upi_action_url': reverse('admin_dashboard:admin_offer_upi_action'),
    })


@user_passes_test(is_admin, login_url='admin_dashboard:login')
@require_POST
def verify_razorpay_offer_view(request, offer_id):
    """Verify candidate payment status via Razorpay API or Gmail IMAP Auto-UPI check."""
    offer = get_object_or_404(PaymentOffer, id=offer_id)
    if offer.payment_method == 'upi_auto' or not (offer.razorpay_link or '').strip():
        checked, matched, msg = verify_upi_payments_via_gmail(throttle_seconds=0)
        offer.refresh_from_db()
        if offer.status == 'paid':
            messages.success(request, f"{offer.student.full_name}: Verified Paid via Auto-UPI ({offer.upi_utr or 'Gmail credit alert'}).")
        elif checked:
            messages.info(request, f"{offer.student.full_name}: {msg} Not matched yet.")
        else:
            messages.warning(request, f"{offer.student.full_name}: {msg}")
        return redirect('admin_dashboard:send_payment_link')

    ok, msg = sync_offer_from_razorpay_api(offer)
    if ok:
        messages.success(request, f"{offer.student.full_name}: {msg}")
    else:
        messages.warning(request, f"{offer.student.full_name}: {msg}")
    return redirect('admin_dashboard:send_payment_link')


# ==================== Public Candidate Offer Page & Webhook ====================

def _grouped_partner_marquee_items():
    """Return active configured partners enriched with bundled local logo URLs, brand color, and initials."""
    from django.conf import settings as _dj_settings
    static_root = _dj_settings.STATICFILES_DIRS[0] if getattr(_dj_settings, 'STATICFILES_DIRS', None) else ''

    partners = list(
        PartnerLogo.objects.filter(is_active=True)
        .select_related('domain')
        .order_by('display_order', 'name')
    )
    for p in partners:
        meta = PARTNER_BRAND_LOOKUP.get((p.name or '').lower(), {})
        p.website_domain = meta.get('website_domain', '')
        p.brand_color = meta.get('brand_color', '#002080')
        p.initials = ''.join(ch for ch in (p.name or 'P').upper() if ch.isalnum())[:2] or 'KP'

        slug = ''.join(ch if ch.isalnum() else '_' for ch in (p.name or '').lower()).strip('_')
        local_logo = ''
        if static_root and slug:
            for ext in ('svg', 'png', 'jpg', 'webp'):
                rel = os.path.join('img', 'partners', f'{slug}.{ext}')
                if os.path.exists(os.path.join(static_root, rel)):
                    local_logo = f'/static/img/partners/{slug}.{ext}'
                    break
        p.local_logo_url = local_logo

    domains = list(Domain.objects.filter(is_active=True).order_by('name'))
    return partners, domains


@never_cache
def candidate_offer_view(request, token):
    """
    Page 2: Candidate Offer Page accessible via unguessable, expiring offer link.
    Marks offer as 'opened' on first valid visit and renders interactive benefits, pricing & marquee.
    Hides candidate metadata if offer link has expired.
    """
    offer = get_object_or_404(PaymentOffer.objects.select_related('student', 'student__domain'), offer_token=token)
    if offer.is_expired:
        return HttpResponse(
            "This offer link has expired. Please contact Blue Origin admissions support for an updated link.",
            status=410,
        )
    if offer.status != 'paid':
        offer.mark_opened()

    partners, domains = _grouped_partner_marquee_items()
    tools_bundle = get_domain_tools_bundle(offer.student.domain)
    letter_defaults = build_offer_letter_defaults(offer)
    support_email = SystemSetting.get_value(
        'PAYMENT_SUPPORT_EMAIL',
        SystemSetting.get_value(
            'ADMIN_NOTIFICATION_EMAIL',
            os.environ.get('ADMIN_DEFAULT_EMAIL', 'blueoriginhr@gmail.com'),
        ),
    )

    return render(request, 'student/candidate_offer.html', {
        'offer': offer,
        'student': offer.student,
        'domain': offer.student.domain,
        'benefits': OFFER_BENEFITS,
        'partners': partners,
        'domains': domains,
        'feedbacks': CANDIDATE_FEEDBACKS,
        'support_email': support_email,
        'tools_bundle': tools_bundle,
        'tools_featured_5': tools_bundle['tools_featured_5'],
        'tools_all_10': tools_bundle['tools_all_10'],
        'letter_defaults': letter_defaults,
    })


@never_cache
@require_POST
def candidate_offer_proceed_view(request, token):
    """Validate mandatory Terms checkbox and redirect candidate to their prefilled Razorpay checkout link."""
    offer = get_object_or_404(PaymentOffer.objects.select_related('student', 'student__domain'), offer_token=token)
    if offer.status == 'paid':
        messages.info(request, "Your payment is already verified and completed.")
        return redirect('payments:candidate_offer', token=offer.offer_token)
    if offer.is_expired:
        messages.error(request, "This offer link has expired. Please contact Korlance support for an updated link.")
        return redirect('payments:candidate_offer', token=offer.offer_token)

    if request.POST.get('accept_terms') != 'on':
        messages.error(request, "Please accept the Terms & Refund Policy checkbox before proceeding to payment.")
        return redirect('payments:candidate_offer', token=offer.offer_token)

    offer.terms_accepted = True
    offer.terms_accepted_at = timezone.now()
    offer.save(update_fields=['terms_accepted', 'terms_accepted_at', 'updated_at'])

    if offer.payment_method == 'upi_auto' or not (offer.razorpay_link or '').strip():
        changed = False
        if offer.payment_method != 'upi_auto':
            offer.payment_method = 'upi_auto'
            changed = True
        if not (offer.upi_id or '').strip():
            offer.upi_id = get_merchant_upi_id()
            changed = True
        if not offer.upi_amount:
            offer.upi_amount = allocate_unique_upi_amount(offer.discounted_price, exclude_offer_id=offer.id)
            changed = True
        if changed:
            offer.save(update_fields=['payment_method', 'upi_id', 'upi_amount', 'updated_at'])
        return redirect('payments:candidate_upi_checkout', token=offer.offer_token)

    defaults = build_offer_letter_defaults(offer)
    prefill_name = (request.POST.get('prefill_name') or '').strip() or offer.student.full_name
    prefill_email = (request.POST.get('prefill_email') or '').strip() or offer.student.email
    prefill_phone = (request.POST.get('prefill_phone') or '').strip() or offer.student.mobile_number
    prefill_domain = (request.POST.get('prefill_domain') or '').strip() or (
        offer.student.domain.name if offer.student.domain else ''
    )
    prefill_em_code = (request.POST.get('prefill_em_code') or '').strip() or 'AV-BAJI SHAIK'

    target_url = build_prefilled_razorpay_url(
        offer.razorpay_link,
        name=prefill_name,
        email=prefill_email,
        phone=prefill_phone,
        domain=prefill_domain,
        amount=offer.discounted_price,
        em_code=prefill_em_code,
    )
    return redirect(target_url)


@never_cache
def candidate_upi_checkout_view(request, token):
    """
    Auto-UPI QR Checkout Page rendered when no Razorpay link was provided.
    Never cached; redirects immediately to Welcome page if already Paid.
    """
    offer = get_object_or_404(PaymentOffer.objects.select_related('student', 'student__domain'), offer_token=token)
    if offer.status == 'paid':
        return redirect('payments:candidate_welcome', token=offer.offer_token)
    if offer.is_expired:
        return HttpResponse(
            "This offer link has expired. Please contact Blue Origin admissions support for an updated link.",
            status=410,
        )

    if offer.status != 'paid' and not offer.terms_accepted:
        return redirect('payments:candidate_offer', token=offer.offer_token)

    changed = False
    live_upi_id = get_merchant_upi_id()
    if live_upi_id and (offer.upi_id or '').strip() != live_upi_id:
        offer.upi_id = live_upi_id
        changed = True
    if not offer.upi_amount:
        offer.upi_amount = allocate_unique_upi_amount(offer.discounted_price, exclude_offer_id=offer.id)
        changed = True
    if changed:
        offer.save(update_fields=['upi_id', 'upi_amount', 'updated_at'])

    if request.method == 'POST' and offer.status != 'paid':
        utr_input = ''.join(ch for ch in (request.POST.get('upi_utr') or '') if ch.isdigit())[:12]
        if len(utr_input) == 12:
            offer.upi_utr = utr_input
            offer.save(update_fields=['upi_utr', 'updated_at'])
        verify_upi_payments_via_gmail(throttle_seconds=0)
        offer.refresh_from_db()
        if offer.status == 'paid':
            messages.success(request, "UPI Payment verified! Your seat and Offer Letter access are now confirmed.")
            return redirect('payments:candidate_offer', token=offer.offer_token)
        messages.info(
            request,
            "Checking your UPI credit alert now. Please keep this page open for a few seconds while verification completes.",
        )

    force_new_qr = (request.GET.get('refresh') == '1')
    dyn_qr = get_or_rotate_dynamic_upi_session(offer, force_new=force_new_qr)
    payable_amount = dyn_qr['upi_amount']
    resp = render(request, 'student/candidate_upi_checkout.html', {
        'offer': offer,
        'student': offer.student,
        'domain': offer.student.domain,
        'upi_id': dyn_qr['upi_id'],
        'upi_amount': payable_amount,
        'upi_uri': dyn_qr['upi_uri'],
        'upi_app_links': dyn_qr['upi_app_links'],
        'upi_is_merchant': is_merchant_upi_enabled(),
        'qr_data_uri': dyn_qr['qr_data_uri'],
        'qr_token': dyn_qr['qr_token'],
        'qr_tr_code': dyn_qr['tr_code'],
        'qr_expires_in': dyn_qr['expires_in'],
        'remaining_amount': offer.remaining_amount,
        'amount_paid_so_far': (offer.amount_paid_so_far or Decimal('0.00')).quantize(Decimal('0.01')),
        'can_partial_500': (offer.remaining_amount > Decimal('500.00') and offer.partial_status not in ('approved', 'requested')),
        'can_partial_1000': (offer.remaining_amount > Decimal('1000.00') and offer.partial_status not in ('approved', 'requested')),
    })
    resp['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    resp['Pragma'] = 'no-cache'
    resp['Expires'] = '0'
    return resp


@never_cache
@require_POST
def candidate_upi_refresh_view(request, token):
    """
    Rotate and return a brand-new 5-minute dynamic QR + signed token for `offer`.
    Rate-limited to prevent QR-generation flooding.
    """
    from django.core.cache import cache as _dj_cache
    from core.security import extract_client_ip

    offer = get_object_or_404(PaymentOffer, offer_token=token)
    if offer.is_expired:
        return JsonResponse({'ok': False, 'expired': True, 'error': 'Offer link has expired.'}, status=410)
    if offer.status == 'paid':
        return JsonResponse({'ok': False, 'paid': True, 'redirect_url': f"/offer/{offer.offer_token}/welcome/"}, status=409)

    ip = extract_client_ip(request) or 'anon'
    rl_key = f"korlance_qr_refresh_rl:{offer.id}:{ip}"
    hits = int(_dj_cache.get(rl_key, 0) or 0)
    if hits >= 30:
        return JsonResponse({'ok': False, 'error': 'Too many QR refresh requests. Please wait a minute.'}, status=429)
    _dj_cache.set(rl_key, hits + 1, timeout=300)

    force_flag = (request.POST.get('force', '1') != '0')
    dyn_qr = get_or_rotate_dynamic_upi_session(offer, force_new=force_flag)
    return JsonResponse({
        'ok': True,
        'qr_data_uri': dyn_qr['qr_data_uri'],
        'upi_uri': dyn_qr['upi_uri'],
        'upi_app_links': dyn_qr['upi_app_links'],
        'qr_token': dyn_qr['qr_token'],
        'tr_code': dyn_qr['tr_code'],
        'expires_in': dyn_qr['expires_in'],
        'upi_amount': str(dyn_qr['upi_amount']),
    })


def candidate_upi_status_view(request, token):
    """
    JSON polling & instant UTR verification endpoint for the UPI QR checkout page.
    GET: throttled (3s) Gmail IMAP check + dynamic QR expiry signal.
    POST: enforces valid active 5-min `qr_token`, saves 12-digit UTR & screenshot, and triggers alerts.
    """
    import time as _time
    from django.core.cache import cache as _dj_cache

    offer = get_object_or_404(PaymentOffer, offer_token=token)
    if offer.is_expired:
        return JsonResponse({'paid': False, 'expired': True, 'status': offer.status, 'message': 'Offer link has expired.'}, status=410)

    utr_submitted = ''
    screenshot_uploaded_url = ''
    if request.method == 'POST' and offer.status != 'paid':
        attempt_key = f"korlance_utr_attempts:{offer.id}"
        attempts = int(_dj_cache.get(attempt_key, 0) or 0)
        if attempts >= 5:
            return JsonResponse({
                'paid': False,
                'ok': False,
                'error': 'Too many UTR attempts. Please wait 15 minutes or contact support with your payment screenshot.',
            }, status=429)

        body_json = {}
        if request.body and 'multipart/form-data' not in (request.META.get('CONTENT_TYPE') or ''):
            try:
                body_json = json.loads(request.body.decode('utf-8')) or {}
            except Exception:
                body_json = {}

        raw_qr_token = (request.POST.get('qr_token') or body_json.get('qr_token') or '').strip()
        qr_ok, qr_reason, qr_err = verify_dynamic_qr_token(offer, raw_qr_token)
        if not qr_ok:
            fresh = get_or_rotate_dynamic_upi_session(offer, force_new=True)
            status_http = 403 if qr_reason == 'tampered' else 409
            return JsonResponse({
                'paid': False,
                'ok': False,
                'qr_expired': (qr_reason != 'tampered'),
                'qr_tampered': (qr_reason == 'tampered'),
                'error': qr_err,
                'fresh_qr': {
                    'qr_data_uri': fresh['qr_data_uri'],
                    'upi_uri': fresh['upi_uri'],
                    'upi_app_links': fresh['upi_app_links'],
                    'qr_token': fresh['qr_token'],
                    'tr_code': fresh['tr_code'],
                    'expires_in': fresh['expires_in'],
                },
            }, status=status_http)

        raw_utr = request.POST.get('upi_utr') or body_json.get('upi_utr', '')

        ok_utr, clean_utr, utr_err = validate_upi_utr(raw_utr, offer=offer)
        if not ok_utr:
            _dj_cache.set(attempt_key, attempts + 1, timeout=900)
            return JsonResponse({'paid': False, 'ok': False, 'error': utr_err}, status=400)

        uploaded_shot = request.FILES.get('upi_screenshot')
        if uploaded_shot:
            ok_img, opt_file, img_err = validate_and_optimize_payment_screenshot(uploaded_shot, prefix=f"offer_{offer.id}")
            if not ok_img:
                return JsonResponse({'paid': False, 'ok': False, 'error': img_err}, status=400)
            if offer.upi_screenshot:
                try:
                    offer.upi_screenshot.delete(save=False)
                except Exception:
                    pass
            offer.upi_screenshot.save(opt_file.name, opt_file, save=False)

        _dj_cache.set(attempt_key, attempts + 1, timeout=900)
        utr_submitted = clean_utr
        offer.upi_utr = utr_submitted
        update_cols = ['upi_utr', 'updated_at']
        if uploaded_shot:
            update_cols.append('upi_screenshot')
        offer.save(update_fields=update_cols)
        if offer.upi_screenshot:
            try:
                screenshot_uploaded_url = offer.upi_screenshot.url
            except Exception:
                screenshot_uploaded_url = ''

    checked = False
    msg = ''
    rejected_utr = None
    if offer.status != 'paid':
        throttle = 0 if request.method == 'POST' else 3
        checked, _, msg = verify_upi_payments_via_gmail(throttle_seconds=throttle)
        offer.refresh_from_db()
        if request.method == 'POST' and offer.status != 'paid' and len(utr_submitted) == 12:
            from django.core.cache import cache as _dj_cache
            _dj_cache.delete(f"korlance_upi_rejected:{offer.id}")
            try:
                send_admin_utr_submitted_alert(
                    offer,
                    utr_submitted,
                    base_url=_base_url(request),
                    screenshot_url=screenshot_uploaded_url,
                )
            except Exception:
                pass
        else:
            from django.core.cache import cache as _dj_cache
            rejected_utr = _dj_cache.get(f"korlance_upi_rejected:{offer.id}")

    from payments.whatsapp_service import build_whatsapp_payment_share_url, format_whatsapp_display

    base_url = _base_url(request).rstrip('/')
    shot_rel = offer.upi_screenshot.url if offer.upi_screenshot else ''
    shot_abs = f"{base_url}{shot_rel}" if (base_url and shot_rel.startswith('/')) else shot_rel
    active_utr = offer.upi_utr or ''
    wa_url = build_whatsapp_payment_share_url(
        payer_name=offer.student.full_name,
        program=offer.student.domain.name if offer.student.domain else 'Internship',
        amount=(offer.upi_amount or offer.current_payable_amount).quantize(Decimal('0.01')),
        utr=active_utr,
        screenshot_abs_url=shot_abs,
    )
    dyn_state = _dj_cache.get(get_dynamic_qr_cache_key(offer.id))
    now_ts = int(_time.time())
    qr_expires_in = max(0, int(dyn_state.get('exp', 0)) - now_ts) if isinstance(dyn_state, dict) else 0
    return JsonResponse({
        'paid': (offer.status == 'paid'),
        'partial_paid': (offer.partial_status == 'partial_paid' and offer.status != 'paid'),
        'partial_status': offer.partial_status,
        'partial_requested_amount': str(offer.partial_requested_amount or ''),
        'current_payable': str((offer.upi_amount or offer.current_payable_amount).quantize(Decimal('0.01'))),
        'remaining_amount': str(offer.remaining_amount),
        'amount_paid_so_far': str((offer.amount_paid_so_far or Decimal('0.00')).quantize(Decimal('0.01'))),
        'rejected': bool(rejected_utr) and offer.status != 'paid',
        'rejected_utr': rejected_utr or '',
        'expired': False,
        'qr_expired': (offer.status != 'paid' and qr_expires_in <= 0),
        'qr_expires_in': qr_expires_in,
        'checked': checked,
        'status': offer.status,
        'upi_utr': active_utr,
        'screenshot_url': shot_rel,
        'whatsapp_share_url': wa_url,
        'whatsapp_display': format_whatsapp_display(),
        'message': msg,
        'redirect_url': f"/offer/{offer.offer_token}/welcome/",
    })


@never_cache
def upi_admin_quick_action_view(request, signed_token):
    """
    Mobile-friendly 1-tap Approve / Reject confirmation page opened from the admin's
    personal Gmail alert on iPhone (supports both PaymentOffer and CourseEnrollment).
    GET shows a clean confirm button (immune to email link-preview scanners).
    POST performs the actual Approve or Reject action and updates payer polling immediately.
    """
    from django.core.cache import cache as _dj_cache
    from portal.models import CourseEnrollment
    from portal.services import send_enrollment_confirmation_email

    data, err = verify_upi_admin_action_token(signed_token)
    if err or not data:
        return render(request, 'admin_portal/upi_quick_action.html', {
            'error': err or 'Invalid link.',
        }, status=400)

    utr = data.get('utr', '')
    action = data.get('action', '')
    done_message = ''
    done_type = ''

    if 'enrollment_id' in data:
        enrollment = get_object_or_404(CourseEnrollment.objects.select_related('course'), id=data['enrollment_id'])
        amt = Decimal(str(enrollment.amount)).quantize(Decimal('0.01'))
        if enrollment.status == 'paid':
            done_message = f"Already approved & marked Paid ({enrollment.razorpay_payment_id})."
            done_type = 'success'
        elif request.method == 'POST':
            if action == 'approve':
                if utr:
                    ok_utr, _, utr_err = validate_upi_utr(utr, enrollment=enrollment)
                    if not ok_utr:
                        done_message = utr_err or "This UTR has already been processed."
                        done_type = 'warning'
                if not done_message:
                    _dj_cache.delete(f"korlance_enroll_upi_rejected:{enrollment.id}")
                    ref_id = f"UPI:{utr}"[:100] if utr else f"UPI:admin:{enrollment.id}"[:100]
                    enrollment.mark_paid(
                        payment_id=ref_id,
                        signature='upi_admin_approve',
                        payload={
                            'payment_method': 'upi_auto',
                            'utr': utr,
                            'approved_via': 'signed_email_1tap',
                        },
                    )
                    try:
                        if not enrollment.confirmation_sent:
                            send_enrollment_confirmation_email(enrollment, base_url=_base_url(request))
                        send_admin_enrollment_upi_verified_alert(enrollment)
                    except Exception:
                        pass
                    done_message = f"Approved! {enrollment.name} (₹{amt}) verified. Their screen will redirect to the Official Receipt in 2–3 seconds."
                    done_type = 'success'
            elif action == 'reject':
                _dj_cache.set(f"korlance_enroll_upi_rejected:{enrollment.id}", utr or 'unknown', timeout=1800)
                done_message = f"Marked as Not Received for {enrollment.name}. Their screen will show Payment Not Confirmed with a Re-initiate button."
                done_type = 'danger'

        return render(request, 'admin_portal/upi_quick_action.html', {
            'enrollment': enrollment,
            'payer_name': enrollment.name,
            'payer_email': enrollment.email,
            'program_label': enrollment.course.title,
            'screenshot_url': enrollment.upi_screenshot.url if enrollment.upi_screenshot else '',
            'amt': amt,
            'utr': utr,
            'action': action,
            'done_message': done_message,
            'done_type': done_type,
        })

    offer = get_object_or_404(PaymentOffer.objects.select_related('student', 'student__domain'), id=data['offer_id'])
    amt = (offer.upi_amount or offer.current_payable_amount).quantize(Decimal('0.01'))

    if offer.status == 'paid':
        done_message = f"Already approved & marked Paid ({offer.upi_utr or offer.razorpay_payment_id})."
        done_type = 'success'
    elif request.method == 'POST':
        if action == 'approve':
            if utr:
                ok_utr, _, utr_err = validate_upi_utr(utr, offer=offer)
                if not ok_utr:
                    done_message = utr_err or "This UTR has already been processed."
                    done_type = 'warning'
            if not done_message:
                _dj_cache.delete(f"korlance_upi_rejected:{offer.id}")
                offer.mark_paid_from_upi(
                    utr=utr or offer.upi_utr,
                    source='iphone_admin_approve',
                    payload={'utr': utr, 'approved_via': 'signed_email_1tap'},
                )
                try:
                    send_admin_upi_verified_alert(offer)
                except Exception:
                    pass
                done_message = f"Approved! {offer.student.full_name} (₹{amt}) verified. Their screen will update in 2–3 seconds."
                done_type = 'success'
        elif action == 'reject':
            _dj_cache.set(f"korlance_upi_rejected:{offer.id}", utr or 'unknown', timeout=1800)
            invalidate_dynamic_upi_session(offer.id)
            done_message = f"Marked as Not Received for {offer.student.full_name}. Their screen will show Payment Not Confirmed with a Re-initiate button."
            done_type = 'danger'

    return render(request, 'admin_portal/upi_quick_action.html', {
        'offer': offer,
        'student': offer.student,
        'payer_name': offer.student.full_name,
        'payer_email': offer.student.email,
        'screenshot_url': offer.upi_screenshot.url if offer.upi_screenshot else '',
        'amt': amt,
        'utr': utr,
        'action': action,
        'done_message': done_message,
        'done_type': done_type,
    })


@csrf_exempt
@require_POST
def youpi_webhook_view(request):
    """
    Optional YouPI-PG compatible signed webhook receiver (`X-Gateway-Signature`).
    Allows an external YouPI-PG instance to mark matching Auto-UPI offers as Paid.
    """
    webhook_secret = (
        os.environ.get('YOUPI_WEBHOOK_SECRET', '').strip()
        or SystemSetting.get_value('YOUPI_WEBHOOK_SECRET', '').strip()
    )
    if not webhook_secret:
        return JsonResponse({'ok': False, 'error': 'YouPI webhook secret not configured.'}, status=503)

    sig_header = request.headers.get('X-Gateway-Signature', '') or request.META.get('HTTP_X_GATEWAY_SIGNATURE', '')
    if not verify_youpi_webhook_signature(request.body, sig_header, webhook_secret):
        return JsonResponse({'ok': False, 'error': 'Invalid webhook signature.'}, status=403)

    try:
        payload = json.loads(request.body.decode('utf-8'))
    except Exception:
        return JsonResponse({'ok': False, 'error': 'Invalid JSON payload.'}, status=400)

    status_val = str(payload.get('status') or payload.get('event') or '').lower()
    if status_val not in ('paid', 'completed', 'success', 'payment.paid', 'payment.completed'):
        return JsonResponse({'ok': True, 'ignored': True, 'status': status_val})

    raw_amt = payload.get('amount')
    utr = str(payload.get('utr') or payload.get('reference') or payload.get('transaction_id') or '').strip()
    offer_token = str(payload.get('order_id') or payload.get('merchant_order_id') or '').strip()

    offer = None
    if offer_token:
        offer = PaymentOffer.objects.filter(offer_token=offer_token).first()
    if not offer and raw_amt is not None:
        try:
            amt_dec = Decimal(str(raw_amt)).quantize(Decimal('0.01'))
            offer = PaymentOffer.objects.filter(
                payment_method='upi_auto',
                status__in=('not_sent', 'sent', 'opened', 'failed'),
                upi_amount=amt_dec,
            ).first()
        except Exception:
            offer = None

    if offer and offer.status != 'paid':
        offer.mark_paid_from_upi(utr=utr, source='youpi_webhook', payload=payload)
        try:
            send_admin_upi_verified_alert(offer)
        except Exception:
            pass
        return JsonResponse({'ok': True, 'verified': True, 'offer_id': offer.id})

    return JsonResponse({'ok': True, 'verified': False})


@csrf_exempt
@require_POST
def razorpay_webhook_view(request):
    """
    Verified Razorpay Webhook receiver.
    Marks PaymentOffer as Paid ONLY after constant-time HMAC-SHA256 signature verification.
    """
    secret = (
        os.environ.get('RAZORPAY_WEBHOOK_SECRET', '').strip()
        or SystemSetting.get_value('RAZORPAY_WEBHOOK_SECRET', '').strip()
    )
    signature = request.META.get('HTTP_X_RAZORPAY_SIGNATURE', '')
    if not verify_razorpay_webhook_signature(request.body, signature, secret):
        return HttpResponse('Invalid Razorpay signature', status=403)

    try:
        payload = json.loads(request.body.decode('utf-8'))
    except Exception:
        return HttpResponse('Invalid JSON payload', status=400)

    event = payload.get('event', '')
    if event not in ('payment_link.paid', 'payment.captured', 'order.paid'):
        return JsonResponse({'status': 'ignored', 'event': event})

    pl_entity = ((payload.get('payload') or {}).get('payment_link') or {}).get('entity') or {}
    pay_entity = ((payload.get('payload') or {}).get('payment') or {}).get('entity') or {}

    plink_id = pl_entity.get('id', '')
    short_url = pl_entity.get('short_url', '')
    payment_id = pay_entity.get('id', '') or pl_entity.get('payment_id', '')
    notes = pl_entity.get('notes') or pay_entity.get('notes') or {}
    offer_token = notes.get('offer_token', '') if isinstance(notes, dict) else ''
    enrollment_token = notes.get('enrollment_token', '') if isinstance(notes, dict) else ''
    order_id = pay_entity.get('order_id', '') or ((payload.get('payload') or {}).get('order') or {}).get('entity', {}).get('id', '')
    cust_email = ((pl_entity.get('customer') or {}).get('email') or pay_entity.get('email') or '').strip().lower()
    paid_paise = pay_entity.get('amount') if pay_entity.get('amount') is not None else pl_entity.get('amount_paid')
    paid_currency = str(pay_entity.get('currency') or pl_entity.get('currency') or 'INR').strip().upper()

    # Check CourseEnrollment webhook match first if order_id / enrollment_token present
    from portal.models import CourseEnrollment
    from portal.services import send_enrollment_confirmation_email
    course_enrollment = None
    if enrollment_token:
        course_enrollment = CourseEnrollment.objects.filter(enrollment_token=enrollment_token).first()
    if not course_enrollment and order_id:
        course_enrollment = CourseEnrollment.objects.filter(razorpay_order_id=order_id).first()
    if course_enrollment:
        expected_paise = int((course_enrollment.amount * Decimal('100')).quantize(Decimal('1')))
        expected_cur = (course_enrollment.currency or 'INR').upper()
        if paid_currency != expected_cur or (paid_paise is not None and int(paid_paise) < expected_paise):
            return JsonResponse({'status': 'amount_or_currency_mismatch'}, status=400)
        already_emailed = course_enrollment.confirmation_sent
        course_enrollment.mark_paid(payment_id=payment_id or course_enrollment.razorpay_payment_id, payload=payload)
        if not already_emailed:
            send_enrollment_confirmation_email(course_enrollment)
        return JsonResponse({'status': 'verified_course_enrollment_paid', 'enrollment_id': course_enrollment.id})

    offer = None
    if offer_token:
        offer = PaymentOffer.objects.filter(offer_token=offer_token).first()
    if not offer and plink_id:
        offer = PaymentOffer.objects.filter(razorpay_payment_link_id=plink_id).first()
    if not offer and short_url:
        offer = PaymentOffer.objects.filter(razorpay_link__icontains=short_url.rstrip('/').split('/')[-1]).first()
    if not offer and cust_email and paid_paise is not None:
        expected_rupees = (Decimal(str(int(paid_paise))) / Decimal('100')).quantize(Decimal('0.01'))
        offer = PaymentOffer.objects.filter(
            student__email=cust_email,
            discounted_price=expected_rupees,
        ).exclude(status='paid').first()

    if not offer:
        return JsonResponse({'status': 'no_matching_offer'})

    expected_offer_paise = int((offer.discounted_price * Decimal('100')).quantize(Decimal('1')))
    if paid_currency != 'INR' or (paid_paise is not None and int(paid_paise) < expected_offer_paise):
        return JsonResponse({'status': 'amount_or_currency_mismatch'}, status=400)

    offer.mark_paid_from_razorpay(payment_id=payment_id, payment_link_id=plink_id, payload=payload)
    return JsonResponse({'status': 'verified_paid', 'offer_id': offer.id})


# ==================== Dedicated 6-Month Internship Offer Letter Console & PDF ====================

def _parse_iso_date(raw_val):
    val = (raw_val or '').strip()
    if not val:
        return None
    try:
        return datetime.strptime(val, '%Y-%m-%d').date()
    except ValueError:
        return None


def _build_letter_ctx(offer, source_params=None):
    defaults = build_offer_letter_defaults(offer)
    params = source_params or {}
    start_d = _parse_iso_date(params.get('start_date')) or defaults['start_date']
    end_d = _parse_iso_date(params.get('end_date')) or defaults['end_date']
    issue_d = _parse_iso_date(params.get('issue_date')) or defaults['issue_date']
    offer_code = (params.get('offer_code') or '').strip() or defaults['offer_code']
    position = (params.get('position') or '').strip() or defaults['position']
    candidate_name = (params.get('candidate_name') or '').strip() or offer.student.full_name
    try:
        stipend = int(params.get('stipend_monthly') or defaults['stipend_monthly'] or 15000)
        if stipend < 0:
            stipend = 15000
    except (ValueError, TypeError):
        stipend = 15000

    tools_bundle = defaults['tools_bundle']
    return {
        'candidate_name': candidate_name,
        'offer_code': offer_code,
        'position': position,
        'domain_short': tools_bundle['domain_short'],
        'start_date': start_d,
        'end_date': end_d,
        'issue_date': issue_d,
        'start_date_iso': start_d.strftime('%Y-%m-%d'),
        'end_date_iso': end_d.strftime('%Y-%m-%d'),
        'issue_date_iso': issue_d.strftime('%Y-%m-%d'),
        'start_date_str': start_d.strftime('%d %B %Y'),
        'end_date_str': end_d.strftime('%d %B %Y'),
        'issue_date_str': issue_d.strftime('%d %B %Y'),
        'stipend_monthly': stipend,
        'tools_featured_5': tools_bundle['tools_featured_5'],
        'tools_all_10': tools_bundle['tools_all_10'],
        'tools_bundle': tools_bundle,
    }


@never_cache
def candidate_payment_welcome_view(request, token):
    """
    Dedicated 3D Welcome & Onboarding page shown after payment verification.
    Never exposes Offer Letter download until Admin explicitly releases it.
    """
    offer = get_object_or_404(PaymentOffer.objects.select_related('student', 'student__domain'), offer_token=token)
    if offer.is_expired:
        return HttpResponse(
            "This offer link has expired. Please contact Blue Origin admissions support for an updated link.",
            status=410,
        )
    if offer.status != 'paid' and offer.partial_status != 'partial_paid':
        return redirect('payments:candidate_offer', token=offer.offer_token)

    resp = render(request, 'student/candidate_welcome.html', {
        'offer': offer,
        'student': offer.student,
        'domain': offer.student.domain,
        'paid_amount': (offer.amount_paid_so_far or offer.upi_amount or offer.discounted_price).quantize(Decimal('0.01')),
        'is_partial': (offer.status != 'paid' and offer.partial_status == 'partial_paid'),
        'remaining_amount': offer.remaining_amount,
    })
    resp['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    resp['Pragma'] = 'no-cache'
    resp['Expires'] = '0'
    return resp


def candidate_offer_letter_view(request, token):
    """
    Disabled public/candidate Offer Letter portal endpoint (/offer/<token>/letter/).
    Offer Letters can ONLY be previewed, downloaded, and emailed by Admins inside /thuu/.
    """
    get_object_or_404(PaymentOffer, offer_token=token)
    return HttpResponse(
        "Offer Letters cannot be viewed or downloaded from the candidate portal. Your official Offer Letter will only be sent directly by BLUE ORIGIN Administration to your registered email.",
        status=403,
    )


@user_passes_test(is_admin, login_url='admin_dashboard:login')
def admin_offer_letters_view(request, offer_id=None):
    """
    Dedicated Admin Offer Letter Console & Editor Page (/admin/offer-letters/).
    Allows searching candidates, editing Start Date / End Date (+6 months, 45 days training included),
    Offer ID, Position, Stipend (Rs. 15,000/-), previewing the exact 3-page template, and exporting PDF.
    """
    q = (request.GET.get('q') or '').strip()

    if request.method == 'POST':
        action = (request.POST.get('action') or '').strip()
        if action == 'create_offer_for_student':
            sid = request.POST.get('student_id')
            student = get_object_or_404(Student, id=sid)
            existing = student.payment_offers.first()
            if not existing:
                defaults = build_offer_letter_defaults(None)
                existing = PaymentOffer.objects.create(
                    student=student,
                    razorpay_link='https://rzp.io/l/korlance',
                    actual_price=Decimal('7999.00'),
                    discounted_price=Decimal('4999.00'),
                    internship_start_date=defaults['start_date'],
                    internship_end_date=defaults['end_date'],
                    offer_issue_date=defaults['issue_date'],
                    stipend_monthly=15000,
                )
            sync_payment_record_for_offer(existing)
            sync_offer_letter_record_from_offer(existing)
            return redirect('admin_dashboard:offer_letter_detail', offer_id=existing.id)

        if action == 'save_offer_dates':
            target_id = request.POST.get('offer_id') or offer_id
            target_offer = get_object_or_404(PaymentOffer.objects.select_related('student', 'student__domain'), id=target_id)
            start_d = _parse_iso_date(request.POST.get('start_date'))
            end_d = _parse_iso_date(request.POST.get('end_date'))
            issue_d = _parse_iso_date(request.POST.get('issue_date'))
            if start_d and end_d and end_d < start_d:
                messages.error(request, "End Date cannot be earlier than Start Date.")
                return redirect('admin_dashboard:offer_letter_detail', offer_id=target_offer.id)

            if start_d:
                target_offer.internship_start_date = start_d
            if end_d:
                target_offer.internship_end_date = end_d
            if issue_d:
                target_offer.offer_issue_date = issue_d
            code_val = (request.POST.get('offer_code') or '').strip()
            pos_val = (request.POST.get('position') or '').strip()
            if code_val:
                target_offer.offer_code = code_val[:40]
            if pos_val:
                target_offer.offer_position = pos_val[:150]
            try:
                stip_val = int(request.POST.get('stipend_monthly') or 15000)
                if stip_val >= 0:
                    target_offer.stipend_monthly = stip_val
            except (ValueError, TypeError):
                pass
            target_offer.save()
            sync_offer_letter_record_from_offer(target_offer, _build_letter_ctx(target_offer))
            messages.success(request, f"Saved 6-Month Offer Letter schedule for {target_offer.student.full_name}.")
            return redirect('admin_dashboard:offer_letter_detail', offer_id=target_offer.id)

    offers_qs = PaymentOffer.objects.select_related('student', 'student__domain').order_by('-updated_at', '-id')
    if q:
        offers_qs = offers_qs.filter(
            Q(student__full_name__icontains=q)
            | Q(student__email__icontains=q)
            | Q(offer_code__icontains=q)
            | Q(student__domain__name__icontains=q)
        )
    offers_list = list(offers_qs[:60])

    selected_offer = None
    if offer_id is not None:
        selected_offer = get_object_or_404(PaymentOffer.objects.select_related('student', 'student__domain'), id=offer_id)
    elif offers_list:
        selected_offer = offers_list[0]

    letter = _build_letter_ctx(selected_offer, request.GET) if selected_offer else None
    students_without_offer = list(
        Student.objects.filter(payment_offers__isnull=True).select_related('domain').order_by('-created_at')[:80]
    )

    return render(request, 'admin_portal/offer_letters.html', {
        'offers': offers_list,
        'selected_offer': selected_offer,
        'letter': letter,
        'q': q,
        'students_without_offer': students_without_offer,
    })


@user_passes_test(is_admin, login_url='admin_dashboard:login')
def admin_offer_letter_pdf_view(request, offer_id):
    """Download exact 3-page BLUE ORIGIN Internship Offer Letter PDF from Admin console."""
    offer = get_object_or_404(PaymentOffer.objects.select_related('student', 'student__domain'), id=offer_id)
    letter = _build_letter_ctx(offer, request.GET)
    sync_offer_letter_record_from_offer(offer, letter, increment_pdf=True)
    pdf_bytes = generate_offer_letter_pdf_bytes(letter)
    safe_name = ''.join(ch if ch.isalnum() else '_' for ch in offer.student.full_name).strip('_') or 'Candidate'
    resp = HttpResponse(pdf_bytes, content_type='application/pdf')
    resp['Content-Disposition'] = f'attachment; filename="BlueOrigin_Offer_Letter_{safe_name}.pdf"'
    return resp
