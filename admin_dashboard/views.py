"""
Admin Dashboard Views for KORLANCE Online Examination Platform
Enterprise Management Portal for:
- Executive Analytics & Chart.js Metrics
- Student Management & Answer Key Review
- Excel Upload & Validation Preview
- Batch Examination Invitation Emails
- Proctoring Incident Monitoring & Resolution
- Question Bank CRUD & Excel Import/Export
- Domain Management
- Consolidated Excel Report Export & Email to Admin
- SMTP & System Settings
"""

import os
import re
import calendar
from decimal import Decimal
from datetime import datetime, date, timedelta
from collections import defaultdict
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.forms import modelform_factory
from django.core.paginator import Paginator
from django.http import HttpResponse, JsonResponse
from django.urls import reverse
from django.db.models import Count, Avg, Q, Sum
from django.utils import timezone
from django.views.decorators.http import require_POST
from core.models import SystemSetting
from core.security import (
    build_safe_base_url,
    extract_client_ip,
    is_rate_limited,
    is_sensitive_setting_key,
    record_rate_hit,
    reset_rate_limit,
    safe_redirect_target,
)
from students.models import Student
from domains.models import Domain
from questions.models import Question
from examinations.models import ExaminationAttempt, StudentAnswer
from results.models import ExaminationResult
from proctoring.models import ProctoringLog
from email_service.models import EmailDeliveryLog
from payments.models import PaymentOffer
from portal.models import Course, CourseEnrollment, InternshipLead
from email_service.mailer import (
    send_invitation_email,
    send_admin_report_email,
    send_round2_interview_email,
    send_round3_telephonic_email,
    run_email_batch,
)
from admin_dashboard.excel_service import (
    validate_and_preview_excel_upload,
    import_validated_students,
    generate_consolidated_report,
    generate_google_sheets_csv,
    generate_telephonic_interview_report,
)

INTERVIEWER_CHOICES = [
    'BAJI SHAIK',
    'KARTHIK',
    'HIMA VARSHITHA',
    'MERCY',
    'DUSHYANTH',
    'PRANAV',
    'ABHINA',
]

def is_admin(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)


def _is_ajax(request):
    return (
        request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        or 'application/json' in request.META.get('HTTP_ACCEPT', '')
    )

# ==================== Authentication ====================

def admin_login_view(request):
    """
    Dedicated corporate login page for administrators with brute-force lockout protection.
    """
    if request.user.is_authenticated and request.user.is_staff:
        return redirect('admin_dashboard:dashboard')

    if request.method == 'POST':
        username_or_email = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        client_ip = extract_client_ip(request) or 'anon'
        acct_rl = f"{client_ip}:{username_or_email.lower()[:48]}"

        if is_rate_limited('admin_login_ip', client_ip, limit=12) or is_rate_limited('admin_login_acct', acct_rl, limit=6):
            messages.error(request, "Too many failed administrator login attempts. Please wait 10 minutes before trying again.")
            return render(request, 'admin_portal/login.html', status=429)

        # Support login via email or username
        user = authenticate(request, username=username_or_email, password=password)
        if not user and '@' in username_or_email:
            try:
                user_obj = User.objects.get(email=username_or_email)
                user = authenticate(request, username=user_obj.username, password=password)
            except User.DoesNotExist:
                user = None

        if user and user.is_staff:
            import time
            reset_rate_limit('admin_login_ip', client_ip)
            reset_rate_limit('admin_login_acct', acct_rl)
            login(request, user)
            now_ts = time.time()
            request.session['admin_login_time'] = now_ts
            request.session['admin_last_activity'] = now_ts
            request.session.set_expiry(1800)  # 30-minute sliding inactivity expiry
            messages.success(request, f"Welcome back, {user.first_name or user.username}!")
            return redirect('admin_dashboard:dashboard')
        else:
            record_rate_hit('admin_login_ip', client_ip, window_seconds=600)
            record_rate_hit('admin_login_acct', acct_rl, window_seconds=600)
            messages.error(request, "Invalid administrator credentials or unauthorized account.")

    if request.GET.get('timeout'):
        messages.warning(request, "Your administrator session has reached the 30-minute security limit. Please log in again to continue.")

    return render(request, 'admin_portal/login.html')

def admin_logout_view(request):
    logout(request)
    messages.info(request, "You have been securely logged out of the administrator portal.")
    return redirect('admin_dashboard:login')

# ==================== Executive Dashboard ====================

@user_passes_test(is_admin, login_url='admin_dashboard:login')
def dashboard_view(request):
    """
    Executive dashboard with KPI metric cards, Chart.js visualizations,
    and recent activity tables.
    """
    total_students = Student.objects.count()
    invitations_sent = Student.objects.filter(invitation_sent=True).count()
    total_attempts = ExaminationAttempt.objects.count()
    completed_exams = ExaminationResult.objects.count()
    pending_exams = total_students - completed_exams
    not_attempted_count = Student.objects.filter(results__isnull=True).count()

    # Paid vs All Data metrics
    paid_count = Student.objects.filter(is_paid=True).count()
    unpaid_count = max(0, total_students - paid_count)
    paid_percentage = round((paid_count / total_students * 100), 1) if total_students > 0 else 0.0
    unpaid_percentage = round(100.0 - paid_percentage, 1) if total_students > 0 else 100.0

    # Category counts
    cat1_count = ExaminationResult.objects.filter(category_code=1).count()
    cat2_count = ExaminationResult.objects.filter(category_code=2).count()
    cat3_count = ExaminationResult.objects.filter(category_code=3).count()

    # Average score
    avg_marks = ExaminationResult.objects.aggregate(avg=Avg('total_marks_obtained'))['avg'] or 0.0

    # Proctoring incidents
    total_incidents = ProctoringLog.objects.count()
    unreviewed_incidents = ProctoringLog.objects.filter(reviewed=False).count()

    # Domain breakdown
    domain_stats = Domain.objects.annotate(
        student_count=Count('students'),
        completed_count=Count('students__results')
    ).order_by('-completed_count')[:10]

    domain_labels = [d.name.split('(')[0].strip() for d in domain_stats]
    domain_counts = [d.completed_count for d in domain_stats]

    today = timezone.localdate()
    # Dashboard candidate submissions restricted to Today's candidates only
    recent_results = ExaminationResult.objects.filter(created_at__date=today).select_related('student', 'domain').order_by('-created_at')
    today_completed_count = recent_results.count()
    recent_incidents = ProctoringLog.objects.filter(timestamp__date=today).select_related('student', 'attempt').order_by('-timestamp')[:8]
    if not recent_incidents.exists():
        recent_incidents = ProctoringLog.objects.select_related('student', 'attempt').order_by('-timestamp')[:6]
    completed_candidates = Student.objects.filter(results__created_at__date=today).select_related('domain').prefetch_related('results').order_by('-results__created_at').distinct()[:50]

    # Portal Leads, Course Enrollments & Revenue Metrics
    total_leads = InternshipLead.objects.count()
    new_leads_count = InternshipLead.objects.filter(lead_status='new').count()
    total_enrollments = CourseEnrollment.objects.count()
    paid_enrollments_count = CourseEnrollment.objects.filter(status='paid').count()
    course_revenue_inr = float(
        CourseEnrollment.objects.filter(status='paid').aggregate(s=Sum('amount'))['s'] or 0
    )
    offer_revenue_inr = float(
        PaymentOffer.objects.filter(status='paid').aggregate(s=Sum('discounted_price'))['s'] or 0
    )
    total_revenue_inr = round(course_revenue_inr + offer_revenue_inr, 2)

    lead_domain_map = defaultdict(int)
    for dom in InternshipLead.objects.values_list('preferred_domain', flat=True):
        lead_domain_map[dom or 'General'] += 1
    lead_domain_labels = list(lead_domain_map.keys())[:8] or ['No Leads Yet']
    lead_domain_counts = list(lead_domain_map.values())[:8] or [0]

    course_rev_map = defaultdict(float)
    for enr in CourseEnrollment.objects.filter(status='paid').select_related('course'):
        course_rev_map[enr.course.title] += float(enr.amount or 0)
    if not course_rev_map:
        for c in Course.objects.filter(is_active=True).order_by('display_order')[:6]:
            course_rev_map[c.title] = 0.0

    context = {
        'today': today,
        'today_completed_count': today_completed_count,
        'total_students': total_students,
        'invitations_sent': invitations_sent,
        'total_attempts': total_attempts,
        'completed_exams': completed_exams,
        'pending_exams': max(0, pending_exams),
        'not_attempted_count': not_attempted_count,
        'paid_count': paid_count,
        'unpaid_count': unpaid_count,
        'paid_percentage': paid_percentage,
        'unpaid_percentage': unpaid_percentage,
        'cat1_count': cat1_count,
        'cat2_count': cat2_count,
        'cat3_count': cat3_count,
        'avg_marks': round(avg_marks, 1),
        'total_incidents': total_incidents,
        'unreviewed_incidents': unreviewed_incidents,
        'domain_labels_json': domain_labels,
        'domain_counts_json': domain_counts,
        'recent_results': recent_results,
        'recent_incidents': recent_incidents,
        'completed_candidates': completed_candidates,
        'total_leads': total_leads,
        'new_leads_count': new_leads_count,
        'total_enrollments': total_enrollments,
        'paid_enrollments_count': paid_enrollments_count,
        'course_revenue_inr': round(course_revenue_inr, 2),
        'total_revenue_inr': total_revenue_inr,
        'lead_domain_labels_json': lead_domain_labels,
        'lead_domain_counts_json': lead_domain_counts,
        'course_rev_labels_json': list(course_rev_map.keys())[:8],
        'course_rev_values_json': [round(v, 2) for v in course_rev_map.values()][:8],
    }
    return render(request, 'admin_portal/dashboard.html', context)

# ==================== Student Management ====================

def _not_attempted_students_qs():
    """Return queryset of candidates without a completed examination result."""
    return Student.objects.filter(results__isnull=True)


def _auto_submitted_students_qs():
    """Return distinct queryset of candidates whose exam was auto-submitted."""
    return Student.objects.filter(
        results__isnull=False,
        exam_attempts__submission_type__in=('auto_cheating', 'proctor_disqualified', 'auto_timer')
    ).distinct()


@user_passes_test(is_admin, login_url='admin_dashboard:login')
def students_view(request):
    """
    Search, filter, inspect, and bulk manage registered candidates.
    Supports deleting today's entries, not-attempted, auto-submitted, or all entries.
    """
    today = timezone.localdate()

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'delete_today':
            today_qs = Student.objects.filter(created_at__date=today)
            cnt = today_qs.count()
            today_qs.delete()
            messages.success(request, f"Successfully deleted {cnt} candidate entries registered/imported today.")
            return redirect('admin_dashboard:students')
        elif action == 'delete_not_attempted':
            not_attempted_qs = _not_attempted_students_qs()
            cnt = not_attempted_qs.count()
            not_attempted_qs.delete()
            messages.success(request, f"Successfully deleted {cnt} Not Attempted candidate(s).")
            return redirect('admin_dashboard:students')
        elif action == 'delete_auto_submitted':
            auto_ids = list(_auto_submitted_students_qs().values_list('id', flat=True))
            cnt = len(auto_ids)
            if auto_ids:
                Student.objects.filter(id__in=auto_ids).delete()
            messages.success(request, f"Successfully deleted {cnt} Auto Submitted candidate(s).")
            return redirect('admin_dashboard:students')
        elif action == 'delete_all':
            cnt = Student.objects.count()
            Student.objects.all().delete()
            messages.success(request, f"Successfully deleted all {cnt} candidate entries from the platform.")
            return redirect('admin_dashboard:students')
        elif action == 'download_not_attempted_excel':
            from admin_dashboard.excel_service import generate_not_attempted_candidates_report
            domain_filter = request.GET.get('domain', '') or request.POST.get('domain', '')
            filepath, count = generate_not_attempted_candidates_report(domain_filter=domain_filter)
            filename = os.path.basename(filepath)
            with open(filepath, 'rb') as f:
                response = HttpResponse(f.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
                response['Content-Disposition'] = f'attachment; filename="{filename}"'
                return response
        elif action == 'download_paid_excel':
            from admin_dashboard.excel_service import generate_paid_candidates_report
            domain_filter = request.GET.get('domain', '') or request.POST.get('domain', '')
            filepath, count = generate_paid_candidates_report(domain_filter=domain_filter)
            filename = os.path.basename(filepath)
            with open(filepath, 'rb') as f:
                response = HttpResponse(f.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
                response['Content-Disposition'] = f'attachment; filename="{filename}"'
                return response
        elif action in ('download_excel', 'download_team_inevitable_excel'):
            from admin_dashboard.excel_service import generate_team_inevitable_report
            domain_filter = request.GET.get('domain', '') or request.POST.get('domain', '')
            filepath = generate_team_inevitable_report(domain_filter=domain_filter)
            filename = "TeamInevitable.xlsx"
            with open(filepath, 'rb') as f:
                response = HttpResponse(f.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
                response['Content-Disposition'] = f'attachment; filename="{filename}"'
                return response

    # Auto-finalize any expired in-progress attempts so candidates never falsely remain in 'In Progress'
    now_time = timezone.now()
    expired_attempts = ExaminationAttempt.objects.filter(status='in_progress', expires_at__lte=now_time).select_related('student', 'domain')
    if expired_attempts.exists():
        from examinations.views import evaluate_and_submit_attempt
        for exp in expired_attempts:
            try:
                evaluate_and_submit_attempt(request, exp, submission_type='auto_timer')
            except Exception:
                pass

    query = request.GET.get('q', '').strip()
    domain_filter = request.GET.get('domain', '')
    status_filter = request.GET.get('status', '')
    category_filter = request.GET.get('category', '')
    picked_filter = request.GET.get('picked', '')
    date_filter = request.GET.get('date', '').strip()
    month_param = request.GET.get('month', '').strip()

    # Day-wise Calendar Filter Logic
    target_date = None
    selected_date_str = ''
    active_date_label = ''
    yesterday_date = today - timedelta(days=1)

    if date_filter == 'today':
        target_date = today
        selected_date_str = today.strftime('%Y-%m-%d')
        active_date_label = f"Today ({today.strftime('%d %b %Y')})"
    elif date_filter == 'yesterday':
        target_date = yesterday_date
        selected_date_str = yesterday_date.strftime('%Y-%m-%d')
        active_date_label = f"Yesterday ({yesterday_date.strftime('%d %b %Y')})"
    elif date_filter:
        try:
            target_date = datetime.strptime(date_filter, '%Y-%m-%d').date()
            selected_date_str = target_date.strftime('%Y-%m-%d')
            if target_date == today:
                active_date_label = f"Today ({today.strftime('%d %b %Y')})"
            elif target_date == yesterday_date:
                active_date_label = f"Yesterday ({yesterday_date.strftime('%d %b %Y')})"
            else:
                active_date_label = target_date.strftime('%d %b %Y')
        except (ValueError, TypeError):
            target_date = None
            selected_date_str = ''
            active_date_label = ''

    # Calendar Month Navigation
    if target_date:
        cal_year = target_date.year
        cal_month = target_date.month
    elif month_param:
        try:
            parts = month_param.split('-')
            cal_year = int(parts[0])
            cal_month = int(parts[1])
        except (ValueError, IndexError):
            cal_year = today.year
            cal_month = today.month
    else:
        cal_year = today.year
        cal_month = today.month

    prev_month_str = f"{cal_year - 1}-12" if cal_month == 1 else f"{cal_year}-{cal_month - 1:02d}"
    next_month_str = f"{cal_year + 1}-01" if cal_month == 12 else f"{cal_year}-{cal_month + 1:02d}"
    current_month_label = datetime(cal_year, cal_month, 1).strftime('%B %Y')

    students = Student.objects.select_related('domain').prefetch_related('results', 'exam_attempts').all()

    # Apply date filter if specified
    if target_date:
        students = students.filter(
            Q(created_at__date=target_date) |
            Q(results__created_at__date=target_date) |
            Q(exam_attempts__started_at__date=target_date)
        ).distinct()

    if query:
        students = students.filter(
            Q(full_name__icontains=query) |
            Q(college_name__icontains=query) |
            Q(email__icontains=query) |
            Q(mobile_number__icontains=query)
        )

    if domain_filter:
        students = students.filter(domain__slug=domain_filter)

    if status_filter in ('completed', 'attempted'):
        students = students.filter(results__isnull=False).distinct()
    elif status_filter == 'auto_submitted':
        auto_ids = _auto_submitted_students_qs().values_list('id', flat=True)
        students = students.filter(id__in=auto_ids)
    elif status_filter in ('pending', 'not_attempted'):
        students = students.filter(results__isnull=True)
    elif status_filter == 'paid':
        students = students.filter(is_paid=True)
    elif status_filter == 'unpaid':
        students = students.filter(is_paid=False)

    if picked_filter:
        students = students.filter(picked_status=picked_filter)

    if category_filter:
        students = students.filter(results__category_code=category_filter)

    # Monthly Calendar Grid Generation for Candidates
    month_students = Student.objects.filter(
        Q(created_at__year=cal_year, created_at__month=cal_month) |
        Q(results__created_at__year=cal_year, results__created_at__month=cal_month)
    ).prefetch_related('results').distinct()

    day_candidates_map = defaultdict(int)
    for s in month_students:
        d = s.created_at.date() if s.created_at else None
        if d and d.year == cal_year and d.month == cal_month:
            day_candidates_map[d] += 1

    cal = calendar.Calendar(firstweekday=0)
    calendar_weeks = []
    for week in cal.monthdayscalendar(cal_year, cal_month):
        week_days = []
        for day_num in week:
            if day_num == 0:
                week_days.append({
                    'day': None,
                    'date_str': '',
                    'count': 0,
                    'is_today': False,
                    'is_selected': False,
                    'has_records': False
                })
            else:
                d_obj = date(cal_year, cal_month, day_num)
                d_str = d_obj.strftime('%Y-%m-%d')
                cnt = day_candidates_map.get(d_obj, 0)
                week_days.append({
                    'day': day_num,
                    'date_str': d_str,
                    'count': cnt,
                    'is_today': (d_obj == today),
                    'is_selected': bool(target_date and d_obj == target_date),
                    'has_records': (cnt > 0)
                })
        calendar_weeks.append(week_days)

    domains = Domain.objects.filter(is_active=True).order_by('name')
    today_candidates_count = Student.objects.filter(created_at__date=today).count()
    yesterday_candidates_count = Student.objects.filter(
        Q(created_at__date=yesterday_date) | Q(results__created_at__date=yesterday_date)
    ).distinct().count()
    total_all_candidates = Student.objects.count()
    not_attempted_count = _not_attempted_students_qs().count()
    attempted_count = Student.objects.filter(results__isnull=False).distinct().count()
    auto_submitted_count = _auto_submitted_students_qs().count()
    paid_count = Student.objects.filter(is_paid=True).count()
    unpaid_count = max(0, total_all_candidates - paid_count)
    paid_percentage = round((paid_count / total_all_candidates * 100), 1) if total_all_candidates > 0 else 0.0
    picked_count = Student.objects.filter(picked_status='picked').count()
    not_picked_count = total_all_candidates - picked_count

    context = {
        'students': students,
        'domains': domains,
        'q': query,
        'selected_domain': domain_filter,
        'selected_status': status_filter,
        'selected_category': category_filter,
        'selected_picked': picked_filter,
        'date_filter': date_filter,
        'selected_date_str': selected_date_str,
        'active_date_label': active_date_label,
        'target_date': target_date,
        'calendar_weeks': calendar_weeks,
        'current_month_label': current_month_label,
        'prev_month_str': prev_month_str,
        'next_month_str': next_month_str,
        'yesterday_date_str': yesterday_date.strftime('%Y-%m-%d'),
        'today_date_str': today.strftime('%Y-%m-%d'),
        'total_found': students.count(),
        'today_candidates_count': today_candidates_count,
        'yesterday_candidates_count': yesterday_candidates_count,
        'total_all_candidates': total_all_candidates,
        'attempted_count': attempted_count,
        'auto_submitted_count': auto_submitted_count,
        'not_attempted_count': not_attempted_count,
        'paid_count': paid_count,
        'unpaid_count': unpaid_count,
        'paid_percentage': paid_percentage,
        'picked_count': picked_count,
        'not_picked_count': not_picked_count,
    }
    return render(request, 'admin_portal/students.html', context)

@user_passes_test(is_admin, login_url='admin_dashboard:login')
def student_detail_view(request, student_id):
    """
    Comprehensive candidate inspection: attempt details, question answers, proctoring violations.
    """
    student = get_object_or_404(Student.objects.select_related('domain'), id=student_id)
    attempt = ExaminationAttempt.objects.filter(student=student).first()
    result = ExaminationResult.objects.filter(student=student).first()
    answers = []
    proctoring_logs = []

    if attempt:
        answers = attempt.answers.select_related('question').order_by('order_index')
        proctoring_logs = attempt.proctoring_logs.all().order_by('-timestamp')

    context = {
        'student': student,
        'attempt': attempt,
        'result': result,
        'answers': answers,
        'proctoring_logs': proctoring_logs,
    }
    return render(request, 'admin_portal/student_detail.html', context)

@user_passes_test(is_admin, login_url='admin_dashboard:login')
@require_POST
def student_delete_view(request, student_id):
    """
    Permanently deletes a student and all associated records (attempts, results, answers, proctoring logs).
    """
    student = get_object_or_404(Student, id=student_id)
    student_name = student.full_name
    student_email = student.email
    student.delete()
    messages.success(request, f"Candidate '{student_name}' ({student_email}) and all associated assessment records have been permanently deleted.")
    
    referer = request.META.get('HTTP_REFERER')
    if referer and 'students/' in referer and str(student_id) in referer:
        return redirect('admin_dashboard:students')
    return redirect(safe_redirect_target(request, referer, reverse('admin_dashboard:students')))

@user_passes_test(is_admin, login_url='admin_dashboard:login')
@require_POST
def toggle_paid_view(request, student_id):
    """
    Toggles candidate payment status (Paid Already / Pay).
    Records payment timestamp paid_at when toggled to Paid.
    """
    student = get_object_or_404(Student, id=student_id)
    student.is_paid = not student.is_paid
    if student.is_paid:
        student.paid_at = timezone.now()
    else:
        student.paid_at = None
    student.save()
    status_label = "Paid Already" if student.is_paid else "Unpaid"
    messages.success(request, f"Payment status for candidate {student.full_name} updated to: {status_label}.")
    return redirect(safe_redirect_target(request, request.META.get('HTTP_REFERER'), reverse('admin_dashboard:students')))

@user_passes_test(is_admin, login_url='admin_dashboard:login')
@require_POST
def update_paid_view(request, student_id):
    """
    Updates pitched / fee amount for a candidate.
    Admin enters a custom amount (e.g. 500, 1200) and clicks the right checkmark button to save.
    """
    student = get_object_or_404(Student, id=student_id)
    amount_raw = request.POST.get('amount', '').strip()
    try:
        amt = Decimal(amount_raw) if amount_raw else Decimal('0.00')
        student.paid_amount = max(Decimal('0.00'), amt)
        student.save(update_fields=['paid_amount'])
        messages.success(request, f"Pitched amount for candidate {student.full_name} saved: ₹{int(student.paid_amount)}.")
    except Exception:
        messages.error(request, "Invalid fee amount entered.")
    
    return redirect(safe_redirect_target(request, request.META.get('HTTP_REFERER'), reverse('admin_dashboard:students')))

@user_passes_test(is_admin, login_url='admin_dashboard:login')
@require_POST
def toggle_picked_view(request, student_id):
    """
    Updates picked status (Picked / Not Picked) for a candidate.
    """
    student = get_object_or_404(Student, id=student_id)
    status_val = request.POST.get('picked_status', '').strip()
    if status_val in ('picked', 'not_picked'):
        student.picked_status = status_val
    else:
        student.picked_status = 'picked' if student.picked_status == 'not_picked' else 'not_picked'
    student.save(update_fields=['picked_status'])
    
    label = "Picked (Green)" if student.picked_status == 'picked' else "Not Picked (Red)"
    messages.success(request, f"Candidate {student.full_name} status updated to: {label}.")
    
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'status': 'ok', 'picked_status': student.picked_status})
        
    return redirect(safe_redirect_target(request, request.META.get('HTTP_REFERER'), reverse('admin_dashboard:students')))

@user_passes_test(is_admin, login_url='admin_dashboard:login')
def student_add_view(request):
    """
    Allows admin to manually register/add a candidate directly from Candidate Management.
    """
    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        college_name = request.POST.get('college_name', '').strip()
        mobile_number = request.POST.get('mobile_number', '').strip()
        email = request.POST.get('email', '').strip().lower()
        domain_id = request.POST.get('domain_id')
        paid_amount_str = request.POST.get('paid_amount', '').strip()
        is_paid = request.POST.get('is_paid') == 'on'
        picked_status = request.POST.get('picked_status', 'not_picked').strip()
        send_round1 = request.POST.get('send_round1_now') == 'on'

        if not full_name or not email or not mobile_number or not domain_id:
            messages.error(request, "Please fill in Candidate Name, Mobile Number, Email ID, and Domain.")
            return redirect('admin_dashboard:students')

        domain = get_object_or_404(Domain, id=domain_id)

        existing = Student.objects.filter(email=email).first()
        if existing:
            messages.warning(request, f"Candidate with email {email} already exists ({existing.full_name}). Record was updated.")
            student = existing
            student.full_name = full_name
            student.college_name = college_name or student.college_name
            student.mobile_number = mobile_number
            student.domain = domain
        else:
            student = Student(
                full_name=full_name,
                college_name=college_name,
                mobile_number=mobile_number,
                email=email,
                domain=domain,
                source='manual_admin',
            )

        if paid_amount_str:
            try:
                amt = Decimal(paid_amount_str)
                student.paid_amount = max(Decimal('0.00'), amt)
                student.is_paid = True
                student.paid_at = timezone.now()
            except Exception:
                pass
        elif is_paid:
            student.is_paid = True
            student.paid_at = timezone.now()

        if picked_status in ('picked', 'not_picked'):
            student.picked_status = picked_status

        student.save()
        messages.success(request, f"Candidate '{student.full_name}' ({student.email}) registered successfully.")

        if send_round1:
            base_url = build_safe_base_url(request)
            try:
                success, msg = send_invitation_email(student, base_url=base_url)
                if success:
                    student.invitation_sent = True
                    student.invitation_sent_at = timezone.now()
                    student.save(update_fields=['invitation_sent', 'invitation_sent_at'])
                    messages.success(request, f"Round 1 Examination invitation email dispatched to {student.email}!")
                else:
                    messages.error(request, f"Failed to send email to {student.email}: {msg}")
            except Exception as e:
                messages.error(request, f"Error sending email: {e}")

        return redirect('admin_dashboard:students')
    return redirect('admin_dashboard:students')

@user_passes_test(is_admin, login_url='admin_dashboard:login')
def student_edit_view(request, student_id):
    """
    Allows admin to edit candidate details (Full Name, College, Mobile, Email, Domain, Picked Status, Paid Amount).
    Crucial when a student entered an incorrect email address during registration.
    """
    student = get_object_or_404(Student, id=student_id)
    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        college_name = request.POST.get('college_name', '').strip()
        mobile_number = request.POST.get('mobile_number', '').strip()
        email = request.POST.get('email', '').strip().lower()
        domain_id = request.POST.get('domain_id')
        picked_status = request.POST.get('picked_status', 'not_picked').strip()
        assigned_interviewer = request.POST.get('assigned_interviewer', '').strip()
        paid_amount_raw = request.POST.get('paid_amount', '').strip()
        is_paid = request.POST.get('is_paid') == 'on'

        if full_name:
            student.full_name = full_name
        if college_name is not None:
            student.college_name = college_name
        if mobile_number:
            student.mobile_number = mobile_number
        if email:
            if email != (student.email or '').strip().lower():
                student.email_failure_reason = ""
            student.email = email
        if domain_id:
            try:
                student.domain = Domain.objects.get(id=domain_id)
            except Domain.DoesNotExist:
                pass
        if picked_status in ('picked', 'not_picked'):
            student.picked_status = picked_status
        student.assigned_interviewer = assigned_interviewer

        if paid_amount_raw:
            try:
                student.paid_amount = Decimal(paid_amount_raw)
                student.is_paid = True
                if not student.paid_at:
                    student.paid_at = timezone.now()
            except Exception:
                pass
        else:
            student.is_paid = is_paid
            if is_paid and not student.paid_at:
                student.paid_at = timezone.now()
            elif not is_paid:
                student.paid_at = None

        student.save()
        messages.success(request, f"Candidate '{student.full_name}' details updated successfully.")

        return redirect(safe_redirect_target(request, request.META.get('HTTP_REFERER'), reverse('admin_dashboard:student_detail', args=[student.id])))

    domains = Domain.objects.filter(is_active=True).order_by('name')
    return render(request, 'admin_portal/student_edit.html', {
        'student': student,
        'domains': domains,
        'interviewer_choices': INTERVIEWER_CHOICES,
    })

@user_passes_test(is_admin, login_url='admin_dashboard:login')
@require_POST
def resend_email_view(request, student_id, round_type):
    """
    Resends candidate invitation email for:
    - 'round1': Online Assessment Token & Link
    - 'round2': Technical / Personal Interview Video Meeting
    - 'round3': Telephonic Interview Schedule
    """
    student = get_object_or_404(Student.objects.select_related('domain'), id=student_id)
    base_url = build_safe_base_url(request)

    dispatch_ok = False
    dispatch_msg = ''
    if round_type == 'round1':
        try:
            success, msg = send_invitation_email(student, base_url=base_url)
            if success:
                student.invitation_sent = True
                student.invitation_sent_at = timezone.now()
                student.save(update_fields=['invitation_sent', 'invitation_sent_at'])
                dispatch_ok = True
                dispatch_msg = f"Round 1 Examination Invitation resent to {student.email} with new unique 6-digit passkey ({student.exam_passkey})!"
                messages.success(request, dispatch_msg)
            else:
                dispatch_msg = f"Failed to send Round 1 invitation: {msg}"
                messages.error(request, dispatch_msg)
        except Exception as e:
            dispatch_msg = f"Error sending Round 1 email: {e}"
            messages.error(request, dispatch_msg)

    elif round_type == 'round2':
        meeting_link = request.POST.get('meeting_link', '').strip() or student.interview_meeting_link or "https://meet.google.com/kor-lance-tech"
        interviewer_name = request.POST.get('interviewer_name', '').strip() or student.round2_interviewer or student.assigned_interviewer or ""
        date_str = request.POST.get('interview_date', '').strip()
        try:
            base_date = datetime.strptime(date_str, '%Y-%m-%d').date() if date_str else (student.interview_date or (timezone.localdate() + timedelta(days=2)))
        except Exception:
            base_date = timezone.localdate() + timedelta(days=2)
        time_slot = request.POST.get('time_slot', '').strip() or student.interview_time_slot or "10:00 AM - 10:15 AM IST"

        try:
            success, msg = send_round2_interview_email(
                student,
                base_url=base_url,
                meeting_link=meeting_link,
                interview_date=base_date,
                time_slot=time_slot,
                interviewer_name=interviewer_name
            )
            if success:
                dispatch_ok = True
                dispatch_msg = f"Round 2 ({student.domain.interview_type}) Invitation resent to {student.email} successfully!"
                messages.success(request, dispatch_msg)
            else:
                dispatch_msg = f"Failed to send Round 2 email: {msg}"
                messages.error(request, dispatch_msg)
        except Exception as e:
            dispatch_msg = f"Error sending Round 2 email: {e}"
            messages.error(request, dispatch_msg)

    elif round_type == 'round3':
        interviewer_name = request.POST.get('interviewer_name', '').strip() or student.round3_interviewer or student.assigned_interviewer or ""
        date_str = request.POST.get('interview_date', '').strip()
        try:
            base_date = datetime.strptime(date_str, '%Y-%m-%d').date() if date_str else (student.interview_date or (timezone.localdate() + timedelta(days=3)))
        except Exception:
            base_date = timezone.localdate() + timedelta(days=3)
        time_slot = request.POST.get('time_slot', '').strip() or student.interview_time_slot or "11:00 AM - 11:30 AM IST"

        try:
            success, msg = send_round3_telephonic_email(
                student,
                base_url=base_url,
                interview_date=base_date,
                time_slot=time_slot,
                interviewer_name=interviewer_name
            )
            if success:
                dispatch_ok = True
                dispatch_msg = f"Round 3 Telephonic Interview schedule resent to {student.email} successfully!"
                messages.success(request, dispatch_msg)
            else:
                dispatch_msg = f"Failed to send Round 3 email: {msg}"
                messages.error(request, dispatch_msg)
        except Exception as e:
            dispatch_msg = f"Error sending Round 3 email: {e}"
            messages.error(request, dispatch_msg)

    if _is_ajax(request):
        return JsonResponse({
            'ok': dispatch_ok,
            'title': 'Mail Resent' if dispatch_ok else 'Resend Failed',
            'message': dispatch_msg or 'Dispatch completed.',
            'level': 'success' if dispatch_ok else 'error',
        })

    return redirect(safe_redirect_target(request, request.META.get('HTTP_REFERER'), reverse('admin_dashboard:student_detail', args=[student.id])))

@user_passes_test(is_admin, login_url='admin_dashboard:login')
@require_POST
def grant_retest_view(request, student_id):
    """
    Grants a re-test to candidate: clears previous attempt, declarations, and results,
    rotates the invitation token and 6-digit passkey, and dispatches a fresh Re-Test email.
    """
    student = get_object_or_404(Student, id=student_id)
    student.results.all().delete()
    student.exam_attempts.all().delete()
    student.declarations.all().delete()
    new_passkey = student.rotate_passkey(require_passkey=True)
    student.invitation_sent = False
    student.save()

    base_url = build_safe_base_url(request)
    email_ok = False
    email_msg = ''
    try:
        email_ok, email_msg = send_invitation_email(
            student,
            base_url=base_url,
            is_retest=True,
            regenerate_passkey=False,
        )
    except Exception as exc:
        email_msg = str(exc)

    if _is_ajax(request):
        return JsonResponse({
            'ok': bool(email_ok),
            'title': 'Re-Test Invite Sent' if email_ok else 'Re-Test Approved (Mail Issue)',
            'message': (
                f"Re-test approved for {student.full_name} ({student.email}) with new passkey {new_passkey}."
                if email_ok else
                f"Re-test approved with passkey {new_passkey}, but email failed: {email_msg or 'SMTP/API unavailable'}"
            ),
            'level': 'success' if email_ok else 'warning',
        }, status=200)
    if email_ok:
        messages.success(
            request,
            f"Re-test approved for {student.full_name} ({student.email}). Previous attempt cleared, new passkey ({new_passkey}) generated, and Re-Test invitation dispatched."
        )
    else:
        messages.warning(
            request,
            f"Re-test approved for {student.full_name} with new passkey ({new_passkey}), but email dispatch encountered an issue: {email_msg or 'SMTP/API unavailable'}"
        )
    return redirect(safe_redirect_target(request, request.META.get('HTTP_REFERER'), reverse('admin_dashboard:proctoring_logs')))

@user_passes_test(is_admin, login_url='admin_dashboard:login')
@require_POST
def send_interview_invitation_view(request, student_id):
    """
    Sends Round 2 Interview Invitation email to candidate:
    - Technical Interview if candidate chosen domain is technical
    - Personal Interview (PI) if candidate chosen domain is non-technical
    Includes Google Meet link, scheduled 15-minute slot, 3-round progress status table and candidate category.
    """
    student = get_object_or_404(Student.objects.select_related('domain'), id=student_id)
    base_url = build_safe_base_url(request)
    meeting_link = request.POST.get('meeting_link', '').strip()
    date_str = request.POST.get('interview_date', '').strip()
    time_slot = request.POST.get('time_slot', '').strip()

    parsed_date = None
    if date_str:
        try:
            parsed_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except Exception:
            parsed_date = None

    success, msg = send_round2_interview_email(
        student,
        base_url=base_url,
        meeting_link=meeting_link,
        interview_date=parsed_date,
        time_slot=time_slot
    )
    if _is_ajax(request):
        return JsonResponse({
            'ok': bool(success),
            'title': 'Round 2 Mail Sent' if success else 'Mail Failed',
            'message': f"Round 2 ({student.domain.interview_type}) invitation sent to {student.full_name} ({student.email})." if success else f"Failed to send Round 2 invitation: {msg}",
            'level': 'success' if success else 'error',
        }, status=200 if success else 400)
    if success:
        messages.success(request, f"Round 2 ({student.domain.interview_type}) invitation sent to {student.full_name} ({student.email}) successfully!")
    else:
        messages.error(request, f"Failed to send Round 2 invitation: {msg}")

    return redirect(f"{reverse('admin_dashboard:invitations')}?tab=round2")

@user_passes_test(is_admin, login_url='admin_dashboard:login')
@require_POST
def send_telephonic_invitation_view(request, student_id):
    """
    Sends Round 3 Telephonic Interview (Final Discussion) Invitation email to candidate.
    Includes Google Meet / call details, scheduled 15-minute slot, 3-round progress status table and candidate category.
    """
    student = get_object_or_404(Student.objects.select_related('domain'), id=student_id)
    base_url = build_safe_base_url(request)
    meeting_link = request.POST.get('meeting_link', '').strip()
    date_str = request.POST.get('interview_date', '').strip()
    time_slot = request.POST.get('time_slot', '').strip()

    parsed_date = None
    if date_str:
        try:
            parsed_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except Exception:
            parsed_date = None

    success, msg = send_round3_telephonic_email(
        student,
        base_url=base_url,
        meeting_link=meeting_link,
        interview_date=parsed_date,
        time_slot=time_slot
    )
    if _is_ajax(request):
        return JsonResponse({
            'ok': bool(success),
            'title': 'Round 3 Mail Sent' if success else 'Mail Failed',
            'message': f"Round 3 (Telephonic Interview) invitation sent to {student.full_name} ({student.email})." if success else f"Failed to send Round 3 invitation: {msg}",
            'level': 'success' if success else 'error',
        }, status=200 if success else 400)
    if success:
        messages.success(request, f"Round 3 (Telephonic Interview) invitation sent to {student.full_name} ({student.email}) successfully!")
    else:
        messages.error(request, f"Failed to send Round 3 invitation: {msg}")

    return redirect(f"{reverse('admin_dashboard:invitations')}?tab=round3")


@user_passes_test(is_admin, login_url='admin_dashboard:login')
def send_interview_individual_view(request):
    """
    Dedicated page to send a direct individual Round 2 interview email (Technical / PI)
    by selecting an existing candidate or entering candidate details along with Google Meet link,
    interviewer, date, and 15-minute time slot.
    """
    domains = Domain.objects.filter(is_active=True).order_by('name')
    candidates = Student.objects.select_related('domain').order_by('-created_at')[:300]
    default_r2_date = (timezone.localdate() + timedelta(days=2)).strftime('%Y-%m-%d')

    form_data = {
        'full_name': '',
        'email': '',
        'mobile_number': '',
        'college_name': '',
        'domain_id': '',
        'meeting_link': 'https://meet.google.com/kor-lance-tech',
        'interviewer_name': '',
        'interview_date': default_r2_date,
        'start_time': '10:00',
    }

    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        email = request.POST.get('email', '').strip().lower()
        mobile_number = request.POST.get('mobile_number', '').strip()
        college_name = request.POST.get('college_name', '').strip()
        domain_id = request.POST.get('domain_id', '').strip()
        meeting_link, interviewer_name, base_date, base_slot_dt = _parse_round2_schedule_params(request)

        form_data.update({
            'full_name': full_name,
            'email': email,
            'mobile_number': mobile_number,
            'college_name': college_name,
            'domain_id': int(domain_id) if domain_id.isdigit() else '',
            'meeting_link': request.POST.get('meeting_link', '').strip() or meeting_link,
            'interviewer_name': interviewer_name,
            'interview_date': request.POST.get('interview_date', '').strip() or default_r2_date,
            'start_time': request.POST.get('start_time', '').strip() or '10:00',
        })

        if not full_name or not email or '@' not in email or not domain_id:
            err_msg = "Please provide Candidate Name, valid Email ID, and Domain."
            if _is_ajax(request):
                return JsonResponse({'ok': False, 'message': err_msg, 'level': 'error'}, status=400)
            messages.error(request, err_msg)
        else:
            domain = get_object_or_404(Domain, id=domain_id)
            digits_only = re.sub(r'\D', '', mobile_number)
            cleaned_mobile = digits_only[-10:] if len(digits_only) >= 10 else mobile_number

            student = Student.objects.filter(email=email).first()
            if student:
                student.full_name = full_name
                student.domain = domain
                if cleaned_mobile:
                    student.mobile_number = cleaned_mobile
                if college_name:
                    student.college_name = college_name
                student.save()
            else:
                student = Student.objects.create(
                    full_name=full_name,
                    email=email,
                    mobile_number=cleaned_mobile or '0000000000',
                    college_name=college_name,
                    domain=domain,
                    source='manual_admin',
                )

            slot_end = base_slot_dt + timedelta(minutes=15)
            time_slot = f"{base_slot_dt.strftime('%I:%M %p')} - {slot_end.strftime('%I:%M %p')} IST"
            base_url = build_safe_base_url(request)

            try:
                success, msg = send_round2_interview_email(
                    student,
                    base_url=base_url,
                    meeting_link=meeting_link,
                    interview_date=base_date,
                    time_slot=time_slot,
                    interviewer_name=interviewer_name,
                )
                if success:
                    ok_msg = f"Round 2 ({domain.interview_type}) interview mail sent to {student.full_name} ({student.email}) for {base_date.strftime('%d %b %Y')} at {time_slot}!"
                    if _is_ajax(request):
                        return JsonResponse({'ok': True, 'title': 'Round 2 Mail Sent', 'message': ok_msg, 'level': 'success'})
                    messages.success(request, ok_msg)
                    return redirect('admin_dashboard:send_interview_individual')
                else:
                    fail_msg = f"Failed to send Round 2 interview mail: {msg}"
                    if _is_ajax(request):
                        return JsonResponse({'ok': False, 'message': fail_msg, 'level': 'error'}, status=400)
                    messages.error(request, fail_msg)
            except Exception as exc:
                err_msg = f"Error sending Round 2 interview mail: {exc}"
                if _is_ajax(request):
                    return JsonResponse({'ok': False, 'message': err_msg, 'level': 'error'}, status=500)
                messages.error(request, err_msg)

    recent_dispatches = Student.objects.filter(round2_sent=True).select_related('domain').order_by('-round2_sent_at')[:15]
    return render(request, 'admin_portal/send_interview_individual.html', {
        'domains': domains,
        'candidates': candidates,
        'interviewer_choices': INTERVIEWER_CHOICES,
        'default_r2_date': default_r2_date,
        'form_data': form_data,
        'recent_dispatches': recent_dispatches,
    })

# ==================== Excel Upload & Import ====================

@user_passes_test(is_admin, login_url='admin_dashboard:login')
def excel_upload_view(request):
    """
    Upload and validate student spreadsheets (.xlsx / .xls).
    Shows preview of valid vs invalid rows before importing.
    """
    if request.method == 'POST' and 'excel_file' in request.FILES:
        uploaded_file = request.FILES['excel_file']
        from core.security import validate_uploaded_spreadsheet
        ok_file, file_err = validate_uploaded_spreadsheet(uploaded_file)
        if not ok_file:
            messages.error(request, file_err)
            return render(request, 'admin_portal/excel_upload.html')
        result = validate_and_preview_excel_upload(uploaded_file)

        if not result['success']:
            messages.error(request, result['error'])
            return render(request, 'admin_portal/excel_upload.html')

        # Store preview in session for confirmation
        request.session['excel_preview_valid'] = result['valid_rows']

        return render(request, 'admin_portal/excel_upload.html', {
            'preview_mode': True,
            'valid_rows': result['valid_rows'],
            'error_rows': result['error_rows'],
            'valid_count': result['valid_count'],
            'error_count': result['error_count'],
            'total_count': result['total_count'],
        })

    elif request.method == 'POST' and 'confirm_import' in request.POST:
        valid_rows = request.session.get('excel_preview_valid', [])
        if not valid_rows:
            messages.warning(request, "No valid records to import.")
            return redirect('admin_dashboard:excel_upload')

        created_count = import_validated_students(valid_rows)
        del request.session['excel_preview_valid']
        messages.success(request, f"Successfully imported {created_count} students into the platform!")
        return redirect('admin_dashboard:invitations')

    return render(request, 'admin_portal/excel_upload.html')

# ==================== Examination & Interview Invitations ====================

def _parse_round2_schedule_params(request):
    """Extract Round 2 meeting link, interviewer, date, and starting slot datetime from POST data."""
    meeting_link = request.POST.get('meeting_link', '').strip() or "https://meet.google.com/kor-lance-tech"
    interviewer_name = request.POST.get('interviewer_name', '').strip()
    date_str = request.POST.get('interview_date', '').strip()
    time_str = request.POST.get('start_time', '10:00').strip()
    try:
        base_date = datetime.strptime(date_str, '%Y-%m-%d').date() if date_str else (timezone.localdate() + timedelta(days=2))
    except Exception:
        base_date = timezone.localdate() + timedelta(days=2)

    try:
        start_h, start_m = map(int, time_str.split(':'))
    except Exception:
        start_h, start_m = 10, 0
    base_slot_dt = datetime.combine(base_date, datetime.min.time().replace(hour=start_h, minute=start_m))
    return meeting_link, interviewer_name, base_date, base_slot_dt


def _collect_batch_outcomes(results):
    """Aggregate (student, (success, msg)) tuples into counts and unique error summaries."""
    success_count = 0
    fail_count = 0
    fail_reasons = []
    for student, (success, msg) in results:
        if success:
            success_count += 1
        else:
            fail_count += 1
            if msg and msg not in fail_reasons:
                fail_reasons.append(f"{student.email}: {msg}")
    return success_count, fail_count, fail_reasons


def _dispatch_round2_batch(students_list, base_url, meeting_link, interviewer_name, base_date, base_slot_dt):
    """Dispatch Round 2 invitation emails rapidly using keep-alive connections and sequential 15-minute slots."""
    def _send_r2_task(item, smtp_connection=None, http_session=None):
        idx, student = item
        slot_start = base_slot_dt + timedelta(minutes=15 * idx)
        slot_end = slot_start + timedelta(minutes=15)
        time_slot = f"{slot_start.strftime('%I:%M %p')} - {slot_end.strftime('%I:%M %p')} IST"
        return student, send_round2_interview_email(
            student,
            base_url=base_url,
            meeting_link=meeting_link,
            interview_date=base_date,
            time_slot=time_slot,
            interviewer_name=interviewer_name,
            smtp_connection=smtp_connection,
            http_session=http_session,
        )

    results = run_email_batch(enumerate(students_list), _send_r2_task, max_workers=4)
    return _collect_batch_outcomes(results)


@user_passes_test(is_admin, login_url='admin_dashboard:login')
def invitations_view(request):
    """
    Manage and send branded invitations for:
    - Round 1: Online Assessment
    - Round 2: Technical Interview (for tech domains) / Personal Interview (for non-tech domains)
    - Round 3: Telephonic Interview (Final Discussion)
    """
    pending_students = Student.objects.filter(invitation_sent=False).select_related('domain')
    sent_students = Student.objects.filter(invitation_sent=True).select_related('domain')
    completed_students = Student.objects.filter(results__isnull=False).select_related('domain').prefetch_related('results').order_by('-results__created_at')

    if request.method == 'POST':
        action = request.POST.get('action') or ('send_batch' if 'send_batch' in request.POST else '')
        base_url = build_safe_base_url(request)
        target_ids = request.POST.getlist('selected_students')

        if action == 'send_batch':
            batch_qs = list(Student.objects.filter(id__in=target_ids).select_related('domain') if target_ids else pending_students)

            def _send_r1_task(s, smtp_connection=None, http_session=None):
                return s, send_invitation_email(
                    s,
                    base_url=base_url,
                    smtp_connection=smtp_connection,
                    http_session=http_session,
                )

            results = run_email_batch(batch_qs, _send_r1_task, max_workers=4)
            success_count, fail_count, fail_reasons = _collect_batch_outcomes(results)

            if _is_ajax(request):
                return JsonResponse({
                    'ok': success_count > 0,
                    'sent_count': success_count,
                    'fail_count': fail_count,
                    'title': 'Round 1 Invitations Dispatched',
                    'message': f"Sent {success_count} Round 1 invitation(s)." + (f" Failed: {fail_count}." if fail_count else ''),
                    'level': 'success' if success_count > 0 else 'error',
                }, status=200 if success_count > 0 else 400)
            if success_count:
                messages.success(request, f"Successfully sent {success_count} Round 1 examination invitation emails!")
            if fail_count:
                reason_summary = "; ".join(fail_reasons[:2])
                messages.error(request, f"Failed to send {fail_count} invitation emails. Reason(s): {reason_summary}.")
            return redirect('admin_dashboard:invitations')

        elif action in ('send_round2_batch', 'resend_round2_batch'):
            is_resend = (action == 'resend_round2_batch')
            if is_resend and not target_ids:
                warn_msg = "Please select at least one candidate using the checkboxes to resend Round 2 invitations."
                if _is_ajax(request):
                    return JsonResponse({'ok': False, 'message': warn_msg, 'level': 'warning'}, status=400)
                messages.warning(request, warn_msg)
                return redirect(f"{reverse('admin_dashboard:invitations')}?tab=round2")

            batch_qs = list(Student.objects.filter(id__in=target_ids).select_related('domain').prefetch_related('results') if target_ids else completed_students)
            meeting_link, interviewer_name, base_date, base_slot_dt = _parse_round2_schedule_params(request)

            success_count, fail_count, fail_reasons = _dispatch_round2_batch(
                batch_qs, base_url, meeting_link, interviewer_name, base_date, base_slot_dt
            )

            verb = "resent" if is_resend else "sent"
            if _is_ajax(request):
                return JsonResponse({
                    'ok': success_count > 0,
                    'sent_count': success_count,
                    'fail_count': fail_count,
                    'title': f'Round 2 {verb.title()}',
                    'message': f"Successfully {verb} {success_count} Round 2 invitation(s)." + (f" Failed: {fail_count}." if fail_count else ''),
                    'level': 'success' if success_count > 0 else 'error',
                }, status=200 if success_count > 0 else 400)
            if success_count:
                messages.success(request, f"Successfully {verb} {success_count} Round 2 ({interviewer_name or 'Technical / PI'}) invitation emails with 15-minute scheduled slots!")
            if fail_count:
                reason_summary = "; ".join(fail_reasons[:2])
                messages.error(request, f"Failed to {verb.replace('sent', 'send')} {fail_count} Round 2 invitation emails. Reason(s): {reason_summary}.")
            return redirect(f"{reverse('admin_dashboard:invitations')}?tab=round2")

        elif action and (action.startswith('send_round2_single_') or action.startswith('resend_round2_single_')):
            is_resend = action.startswith('resend_round2_single_')
            prefix = 'resend_round2_single_' if is_resend else 'send_round2_single_'
            try:
                single_id = int(action.replace(prefix, ''))
                student = get_object_or_404(Student.objects.select_related('domain'), id=single_id)
                meeting_link, interviewer_name, base_date, base_slot_dt = _parse_round2_schedule_params(request)
                time_slot = f"{base_slot_dt.strftime('%I:%M %p')} - {(base_slot_dt + timedelta(minutes=15)).strftime('%I:%M %p')} IST"

                success, msg = send_round2_interview_email(
                    student,
                    base_url=base_url,
                    meeting_link=meeting_link,
                    interview_date=base_date,
                    time_slot=time_slot,
                    interviewer_name=interviewer_name
                )
                verb = "resent" if is_resend else "sent"
                if _is_ajax(request):
                    return JsonResponse({
                        'ok': bool(success),
                        'title': f'Round 2 {verb.title()}',
                        'message': f"Round 2 ({student.domain.interview_type}) invitation {verb} to {student.full_name} ({student.email})." if success else f"Failed: {msg}",
                        'level': 'success' if success else 'error',
                    }, status=200 if success else 400)
                if success:
                    messages.success(request, f"Round 2 ({student.domain.interview_type}) invitation {verb} to {student.full_name} ({student.email}) successfully!")
                else:
                    messages.error(request, f"Failed to {verb.replace('sent', 'send')} Round 2 invitation: {msg}")
            except Exception as e:
                if _is_ajax(request):
                    return JsonResponse({'ok': False, 'message': str(e), 'level': 'error'}, status=500)
                messages.error(request, f"Error sending Round 2 invitation: {e}")
            return redirect(f"{reverse('admin_dashboard:invitations')}?tab=round2")

        elif action and action.startswith('delete_student_'):
            try:
                del_id = int(action.replace('delete_student_', ''))
                student = get_object_or_404(Student, id=del_id)
                s_name, s_email = student.full_name, student.email
                student.delete()
                if _is_ajax(request):
                    return JsonResponse({'ok': True, 'title': 'Candidate Removed', 'message': f"Deleted {s_name} ({s_email}).", 'level': 'success'})
                messages.success(request, f"Candidate '{s_name}' ({s_email}) has been permanently deleted.")
            except Exception as e:
                if _is_ajax(request):
                    return JsonResponse({'ok': False, 'message': str(e), 'level': 'error'}, status=400)
                messages.error(request, f"Error deleting candidate: {e}")
            tab_param = request.GET.get('tab') or request.POST.get('tab') or 'round2'
            return redirect(f"{reverse('admin_dashboard:invitations')}?tab={tab_param}")

        elif action in ('download_round2_excel', 'download_round2_selected'):
            date_str = request.POST.get('interview_date', '').strip()
            try:
                target_date = datetime.strptime(date_str, '%Y-%m-%d').date() if date_str else (timezone.localdate() + timedelta(days=2))
            except Exception:
                target_date = timezone.localdate() + timedelta(days=2)

            selected_ids = target_ids if (action == 'download_round2_selected' and target_ids) else None

            from admin_dashboard.excel_service import generate_round2_interview_report
            filepath, count, filename = generate_round2_interview_report(
                target_date=target_date,
                student_ids=selected_ids
            )

            if not os.path.exists(filepath):
                messages.error(request, "Failed to generate Round 2 Interview Excel roster.")
                return redirect(f"{reverse('admin_dashboard:invitations')}?tab=round2")

            with open(filepath, 'rb') as f:
                file_data = f.read()

            response = HttpResponse(
                file_data,
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            return response

        elif action in ('download_telephonic_excel', 'download_telephonic_selected'):
            date_str = request.POST.get('interview_date', '').strip()
            try:
                target_date = datetime.strptime(date_str, '%Y-%m-%d').date() if date_str else timezone.localdate()
            except Exception:
                target_date = timezone.localdate()

            selected_ids = target_ids if (action == 'download_telephonic_selected' and target_ids) else None

            filepath, count, filename = generate_telephonic_interview_report(
                target_date=target_date,
                student_ids=selected_ids
            )

            if not os.path.exists(filepath):
                messages.error(request, "Failed to generate Telephonic Interview Excel roster.")
                return redirect(f"{reverse('admin_dashboard:invitations')}?tab=round3")

            with open(filepath, 'rb') as f:
                file_data = f.read()

            response = HttpResponse(
                file_data,
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            return response

        elif action == 'assign_date_selected':
            if not target_ids:
                warn_msg = "Please select at least one candidate using the checkboxes to assign a date."
                if _is_ajax(request):
                    return JsonResponse({'ok': False, 'message': warn_msg, 'level': 'warning'}, status=400)
                messages.warning(request, warn_msg)
                return redirect(f"{reverse('admin_dashboard:invitations')}?tab=round3")
            date_str = request.POST.get('interview_date', '').strip()
            try:
                target_date = datetime.strptime(date_str, '%Y-%m-%d').date() if date_str else timezone.localdate()
            except Exception:
                target_date = timezone.localdate()
            updated_count = Student.objects.filter(id__in=target_ids).update(interview_date=target_date)
            if _is_ajax(request):
                return JsonResponse({'ok': True, 'title': 'Date Assigned', 'message': f"Assigned {updated_count} candidate(s) to {target_date.strftime('%d-%b-%Y')}.", 'level': 'success'})
            messages.success(request, f"Successfully assigned {updated_count} candidate(s) to Telephonic Interview Date: {target_date.strftime('%d-%b-%Y')}.")
            return redirect(f"{reverse('admin_dashboard:invitations')}?tab=round3")

        elif action == 'send_round3_batch':
            batch_qs = list(Student.objects.filter(id__in=target_ids).select_related('domain').prefetch_related('results') if target_ids else completed_students)

            meeting_link = request.POST.get('meeting_link', '').strip() or "https://meet.google.com/kor-lance-final"
            interviewer_name = request.POST.get('interviewer_name', '').strip()
            date_str = request.POST.get('interview_date', '').strip()
            time_str = request.POST.get('start_time', '14:00').strip()
            try:
                base_date = datetime.strptime(date_str, '%Y-%m-%d').date() if date_str else (timezone.localdate() + timedelta(days=3))
            except Exception:
                base_date = timezone.localdate() + timedelta(days=3)

            try:
                start_h, start_m = map(int, time_str.split(':'))
            except Exception:
                start_h, start_m = 14, 0
            base_slot_dt = datetime.combine(base_date, datetime.min.time().replace(hour=start_h, minute=start_m))

            def _send_r3_task(item, smtp_connection=None, http_session=None):
                idx, student = item
                slot_start = base_slot_dt + timedelta(minutes=15 * idx)
                slot_end = slot_start + timedelta(minutes=15)
                time_slot = f"{slot_start.strftime('%I:%M %p')} - {slot_end.strftime('%I:%M %p')} IST"
                return student, send_round3_telephonic_email(
                    student,
                    base_url=base_url,
                    meeting_link=meeting_link,
                    interview_date=base_date,
                    time_slot=time_slot,
                    interviewer_name=interviewer_name,
                    smtp_connection=smtp_connection,
                    http_session=http_session,
                )

            results = run_email_batch(enumerate(batch_qs), _send_r3_task, max_workers=4)
            success_count, fail_count, fail_reasons = _collect_batch_outcomes(results)

            if _is_ajax(request):
                return JsonResponse({
                    'ok': success_count > 0,
                    'sent_count': success_count,
                    'fail_count': fail_count,
                    'title': 'Round 3 Invitations Dispatched',
                    'message': f"Sent {success_count} Round 3 Telephonic invitation(s)." + (f" Failed: {fail_count}." if fail_count else ''),
                    'level': 'success' if success_count > 0 else 'error',
                }, status=200 if success_count > 0 else 400)
            if success_count:
                messages.success(request, f"Successfully sent {success_count} Round 3 (Telephonic Interview) invitation emails with 15-minute scheduled slots!")
            if fail_count:
                reason_summary = "; ".join(fail_reasons[:2])
                messages.error(request, f"Failed to send {fail_count} Round 3 invitation emails. Reason(s): {reason_summary}.")
            return redirect(f"{reverse('admin_dashboard:invitations')}?tab=round3")

        elif action and action.startswith('send_round3_single_'):
            try:
                single_id = int(action.replace('send_round3_single_', ''))
                student = get_object_or_404(Student.objects.select_related('domain'), id=single_id)
                meeting_link = request.POST.get('meeting_link', '').strip() or "https://meet.google.com/kor-lance-final"
                interviewer_name = request.POST.get('interviewer_name', '').strip()
                date_str = request.POST.get('interview_date', '').strip()
                time_str = request.POST.get('start_time', '14:00').strip()
                try:
                    base_date = datetime.strptime(date_str, '%Y-%m-%d').date() if date_str else (student.interview_date or (timezone.localdate() + timedelta(days=3)))
                except Exception:
                    base_date = timezone.localdate() + timedelta(days=3)

                try:
                    start_h, start_m = map(int, time_str.split(':'))
                except Exception:
                    start_h, start_m = 14, 0
                base_slot_dt = datetime.combine(base_date, datetime.min.time().replace(hour=start_h, minute=start_m))
                time_slot = f"{base_slot_dt.strftime('%I:%M %p')} - {(base_slot_dt + timedelta(minutes=15)).strftime('%I:%M %p')} IST"

                success, msg = send_round3_telephonic_email(
                    student,
                    base_url=base_url,
                    meeting_link=meeting_link,
                    interview_date=base_date,
                    time_slot=time_slot,
                    interviewer_name=interviewer_name
                )
                if _is_ajax(request):
                    return JsonResponse({
                        'ok': bool(success),
                        'title': 'Round 3 Mail Sent' if success else 'Mail Failed',
                        'message': f"Round 3 Telephonic Interview invitation sent to {student.full_name} ({student.email})." if success else f"Failed: {msg}",
                        'level': 'success' if success else 'error',
                    }, status=200 if success else 400)
                if success:
                    messages.success(request, f"Round 3 Telephonic Interview invitation sent to {student.full_name} ({student.email}) successfully!")
                else:
                    messages.error(request, f"Failed to send Round 3 invitation: {msg}")
            except Exception as e:
                if _is_ajax(request):
                    return JsonResponse({'ok': False, 'message': str(e), 'level': 'error'}, status=500)
                messages.error(request, f"Error sending Round 3 invitation: {e}")
            return redirect(f"{reverse('admin_dashboard:invitations')}?tab=round3")

    active_tab = request.GET.get('tab', 'round1')
    default_r2_date = (timezone.localdate() + timedelta(days=2)).strftime('%Y-%m-%d')
    first_scheduled_r3 = completed_students.filter(interview_date__isnull=False).first()
    if first_scheduled_r3 and first_scheduled_r3.interview_date:
        default_r3_date = first_scheduled_r3.interview_date.strftime('%Y-%m-%d')
    else:
        default_r3_date = timezone.localdate().strftime('%Y-%m-%d')

    context = {
        'pending_students': pending_students,
        'sent_students': sent_students,
        'completed_students': completed_students,
        'pending_count': pending_students.count(),
        'sent_count': sent_students.count(),
        'completed_count': completed_students.count(),
        'active_tab': active_tab,
        'default_r2_date': default_r2_date,
        'default_r3_date': default_r3_date,
        'interviewer_choices': INTERVIEWER_CHOICES,
    }
    return render(request, 'admin_portal/invitations.html', context)

# ==================== Email Delivery Logs ====================

@user_passes_test(is_admin, login_url='admin_dashboard:login')
def email_logs_view(request):
    """
    Audit log of all sent and failed emails with instant replay/resend functionality.
    """
    if request.method == 'POST' and request.POST.get('action') == 'resend':
        log_id = request.POST.get('log_id')
        base_url = build_safe_base_url(request)
        from email_service.mailer import resend_email_log
        success, msg = resend_email_log(log_id, base_url=base_url)
        if success:
            messages.success(request, f"Email delivery re-attempted: {msg}")
        else:
            messages.error(request, f"Failed to re-send: {msg}")
        return redirect('admin_dashboard:email_logs')

    email_type = request.GET.get('type', '')
    status = request.GET.get('status', '')

    logs = EmailDeliveryLog.objects.select_related('student').all()

    if email_type:
        logs = logs.filter(email_type=email_type)
    if status:
        logs = logs.filter(status=status)

    context = {
        'logs': logs[:200],
        'selected_type': email_type,
        'selected_status': status,
        'total_logs': logs.count(),
    }
    return render(request, 'admin_portal/email_logs.html', context)

# ==================== Proctoring Incident Management ====================

@user_passes_test(is_admin, login_url='admin_dashboard:login')
def proctoring_logs_view(request):
    """
    Inspect flagged proctoring violations and mark them reviewed.
    """
    if request.method == 'POST' and 'mark_reviewed' in request.POST:
        log_id = request.POST.get('log_id')
        admin_notes = request.POST.get('admin_notes', '')
        log_obj = get_object_or_404(ProctoringLog, id=log_id)
        log_obj.reviewed = True
        log_obj.admin_notes = admin_notes
        log_obj.save()
        messages.success(request, f"Incident #{log_id} marked as reviewed.")
        return redirect('admin_dashboard:proctoring_logs')

    incident_type = request.GET.get('type', '')
    severity = request.GET.get('severity', '')

    logs = ProctoringLog.objects.select_related('student', 'attempt').all()

    if incident_type:
        logs = logs.filter(incident_type=incident_type)
    if severity:
        logs = logs.filter(severity=severity)

    context = {
        'logs': logs[:250],
        'selected_type': incident_type,
        'selected_severity': severity,
        'total_incidents': logs.count()
    }
    return render(request, 'admin_portal/proctoring_logs.html', context)

# ==================== Question Bank Management ====================

@user_passes_test(is_admin, login_url='admin_dashboard:login')
def questions_view(request):
    """
    Question bank manager with domain filtering and count indicators.
    """
    domain_slug = request.GET.get('domain', '')
    difficulty = request.GET.get('diff', '')

    questions = Question.objects.select_related('domain').filter(is_active=True)

    if domain_slug:
        questions = questions.filter(domain__slug=domain_slug)
    if difficulty:
        questions = questions.filter(difficulty=difficulty)

    domains = Domain.objects.annotate(q_count=Count('questions')).filter(is_active=True).order_by('name')

    context = {
        'questions': questions[:150],
        'domains': domains,
        'selected_domain': domain_slug,
        'selected_diff': difficulty,
        'total_count': questions.count(),
    }
    return render(request, 'admin_portal/questions.html', context)

@user_passes_test(is_admin, login_url='admin_dashboard:login')
def question_add_view(request):
    """
    Add a new multiple-choice question to a domain.
    """
    domains = Domain.objects.filter(is_active=True).order_by('name')

    if request.method == 'POST':
        domain_id = request.POST.get('domain_id')
        question_text = request.POST.get('question_text', '').strip()
        opt_a = request.POST.get('option_a', '').strip()
        opt_b = request.POST.get('option_b', '').strip()
        opt_c = request.POST.get('option_c', '').strip()
        opt_d = request.POST.get('option_d', '').strip()
        correct_option = request.POST.get('correct_option', 'A')
        difficulty = request.POST.get('difficulty', 'Medium')

        if not all([domain_id, question_text, opt_a, opt_b, opt_c, opt_d]):
            messages.error(request, "All fields are required to create a question.")
        else:
            domain = get_object_or_404(Domain, id=domain_id)
            Question.objects.create(
                domain=domain,
                question_text=question_text,
                option_a=opt_a,
                option_b=opt_b,
                option_c=opt_c,
                option_d=opt_d,
                correct_option=correct_option,
                difficulty=difficulty,
                marks=2
            )
            messages.success(request, f"New question added to domain '{domain.name}'.")
            return redirect('admin_dashboard:questions')

    return render(request, 'admin_portal/question_form.html', {'domains': domains, 'action': 'Add'})

@user_passes_test(is_admin, login_url='admin_dashboard:login')
def question_edit_view(request, question_id):
    """
    Edit existing question details.
    """
    question = get_object_or_404(Question, id=question_id)
    domains = Domain.objects.filter(is_active=True).order_by('name')

    if request.method == 'POST':
        question.domain_id = request.POST.get('domain_id')
        question.question_text = request.POST.get('question_text', '').strip()
        question.option_a = request.POST.get('option_a', '').strip()
        question.option_b = request.POST.get('option_b', '').strip()
        question.option_c = request.POST.get('option_c', '').strip()
        question.option_d = request.POST.get('option_d', '').strip()
        question.correct_option = request.POST.get('correct_option', 'A')
        question.difficulty = request.POST.get('difficulty', 'Medium')
        question.save()

        messages.success(request, "Question updated successfully.")
        return redirect('admin_dashboard:questions')

    return render(request, 'admin_portal/question_form.html', {
        'domains': domains,
        'question': question,
        'action': 'Edit'
    })

@user_passes_test(is_admin, login_url='admin_dashboard:login')
@require_POST
def question_delete_view(request, question_id):
    question = get_object_or_404(Question, id=question_id)
    domain_slug = question.domain.slug
    question.delete()
    messages.success(request, "Question deleted from question bank.")
    return redirect(f"{reverse('admin_dashboard:questions')}?domain={domain_slug}")

# ==================== Domain Management ====================

@user_passes_test(is_admin, login_url='admin_dashboard:login')
def domains_view(request):
    """
    Overview of all 20 domains, active status, and examination readiness.
    """
    domains = Domain.objects.annotate(
        q_count=Count('questions'),
        student_count=Count('students')
    ).order_by('name')

    context = {
        'domains': domains,
        'total_domains': domains.count(),
    }
    return render(request, 'admin_portal/domains.html', context)

# ==================== Consolidated Excel Reports ====================

@user_passes_test(is_admin, login_url='admin_dashboard:login')
def reports_view(request):
    """
    Generates official Excel reports, Google Sheets exports, dynamic calendar inspection,
    Day Sheet downloads/emails, and Month Report downloads/emails to korlancehr@gmail.com.
    """
    domain_filter = request.GET.get('domain', '')
    status_filter = request.GET.get('status', '')
    view_mode = request.GET.get('view', 'day')  # 'day', 'month', or 'all'

    today = timezone.localdate()

    # Determine Calendar Month & Year
    month_param = request.GET.get('month', '').strip()
    date_param = request.GET.get('date', '').strip()

    cal_year = today.year
    cal_month = today.month

    selected_date = today
    if date_param:
        try:
            selected_date = datetime.strptime(date_param, '%Y-%m-%d').date()
            cal_year = selected_date.year
            cal_month = selected_date.month
        except ValueError:
            selected_date = today

    if month_param:
        try:
            parts = month_param.split('-')
            cal_year = int(parts[0])
            cal_month = int(parts[1])
        except (ValueError, IndexError):
            pass

    # Navigation months
    if cal_month == 1:
        prev_month_str = f"{cal_year - 1}-12"
    else:
        prev_month_str = f"{cal_year}-{cal_month - 1:02d}"

    if cal_month == 12:
        next_month_str = f"{cal_year + 1}-01"
    else:
        next_month_str = f"{cal_year}-{cal_month + 1:02d}"

    current_month_label = datetime(cal_year, cal_month, 1).strftime('%B %Y')

    admin_email = SystemSetting.get_value('ADMIN_NOTIFICATION_EMAIL', 'korlancehr@gmail.com')
    team_email = SystemSetting.get_value('TEAM_EMAIL', 'korlancehr@gmail.com')

    # Handle POST Actions
    if request.method == 'POST':
        action = request.POST.get('action')

        if action in ('download', 'download_excel', 'download_team_inevitable_excel'):
            from admin_dashboard.excel_service import generate_team_inevitable_report
            filepath = generate_team_inevitable_report(domain_filter=domain_filter, status_filter=status_filter)
            filename = "TeamInevitable.xlsx"
            with open(filepath, 'rb') as f:
                response = HttpResponse(f.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
                response['Content-Disposition'] = f'attachment; filename="{filename}"'
                return response

        elif action == 'download_day_sheet':
            target_date_str = request.POST.get('target_date', '').strip()
            target_d = selected_date
            if target_date_str:
                try:
                    target_d = datetime.strptime(target_date_str, '%Y-%m-%d').date()
                except ValueError:
                    target_d = selected_date

            from admin_dashboard.excel_service import generate_day_sheet_report
            filepath, count = generate_day_sheet_report(target_date=target_d)
            filename = os.path.basename(filepath)
            with open(filepath, 'rb') as f:
                response = HttpResponse(f.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
                response['Content-Disposition'] = f'attachment; filename="{filename}"'
                return response

        elif action == 'download_month_report':
            target_year = request.POST.get('target_year', cal_year)
            target_month = request.POST.get('target_month', cal_month)
            try:
                target_year = int(target_year)
                target_month = int(target_month)
            except (ValueError, TypeError):
                target_year = cal_year
                target_month = cal_month

            from admin_dashboard.excel_service import generate_month_report
            filepath, count = generate_month_report(target_year=target_year, target_month=target_month)
            filename = os.path.basename(filepath)
            with open(filepath, 'rb') as f:
                response = HttpResponse(f.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
                response['Content-Disposition'] = f'attachment; filename="{filename}"'
                return response

        elif action == 'download_google_sheets':
            today_code = timezone.localdate().strftime('%d-%m-%Y')
            csv_content = generate_google_sheets_csv(domain_filter=domain_filter, status_filter=status_filter)
            response = HttpResponse(csv_content, content_type='text/csv; charset=utf-8')
            response['Content-Disposition'] = f'attachment; filename="Round1_Google_Sheets_Candidates_{today_code}.csv"'
            return response

        elif action == 'download_not_attempted_excel':
            from admin_dashboard.excel_service import generate_not_attempted_candidates_report
            filepath, count = generate_not_attempted_candidates_report(domain_filter=domain_filter)
            filename = os.path.basename(filepath)
            with open(filepath, 'rb') as f:
                response = HttpResponse(f.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
                response['Content-Disposition'] = f'attachment; filename="{filename}"'
                return response

        elif action == 'download_paid_excel':
            from admin_dashboard.excel_service import generate_paid_candidates_report
            filepath, count = generate_paid_candidates_report(domain_filter=domain_filter)
            filename = os.path.basename(filepath)
            with open(filepath, 'rb') as f:
                response = HttpResponse(f.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
                response['Content-Disposition'] = f'attachment; filename="{filename}"'
                return response

        elif action in ('email_admin', 'email_outlook'):
            filepath = generate_consolidated_report(domain_filter=domain_filter, status_filter=status_filter)
            recipient = request.POST.get('admin_email', '').strip() or admin_email
            base_url = build_safe_base_url(request)
            success, msg = send_admin_report_email(filepath, recipient_email=recipient, base_url=base_url)

            if _is_ajax(request):
                return JsonResponse({
                    'ok': bool(success),
                    'title': 'Consolidated Report Sent' if success else 'Mail Failed',
                    'message': f"Consolidated assessment report emailed to {recipient}." if success else f"Failed to email report: {msg}",
                    'level': 'success' if success else 'error',
                }, status=200 if success else 400)
            if success:
                messages.success(request, f"Consolidated assessment report emailed to {recipient} successfully!")
            else:
                messages.error(request, f"Failed to email report: {msg}")

            return redirect('admin_dashboard:reports')

        elif action in ('email_day_sheet', 'email_today_attempts'):
            target_date_str = request.POST.get('target_date', '').strip()
            target_d = selected_date
            if target_date_str:
                try:
                    target_d = datetime.strptime(target_date_str, '%Y-%m-%d').date()
                except ValueError:
                    target_d = selected_date

            from admin_dashboard.excel_service import generate_day_sheet_report
            from email_service.mailer import send_day_sheet_team_email

            filepath, count = generate_day_sheet_report(target_date=target_d)
            target_team_email = request.POST.get('team_email', '').strip() or team_email
            base_url = build_safe_base_url(request)
            success, msg = send_day_sheet_team_email(filepath, target_date=target_d, attempt_count=count, team_email=target_team_email, base_url=base_url)

            if _is_ajax(request):
                return JsonResponse({
                    'ok': bool(success),
                    'title': 'Day Sheet Sent' if success else 'Mail Failed',
                    'message': f"Excel Day Sheet for {target_d.strftime('%d-%b-%Y')} ({count} candidates) sent to {target_team_email}." if success else f"Failed to send Day Sheet: {msg}",
                    'level': 'success' if success else 'error',
                }, status=200 if success else 400)
            if success:
                messages.success(request, f"Excel Day Sheet for {target_d.strftime('%d-%b-%Y')} ({count} candidates) sent to team mail ({target_team_email}) successfully!")
            else:
                messages.error(request, f"Failed to send Day Sheet: {msg}")

            referer = request.META.get('HTTP_REFERER')
            if referer and 'dashboard' in referer:
                return redirect('admin_dashboard:dashboard')
            return redirect(f"{reverse('admin_dashboard:reports')}?date={target_d.strftime('%Y-%m-%d')}&month={cal_year}-{cal_month:02d}")

        elif action == 'email_month_report':
            target_year = request.POST.get('target_year', cal_year)
            target_month = request.POST.get('target_month', cal_month)
            try:
                target_year = int(target_year)
                target_month = int(target_month)
            except (ValueError, TypeError):
                target_year = cal_year
                target_month = cal_month

            from admin_dashboard.excel_service import generate_month_report
            from email_service.mailer import send_month_report_team_email

            filepath, count = generate_month_report(target_year=target_year, target_month=target_month)
            target_team_email = request.POST.get('team_email', '').strip() or team_email
            base_url = build_safe_base_url(request)
            success, msg = send_month_report_team_email(filepath, year=target_year, month=target_month, candidate_count=count, team_email=target_team_email, base_url=base_url)

            month_name = datetime(target_year, target_month, 1).strftime('%B %Y')
            if _is_ajax(request):
                return JsonResponse({
                    'ok': bool(success),
                    'title': 'Monthly Report Sent' if success else 'Mail Failed',
                    'message': f"Monthly Excel report for {month_name} ({count} candidates) sent to {target_team_email}." if success else f"Failed to send Monthly Report: {msg}",
                    'level': 'success' if success else 'error',
                }, status=200 if success else 400)
            if success:
                messages.success(request, f"Monthly Excel report for {month_name} ({count} candidates) sent to team mail ({target_team_email}) successfully!")
            else:
                messages.error(request, f"Failed to send Monthly Report: {msg}")

            return redirect(f"{reverse('admin_dashboard:reports')}?date={selected_date.strftime('%Y-%m-%d')}&month={target_year}-{target_month:02d}")

    # Build Calendar and Monthly Candidate Map
    students_in_month = Student.objects.filter(
        Q(exam_attempts__started_at__year=cal_year, exam_attempts__started_at__month=cal_month) |
        Q(exam_attempts__submitted_at__year=cal_year, exam_attempts__submitted_at__month=cal_month) |
        Q(results__created_at__year=cal_year, results__created_at__month=cal_month)
    ).select_related('domain').prefetch_related('results', 'exam_attempts', 'proctoring_logs').distinct().order_by('-id')

    day_candidates_map = defaultdict(list)
    for s in students_in_month:
        res = s.results.first()
        att = s.exam_attempts.first()
        d = res.created_at.date() if res else (att.started_at.date() if att else None)
        if d:
            day_candidates_map[d].append(s)

    cal = calendar.Calendar(firstweekday=0)  # 0 is Monday
    calendar_weeks = []
    for week in cal.monthdayscalendar(cal_year, cal_month):
        week_days = []
        for day_num in week:
            if day_num == 0:
                week_days.append({
                    'day': None,
                    'date_str': '',
                    'count': 0,
                    'is_today': False,
                    'is_selected': False,
                    'has_records': False
                })
            else:
                d_obj = date(cal_year, cal_month, day_num)
                d_str = d_obj.strftime('%Y-%m-%d')
                cnt = len(day_candidates_map.get(d_obj, []))
                week_days.append({
                    'day': day_num,
                    'date_str': d_str,
                    'count': cnt,
                    'is_today': (d_obj == today),
                    'is_selected': (d_obj == selected_date),
                    'has_records': (cnt > 0)
                })
        calendar_weeks.append(week_days)

    # Candidates to display in the table
    if view_mode == 'all':
        displayed_candidates = Student.objects.filter(results__isnull=False).select_related('domain').prefetch_related('results').order_by('-results__created_at')
        active_view_label = "All Completed Assessment Candidates"
    elif view_mode == 'month':
        displayed_candidates = list(students_in_month)
        active_view_label = f"All Candidates for {current_month_label} ({len(displayed_candidates)} Records)"
    else:  # default 'day'
        displayed_candidates = list(day_candidates_map.get(selected_date, []))
        active_view_label = f"Candidates for {selected_date.strftime('%d-%b-%Y')} ({len(displayed_candidates)} Records)"

    if domain_filter:
        displayed_candidates = [c for c in displayed_candidates if c.domain and c.domain.slug == domain_filter]

    selected_day_count = len(day_candidates_map.get(selected_date, []))
    month_total_count = students_in_month.count()
    all_completed_count = Student.objects.filter(results__isnull=False).count()
    total_students_count = Student.objects.count()
    paid_count = Student.objects.filter(is_paid=True).count()
    unpaid_count = max(0, total_students_count - paid_count)
    paid_percentage = round((paid_count / total_students_count * 100), 1) if total_students_count > 0 else 0.0

    domains = Domain.objects.filter(is_active=True).order_by('name')

    context = {
        'domains': domains,
        'admin_email': admin_email,
        'team_email': team_email,
        'selected_domain': domain_filter,
        'selected_status': status_filter,
        'completed_candidates': displayed_candidates,
        'calendar_weeks': calendar_weeks,
        'cal_year': cal_year,
        'cal_month': cal_month,
        'current_month_label': current_month_label,
        'prev_month_str': prev_month_str,
        'next_month_str': next_month_str,
        'selected_date': selected_date,
        'selected_date_str': selected_date.strftime('%Y-%m-%d'),
        'selected_date_formatted': selected_date.strftime('%d %B %Y'),
        'selected_day_count': selected_day_count,
        'month_total_count': month_total_count,
        'all_completed_count': all_completed_count,
        'total_students_count': total_students_count,
        'paid_count': paid_count,
        'unpaid_count': unpaid_count,
        'paid_percentage': paid_percentage,
        'view_mode': view_mode,
        'active_view_label': active_view_label,
        'today': today,
        'today_str': today.strftime('%Y-%m-%d'),
    }
    return render(request, 'admin_portal/reports.html', context)

# ==================== System Settings ====================

@user_passes_test(is_admin, login_url='admin_dashboard:login')
def settings_view(request):
    """
    Configuration panel for SMTP, Admin Recipient, SMS/WhatsApp Alerts, and Security Passcode.
    Protected by the exact same 6-digit Security Passcode Lock as Database Management.
    """
    pin_redirect = _require_db_pin_redirect(request)
    if pin_redirect is not None:
        return pin_redirect

    if request.method == 'POST':
        action = request.POST.get('action', 'save')

        if action == 'test_email':
            test_recipient = request.POST.get('test_recipient', '').strip() or SystemSetting.get_value('SMTP_USER', 'korlancehr@gmail.com')
            smtp_host = request.POST.get('smtp_host', '').strip()
            smtp_port = request.POST.get('smtp_port', '587').strip()
            smtp_user = request.POST.get('smtp_user', '').strip()
            smtp_password = request.POST.get('smtp_password', '').strip()
            smtp_use_tls = request.POST.get('smtp_use_tls') == 'on'

            from email_service.mailer import test_smtp_connection
            success, msg = test_smtp_connection(
                recipient_email=test_recipient,
                host=smtp_host,
                port=smtp_port,
                user=smtp_user,
                password=smtp_password,
                use_tls=smtp_use_tls
            )
            if success:
                messages.success(request, f"SMTP Test Successful: {msg}")
            else:
                messages.error(request, f"SMTP Connection Test Failed: {msg}")
            return redirect('admin_dashboard:settings')

        if action == 'test_upi_imap':
            import imaplib
            from payments.upi_service import get_upi_gmail_imap_credentials
            saved_user, saved_pwd = get_upi_gmail_imap_credentials()
            test_user = request.POST.get('upi_gmail_user', '').strip() or saved_user
            test_pwd = (
                request.POST.get('upi_gmail_app_password', '').strip()
                or request.POST.get('smtp_password', '').strip()
                or saved_pwd
            )
            is_ajax = (
                request.headers.get('X-Requested-With') == 'XMLHttpRequest'
                or 'application/json' in request.META.get('HTTP_ACCEPT', '')
            )
            if not test_user or not test_pwd:
                err_msg = "Enter both Bank-Alert Gmail and 16-character App Password (and Save Configuration) to test IMAP."
                if is_ajax:
                    return JsonResponse({'ok': False, 'message': err_msg}, status=400)
                messages.error(request, err_msg)
                return redirect('admin_dashboard:settings')
            try:
                mail = imaplib.IMAP4_SSL('imap.gmail.com', 993, timeout=10)
                mail.login(test_user, test_pwd)
                typ, sel = mail.select('INBOX', readonly=True)
                mail.logout()
                inbox_cnt = sel[0].decode() if sel and isinstance(sel[0], bytes) else ''
                ok_msg = f"Gmail IMAP Connected for {test_user}! (INBOX ready: {inbox_cnt} messages)"
                if is_ajax:
                    return JsonResponse({'ok': True, 'message': ok_msg})
                messages.success(request, ok_msg)
            except Exception as exc:
                err_msg = f"Gmail IMAP Test Failed for {test_user}: {exc}"
                if is_ajax:
                    return JsonResponse({'ok': False, 'message': err_msg}, status=400)
                messages.error(request, err_msg)
            return redirect('admin_dashboard:settings')

        if action == 'test_sms_otp' and request.user.is_superuser:
            from core.sms_service import send_sms_message
            mob = _normalize_mobile_10(request.POST.get('db_recovery_mobile') or _get_db_recovery_mobile())
            ok_sms, sms_msg = send_sms_message(mob, "KORLANCE Security: Test SMS verification from your Admin Portal.")
            return JsonResponse({'ok': ok_sms, 'message': sms_msg}, status=200 if ok_sms else 400)

        if action == 'test_whatsapp_alert' and request.user.is_superuser:
            from payments.whatsapp_service import send_whatsapp_auto_notification
            wa_num = request.POST.get('admin_whatsapp_number', '').strip()
            ok_wa, wa_msg = send_whatsapp_auto_notification(
                "KORLANCE Alert: Test WhatsApp verification from your Admin Portal.",
                to_number=wa_num or None,
            )
            return JsonResponse({'ok': ok_wa, 'message': wa_msg}, status=200 if ok_wa else 400)

        admin_email = request.POST.get('admin_notification_email', '').strip()
        smtp_host = request.POST.get('smtp_host', '').strip()
        smtp_port = request.POST.get('smtp_port', '587').strip()
        smtp_user = request.POST.get('smtp_user', '').strip()
        smtp_password = request.POST.get('smtp_password', '').strip()
        smtp_use_tls = request.POST.get('smtp_use_tls') == 'on'
        from_email = request.POST.get('default_from_email', '').strip()
        upi_merchant_id = request.POST.get('upi_merchant_id', '').strip()
        upi_gmail_user = request.POST.get('upi_gmail_user', '').strip()
        upi_gmail_app_password = request.POST.get('upi_gmail_app_password', '').strip()
        upi_is_merchant = request.POST.get('upi_is_merchant') == 'on'
        db_recovery_mobile = request.POST.get('db_recovery_mobile', '').strip()
        admin_whatsapp_number = request.POST.get('admin_whatsapp_number', '').strip()
        whatsapp_phone_number_id = request.POST.get('whatsapp_phone_number_id', '').strip()
        whatsapp_cloud_token = request.POST.get('whatsapp_cloud_token', '').strip()
        twilio_sid = request.POST.get('twilio_account_sid', '').strip()
        twilio_token = request.POST.get('twilio_auth_token', '').strip()
        twilio_from = request.POST.get('twilio_from_number', '').strip()
        twilio_wa_from = request.POST.get('twilio_whatsapp_from', '').strip()
        fast2sms_key = request.POST.get('fast2sms_api_key', '').strip()
        db_reset_sms_only = request.POST.get('db_reset_sms_only') == 'on'

        sync_primary_email = request.POST.get('sync_primary_email') == 'on'
        old_smtp_user = SystemSetting.get_value('SMTP_USER', '').strip().lower()
        old_admin_email = SystemSetting.get_value('ADMIN_NOTIFICATION_EMAIL', '').strip().lower()
        old_upi_email = SystemSetting.get_value('UPI_GMAIL_USER', '').strip().lower()

        if smtp_host:
            SystemSetting.set_value('SMTP_HOST', smtp_host, 'SMTP Host')
        if smtp_port:
            SystemSetting.set_value('SMTP_PORT', smtp_port, 'SMTP Port')
        if smtp_user:
            clean_smtp_user = smtp_user.strip()
            SystemSetting.set_value('SMTP_USER', clean_smtp_user, 'SMTP Username')
            if sync_primary_email:
                display_prefix = 'KORLANCE Recruitment'
                if from_email and '<' in from_email:
                    cand_prefix = from_email.split('<', 1)[0].strip().strip('"\'')
                    if cand_prefix:
                        display_prefix = cand_prefix
                SystemSetting.set_value('DEFAULT_FROM_EMAIL', f"{display_prefix} <{clean_smtp_user}>", 'From Email')
                SystemSetting.set_value('ADMIN_NOTIFICATION_EMAIL', clean_smtp_user, 'Admin notification email')
                SystemSetting.set_value('TEAM_EMAIL', clean_smtp_user, 'Team notification email')
                SystemSetting.set_value('PAYMENT_SUPPORT_EMAIL', clean_smtp_user, 'Candidate support email')
                SystemSetting.set_value('UPI_GMAIL_USER', clean_smtp_user, 'Gmail User for UPI Credit Alert IMAP')
            else:
                if admin_email:
                    SystemSetting.set_value('ADMIN_NOTIFICATION_EMAIL', admin_email, 'Admin notification email')
                if from_email:
                    if old_smtp_user and old_smtp_user in from_email.lower() and clean_smtp_user.lower() != old_smtp_user:
                        display_prefix = from_email.split('<', 1)[0].strip().strip('"\'') or 'KORLANCE Recruitment'
                        SystemSetting.set_value('DEFAULT_FROM_EMAIL', f"{display_prefix} <{clean_smtp_user}>", 'From Email')
                    else:
                        SystemSetting.set_value('DEFAULT_FROM_EMAIL', from_email, 'From Email')
                if upi_gmail_user:
                    SystemSetting.set_value('UPI_GMAIL_USER', upi_gmail_user, 'Gmail User for UPI Credit Alert IMAP')
                elif old_upi_email == old_smtp_user:
                    SystemSetting.set_value('UPI_GMAIL_USER', clean_smtp_user, 'Gmail User for UPI Credit Alert IMAP')
        else:
            if admin_email:
                SystemSetting.set_value('ADMIN_NOTIFICATION_EMAIL', admin_email, 'Admin notification email')
            if from_email:
                SystemSetting.set_value('DEFAULT_FROM_EMAIL', from_email, 'From Email')
            if upi_gmail_user:
                SystemSetting.set_value('UPI_GMAIL_USER', upi_gmail_user, 'Gmail User for UPI Credit Alert IMAP')

        if smtp_password:
            SystemSetting.set_value('SMTP_PASSWORD', smtp_password, 'SMTP App Password')
            if sync_primary_email and not upi_gmail_app_password:
                SystemSetting.set_value('UPI_GMAIL_APP_PASSWORD', smtp_password, 'Gmail App Password for UPI IMAP')
        SystemSetting.set_value('SMTP_USE_TLS', str(smtp_use_tls), 'SMTP TLS')
        if upi_merchant_id:
            SystemSetting.set_value('UPI_MERCHANT_ID', upi_merchant_id, 'Merchant UPI ID for Auto-UPI QR')
        if upi_gmail_app_password:
            SystemSetting.set_value('UPI_GMAIL_APP_PASSWORD', upi_gmail_app_password, 'Gmail App Password for UPI IMAP')
        SystemSetting.set_value('UPI_IS_MERCHANT', str(upi_is_merchant), 'Enable direct mobile UPI app redirects (Business UPI only)')
        if request.user.is_superuser and db_recovery_mobile:
            clean_mob = _normalize_mobile_10(db_recovery_mobile)
            if len(clean_mob) == 10:
                SystemSetting.set_value('DB_RECOVERY_MOBILE', clean_mob, 'Database PIN recovery mobile number')
        if request.user.is_superuser and admin_whatsapp_number:
            from payments.whatsapp_service import normalize_whatsapp_digits
            SystemSetting.set_value('ADMIN_WHATSAPP_NUMBER', normalize_whatsapp_digits(admin_whatsapp_number), 'Admin WhatsApp number for payment screenshots & OTPs')
        if request.user.is_superuser and whatsapp_phone_number_id:
            SystemSetting.set_value('WHATSAPP_PHONE_NUMBER_ID', whatsapp_phone_number_id, 'Meta WhatsApp Cloud Phone Number ID')
        if request.user.is_superuser and whatsapp_cloud_token:
            SystemSetting.set_value('WHATSAPP_CLOUD_TOKEN', whatsapp_cloud_token, 'Meta WhatsApp Cloud API Token')
        if request.user.is_superuser and twilio_sid:
            SystemSetting.set_value('TWILIO_ACCOUNT_SID', twilio_sid, 'Twilio Account SID')
        if request.user.is_superuser and twilio_token:
            SystemSetting.set_value('TWILIO_AUTH_TOKEN', twilio_token, 'Twilio Auth Token')
        if request.user.is_superuser and twilio_from:
            SystemSetting.set_value('TWILIO_FROM_NUMBER', twilio_from, 'Twilio SMS From Number')
        if request.user.is_superuser and twilio_wa_from:
            SystemSetting.set_value('TWILIO_WHATSAPP_FROM', twilio_wa_from, 'Twilio WhatsApp From Number')
        if request.user.is_superuser and fast2sms_key:
            SystemSetting.set_value('FAST2SMS_API_KEY', fast2sms_key, 'Fast2SMS API Key')
        if request.user.is_superuser:
            SystemSetting.set_value('DB_RESET_SMS_ONLY', str(db_reset_sms_only), 'Require SMS delivery for PIN Reset OTP')

        messages.success(request, "System settings updated successfully.")
        return redirect('admin_dashboard:settings')

    from core.sms_service import get_sms_credentials, is_sms_gateway_configured
    from payments.upi_service import get_merchant_upi_id, get_upi_gmail_imap_credentials, is_merchant_upi_enabled
    from payments.whatsapp_service import get_admin_whatsapp_number
    upi_user, upi_pwd = get_upi_gmail_imap_credentials()
    sms_creds = get_sms_credentials()
    admin_default = os.environ.get('ADMIN_DEFAULT_EMAIL', 'korlancehr@gmail.com')
    has_smtp_password = bool(SystemSetting.get_value('SMTP_PASSWORD', '') or os.environ.get('EMAIL_HOST_PASSWORD', ''))
    has_wa_token = bool(SystemSetting.get_value('WHATSAPP_CLOUD_TOKEN', '') or os.environ.get('WHATSAPP_CLOUD_TOKEN', ''))
    context = {
        'ADMIN_NOTIFICATION_EMAIL': SystemSetting.get_value('ADMIN_NOTIFICATION_EMAIL', admin_default),
        'SMTP_HOST': SystemSetting.get_value('SMTP_HOST', 'smtp.gmail.com'),
        'SMTP_PORT': SystemSetting.get_value('SMTP_PORT', '587'),
        'SMTP_USER': SystemSetting.get_value('SMTP_USER', 'korlancehr@gmail.com'),
        'SMTP_PASSWORD': '',
        'HAS_SMTP_PASSWORD': has_smtp_password,
        'SMTP_USE_TLS': SystemSetting.get_value('SMTP_USE_TLS', 'True').lower() == 'true',
        'DEFAULT_FROM_EMAIL': SystemSetting.get_value('DEFAULT_FROM_EMAIL', 'KORLANCE Recruitment <korlancehr@gmail.com>'),
        'UPI_MERCHANT_ID': get_merchant_upi_id(),
        'UPI_GMAIL_USER': upi_user,
        'HAS_UPI_GMAIL_PASSWORD': bool(upi_pwd),
        'UPI_IS_MERCHANT': is_merchant_upi_enabled(),
        'HAS_DB_PIN': bool(_get_db_pin_hash()),
        'DB_RECOVERY_MOBILE': _get_db_recovery_mobile(),
        'ADMIN_WHATSAPP_NUMBER': get_admin_whatsapp_number(),
        'WHATSAPP_PHONE_NUMBER_ID': SystemSetting.get_value('WHATSAPP_PHONE_NUMBER_ID', os.environ.get('WHATSAPP_PHONE_NUMBER_ID', '')),
        'HAS_WHATSAPP_TOKEN': has_wa_token,
        'TWILIO_ACCOUNT_SID': sms_creds['twilio_sid'],
        'HAS_TWILIO_TOKEN': bool(sms_creds['twilio_token']),
        'TWILIO_FROM_NUMBER': sms_creds['twilio_from'],
        'TWILIO_WHATSAPP_FROM': SystemSetting.get_value('TWILIO_WHATSAPP_FROM', os.environ.get('TWILIO_WHATSAPP_FROM', 'whatsapp:+14155238886')),
        'HAS_FAST2SMS_KEY': bool(sms_creds['fast2sms_key']),
        'HAS_SMS_GATEWAY': is_sms_gateway_configured(),
        'DB_RESET_SMS_ONLY': SystemSetting.get_value('DB_RESET_SMS_ONLY', 'False').lower() == 'true',
    }
    return render(request, 'admin_portal/settings.html', context)

# ==================== Database CRUD Management + iPhone PIN Lock ====================

DB_PIN_SESSION_TTL = 900  # 15 minutes unlocked window per session
DEFAULT_DB_RECOVERY_MOBILE = '9494422654'


def _normalize_mobile_10(raw_mobile):
    digits = ''.join(ch for ch in str(raw_mobile or '') if ch.isdigit())
    return digits[-10:] if len(digits) >= 10 else digits


def _get_db_pin_hash():
    try:
        return SystemSetting.objects.get(key='DB_MANAGER_PIN_HASH').value.strip()
    except Exception:
        return ''


def _get_db_recovery_mobile():
    raw = (
        SystemSetting.get_value('DB_RECOVERY_MOBILE', '').strip()
        or os.environ.get('ADMIN_RECOVERY_MOBILE', '').strip()
        or DEFAULT_DB_RECOVERY_MOBILE
    )
    return _normalize_mobile_10(raw) or DEFAULT_DB_RECOVERY_MOBILE


def _is_db_pin_unlocked(request):
    import time as _time
    if not _get_db_pin_hash():
        return False
    unlocked_at = request.session.get('db_pin_unlocked_at')
    if not unlocked_at:
        return False
    try:
        if (_time.time() - float(unlocked_at)) > DB_PIN_SESSION_TTL:
            request.session.pop('db_pin_unlocked_at', None)
            return False
    except (TypeError, ValueError):
        return False
    request.session['db_pin_unlocked_at'] = _time.time()
    return True


def _require_db_pin_redirect(request):
    """Return redirect response to the iPhone-style PIN setup/unlock gate if Database PIN is locked."""
    if _is_db_pin_unlocked(request):
        return None
    next_url = safe_redirect_target(request, request.get_full_path(), reverse('admin_dashboard:database_browser'))
    gate_url = f"{reverse('admin_dashboard:database_pin_gate')}?next={next_url}"
    return redirect(gate_url)


@user_passes_test(is_admin, login_url='admin_dashboard:login')
def database_pin_gate_view(request):
    """
    iPhone-style 6-Digit Database Passcode Setup & Unlock Gate.
    - First visit: prompts admin to create a 6-digit PIN (hashed with PBKDF2).
    - Subsequent visits: unlocks Database Management for 15 minutes or locks after 5 bad tries (429).
    """
    import time as _time
    from django.contrib.auth.hashers import check_password, make_password

    pin_hash = _get_db_pin_hash()
    mode = 'unlock' if pin_hash else 'setup'
    next_url = safe_redirect_target(
        request,
        request.POST.get('next') or request.GET.get('next'),
        reverse('admin_dashboard:database_browser'),
    )
    client_ip = extract_client_ip(request) or 'anon'
    rl_id = f"{request.user.id}:{client_ip}"
    error_msg = ''
    status_code = 200

    if request.method == 'GET':
        # Clicking Back onto the PIN gate or revisiting it always locks DB/Settings immediately
        request.session.pop('db_pin_unlocked_at', None)

    if request.method == 'POST':
        pin = ''.join(ch for ch in (request.POST.get('pin') or '') if ch.isdigit())
        if mode == 'setup':
            confirm_pin = ''.join(ch for ch in (request.POST.get('confirm_pin') or '') if ch.isdigit())
            if len(pin) != 6 or len(confirm_pin) != 6:
                error_msg = 'Please enter a 6-digit numeric passcode in both fields.'
                status_code = 400
            elif pin != confirm_pin:
                error_msg = 'Passcodes do not match. Please enter the same 6-digit passcode.'
                status_code = 400
            elif len(set(pin)) == 1 or pin in ('123456', '654321', '012345'):
                error_msg = 'Choose a stronger 6-digit passcode (avoid 123456 or all identical digits).'
                status_code = 400
            else:
                SystemSetting.set_value('DB_MANAGER_PIN_HASH', make_password(pin), 'Hashed 6-digit Database Management PIN')
                if not SystemSetting.get_value('DB_RECOVERY_MOBILE', '').strip():
                    SystemSetting.set_value('DB_RECOVERY_MOBILE', DEFAULT_DB_RECOVERY_MOBILE, 'Database PIN recovery mobile number')
                reset_rate_limit('db_pin_unlock', rl_id)
                request.session['db_pin_unlocked_at'] = _time.time()
                messages.success(request, '6-digit Database Passcode created and Database Management unlocked.')
                return redirect(next_url)
        else:
            if is_rate_limited('db_pin_unlock', rl_id, limit=5):
                error_msg = 'Too many wrong passcode attempts. Wait 15 minutes or click Reset via Mobile Number.'
                status_code = 429
            elif len(pin) != 6:
                error_msg = 'Enter your 6-digit Database Passcode.'
                status_code = 400
            elif check_password(pin, pin_hash):
                reset_rate_limit('db_pin_unlock', rl_id)
                request.session['db_pin_unlocked_at'] = _time.time()
                return redirect(next_url)
            else:
                hits = record_rate_hit('db_pin_unlock', rl_id, window_seconds=900)
                rem = max(0, 5 - hits)
                error_msg = f'Incorrect passcode. {rem} attempt(s) left before 15-minute lockout.'
                status_code = 429 if hits >= 5 else 401

    rec_mobile = _get_db_recovery_mobile()
    masked_mobile = f"******{rec_mobile[-4:]}" if len(rec_mobile) >= 4 else '******'
    return render(request, 'admin_portal/database_pin_gate.html', {
        'mode': mode,
        'next_url': next_url,
        'error_msg': error_msg,
        'masked_mobile': masked_mobile,
    }, status=status_code)


@user_passes_test(is_admin, login_url='admin_dashboard:login')
def database_pin_reset_view(request):
    """
    Mobile-verified Database PIN Reset workflow:
    Step 1: Verify entered 10-digit recovery mobile matches registered DB_RECOVERY_MOBILE (e.g. 9494422654)
            and email a 6-digit single-use Reset OTP to the admin's Gmail.
    Step 2: Validate OTP + set new 6-digit hashed passcode and unlock Database Management.
    """
    import hmac as _hmac
    import secrets as _secrets
    import time as _time
    from django.contrib.auth.hashers import check_password, make_password
    from django.core.cache import cache as _dj_cache
    from email_service.mailer import dispatch_email_message

    client_ip = extract_client_ip(request) or 'anon'
    rl_id = f"{request.user.id}:{client_ip}"
    otp_cache_key = f"korlance_db_pin_reset_otp:{request.user.id}"
    rec_mobile = _get_db_recovery_mobile()
    masked_mobile = f"******{rec_mobile[-4:]}" if len(rec_mobile) >= 4 else '******'
    step = 'verify_otp' if request.session.get('db_pin_reset_mobile_ok') and _dj_cache.get(otp_cache_key) else 'mobile'
    error_msg = ''
    info_msg = ''
    status_code = 200

    if request.method == 'POST':
        action = (request.POST.get('action') or 'send_reset_otp').strip()
        if action == 'send_reset_otp':
            if is_rate_limited('db_pin_reset_req', rl_id, limit=5):
                error_msg = 'Too many PIN reset requests. Please wait 15 minutes.'
                status_code = 429
            else:
                entered_mob = _normalize_mobile_10(request.POST.get('recovery_mobile'))
                if len(entered_mob) != 10 or not _hmac.compare_digest(entered_mob, rec_mobile):
                    record_rate_hit('db_pin_reset_req', rl_id, window_seconds=900)
                    error_msg = 'Entered mobile number does not match the registered Database Recovery Mobile.'
                    status_code = 403
                else:
                    record_rate_hit('db_pin_reset_req', rl_id, window_seconds=900)
                    otp_code = f"{_secrets.randbelow(900000) + 100000}"
                    _dj_cache.set(otp_cache_key, make_password(otp_code), timeout=600)
                    request.session['db_pin_reset_mobile_ok'] = True
                    from core.sms_service import send_sms_otp
                    from payments.whatsapp_service import send_whatsapp_auto_notification

                    ok_sms, sms_msg = send_sms_otp(rec_mobile, otp_code)
                    sms_only = SystemSetting.get_value('DB_RESET_SMS_ONLY', 'False').lower() == 'true'

                    if ok_sms:
                        step = 'verify_otp'
                        info_msg = f"Mobile {masked_mobile} verified! Enter the 6-digit Reset OTP sent via SMS to {masked_mobile}."
                    elif sms_only:
                        _dj_cache.delete(otp_cache_key)
                        request.session.pop('db_pin_reset_mobile_ok', None)
                        error_msg = f"SMS OTP failed ({sms_msg}). Strict SMS-Only mode is enabled."
                        status_code = 400
                    else:
                        admin_email = (
                            SystemSetting.get_value('ADMIN_NOTIFICATION_EMAIL', '').strip()
                            or os.environ.get('ADMIN_DEFAULT_EMAIL', 'korlancehr@gmail.com')
                        )
                        html = f"""
                        <div style="font-family:Arial,sans-serif;max-width:520px;margin:0 auto;padding:20px;border:1px solid #e2e8f0;border-radius:12px;">
                          <h3 style="color:#4c1d95;margin-top:0;">Database &amp; Settings Passcode Reset OTP</h3>
                          <p>Mobile number verification passed for <strong>******{rec_mobile[-4:]}</strong>.</p>
                          <div style="font-size:28px;font-weight:800;letter-spacing:6px;padding:14px 18px;background:#f5f3ff;border:1px solid #ddd6fe;border-radius:10px;text-align:center;color:#3b1a8f;margin:16px 0;">
                            {otp_code}
                          </div>
                          <p style="font-size:13px;color:#475569;">This OTP expires in <strong>10 minutes</strong>. Configure Twilio/Fast2SMS in Admin Settings to send this directly via SMS.</p>
                        </div>
                        """
                        ok_mail, _ = dispatch_email_message(
                            subject=f"[KORLANCE] Passcode Reset OTP: {otp_code}",
                            html_content=html,
                            text_content=f"Security Passcode Reset OTP (valid 10 min): {otp_code}",
                            recipient_email=admin_email,
                            recipient_name='Korlance Superuser',
                            inline_logo=False,
                        )
                        ok_wa, _ = send_whatsapp_auto_notification(
                            f"KORLANCE Security Passcode Reset OTP: {otp_code} (valid 10 minutes).",
                            to_number=rec_mobile,
                        )
                        step = 'verify_otp'
                        if ok_wa and ok_mail:
                            info_msg = f"Mobile {masked_mobile} verified! Enter the 6-digit Reset OTP sent to {admin_email} & WhatsApp."
                        elif ok_mail:
                            info_msg = f"Mobile {masked_mobile} verified! Enter the 6-digit Reset OTP sent to your email ({admin_email})."
                        elif ok_wa:
                            info_msg = f"Mobile {masked_mobile} verified! Enter the 6-digit Reset OTP sent to WhatsApp."
                        else:
                            error_msg = f"Mobile {masked_mobile} verified, but OTP email delivery failed — check your SMTP App Password."
                            step = 'mobile'
                            status_code = 500
        elif action == 'confirm_reset_pin':
            step = 'verify_otp'
            otp_hash = _dj_cache.get(otp_cache_key)
            if not request.session.get('db_pin_reset_mobile_ok') or not otp_hash:
                step = 'mobile'
                error_msg = 'Reset session expired. Please verify your recovery mobile number again.'
                status_code = 400
            elif is_rate_limited('db_pin_reset_otp', rl_id, limit=5):
                _dj_cache.delete(otp_cache_key)
                request.session.pop('db_pin_reset_mobile_ok', None)
                error_msg = 'Too many wrong OTP attempts. Please request a fresh OTP after 15 minutes.'
                status_code = 429
            else:
                otp_val = ''.join(ch for ch in (request.POST.get('otp_code') or '') if ch.isdigit())
                new_pin = ''.join(ch for ch in (request.POST.get('new_pin') or '') if ch.isdigit())
                confirm_pin = ''.join(ch for ch in (request.POST.get('confirm_pin') or '') if ch.isdigit())
                if not check_password(otp_val, otp_hash):
                    record_rate_hit('db_pin_reset_otp', rl_id, window_seconds=900)
                    error_msg = 'Invalid 6-digit Reset OTP.'
                    status_code = 400
                elif len(new_pin) != 6 or new_pin != confirm_pin:
                    error_msg = 'New Passcode and Confirm Passcode must match and be 6 digits.'
                    status_code = 400
                elif len(set(new_pin)) == 1 or new_pin in ('123456', '654321', '012345'):
                    error_msg = 'Choose a stronger 6-digit passcode.'
                    status_code = 400
                else:
                    SystemSetting.set_value('DB_MANAGER_PIN_HASH', make_password(new_pin), 'Hashed 6-digit Database Management PIN')
                    _dj_cache.delete(otp_cache_key)
                    request.session.pop('db_pin_reset_mobile_ok', None)
                    reset_rate_limit('db_pin_unlock', rl_id)
                    reset_rate_limit('db_pin_reset_req', rl_id)
                    reset_rate_limit('db_pin_reset_otp', rl_id)
                    request.session['db_pin_unlocked_at'] = _time.time()
                    messages.success(request, 'Database Passcode reset successfully! Database Management unlocked.')
                    return redirect('admin_dashboard:database_browser')

    return render(request, 'admin_portal/database_pin_gate.html', {
        'mode': 'reset',
        'reset_step': step,
        'error_msg': error_msg,
        'info_msg': info_msg,
        'masked_mobile': masked_mobile,
    }, status=status_code)


@user_passes_test(is_admin, login_url='admin_dashboard:login')
@require_POST
def database_pin_lock_view(request):
    """Immediately lock the Database Management PIN session."""
    request.session.pop('db_pin_unlocked_at', None)
    messages.info(request, 'Database Management locked.')
    return redirect('admin_dashboard:database_pin_gate')

DATABASE_MODELS = {
    'students': {
        'name': 'Candidates (Students)',
        'model': Student,
        'icon': 'fa-solid fa-users',
        'display_fields': ['id', 'full_name', 'email', 'mobile_number', 'domain', 'picked_status', 'is_paid', 'created_at'],
        'form_fields': ['full_name', 'college_name', 'mobile_number', 'email', 'domain', 'picked_status', 'assigned_interviewer', 'is_paid', 'paid_amount'],
        'search_fields': ['full_name', 'email', 'mobile_number', 'college_name'],
    },
    'results': {
        'name': 'Examination Results',
        'model': ExaminationResult,
        'icon': 'fa-solid fa-square-poll-vertical',
        'display_fields': ['id', 'student', 'domain', 'total_marks_obtained', 'percentage', 'performance_category', 'created_at'],
        'form_fields': ['student', 'domain', 'total_questions', 'correct_answers', 'incorrect_answers', 'unanswered_questions', 'total_marks_obtained', 'percentage', 'performance_category', 'category_code'],
        'search_fields': ['student__full_name', 'student__email'],
    },
    'attempts': {
        'name': 'Exam Attempts',
        'model': ExaminationAttempt,
        'icon': 'fa-solid fa-user-clock',
        'display_fields': ['id', 'student', 'domain', 'status', 'submission_type', 'started_at', 'submitted_at'],
        'form_fields': ['student', 'domain', 'status', 'submission_type', 'total_questions'],
        'search_fields': ['student__full_name', 'student__email'],
    },
    'questions': {
        'name': 'Question Bank',
        'model': Question,
        'icon': 'fa-solid fa-database',
        'display_fields': ['id', 'question_text', 'question_type', 'domain', 'difficulty', 'correct_option', 'is_active'],
        'form_fields': ['domain', 'question_type', 'difficulty', 'question_text', 'option_a', 'option_b', 'option_c', 'option_d', 'correct_option', 'marks', 'is_active'],
        'search_fields': ['question_text'],
    },
    'domains': {
        'name': 'Technical Domains',
        'model': Domain,
        'icon': 'fa-solid fa-layer-group',
        'display_fields': ['id', 'name', 'slug', 'interview_type', 'is_active'],
        'form_fields': ['name', 'slug', 'interview_type', 'is_technical', 'is_active'],
        'search_fields': ['name', 'slug'],
    },
    'proctoring': {
        'name': 'Proctoring Logs',
        'model': ProctoringLog,
        'icon': 'fa-solid fa-shield-halved',
        'display_fields': ['id', 'student', 'incident_type', 'severity', 'reviewed', 'timestamp'],
        'form_fields': ['student', 'attempt', 'incident_type', 'severity', 'details', 'reviewed', 'admin_notes'],
        'search_fields': ['student__full_name', 'incident_type', 'details'],
    },
    'emails': {
        'name': 'Email Delivery Logs',
        'model': EmailDeliveryLog,
        'icon': 'fa-solid fa-envelope',
        'display_fields': ['id', 'student', 'recipient_email', 'email_type', 'status', 'sent_at'],
        'form_fields': ['student', 'recipient_email', 'recipient_name', 'email_type', 'subject', 'status'],
        'search_fields': ['recipient_email', 'subject'],
    },
    'payment_offers': {
        'name': 'Payment Screenshots & Offers',
        'model': PaymentOffer,
        'icon': 'fa-solid fa-receipt',
        'display_fields': ['id', 'student', 'upi_amount', 'upi_utr', 'upi_screenshot', 'status', 'paid_at'],
        'form_fields': ['student', 'payment_method', 'upi_id', 'upi_amount', 'upi_utr', 'upi_screenshot', 'status', 'actual_price', 'discounted_price', 'offer_letter_released'],
        'search_fields': ['student__full_name', 'student__email', 'upi_utr', 'razorpay_payment_id'],
    },
    'enrollments': {
        'name': 'Course Enrollments & Shots',
        'model': CourseEnrollment,
        'icon': 'fa-solid fa-image',
        'display_fields': ['id', 'name', 'email', 'course', 'amount', 'upi_screenshot', 'status', 'created_at'],
        'form_fields': ['course', 'name', 'email', 'phone', 'amount', 'upi_screenshot', 'status', 'razorpay_payment_id'],
        'search_fields': ['name', 'email', 'phone', 'razorpay_payment_id'],
    },
    'settings': {
        'name': 'System Settings',
        'model': SystemSetting,
        'icon': 'fa-solid fa-gear',
        'display_fields': ['id', 'key', 'value', 'description'],
        'form_fields': ['key', 'value', 'description'],
        'search_fields': ['key', 'value', 'description'],
        'superuser_only': True,
    },
    'users': {
        'name': 'Admin User Accounts',
        'model': User,
        'icon': 'fa-solid fa-user-shield',
        'display_fields': ['id', 'username', 'email', 'is_staff', 'is_superuser', 'last_login', 'date_joined'],
        'form_fields': ['username', 'first_name', 'last_name', 'email', 'is_active', 'is_staff', 'is_superuser'],
        'search_fields': ['username', 'email'],
        'superuser_only': True,
    },
}

def _style_form(form):
    for name, field in form.fields.items():
        css = field.widget.attrs.get('class', '')
        if 'checkbox' in field.widget.__class__.__name__.lower():
            field.widget.attrs['class'] = (css + ' form-check-input').strip()
        elif 'select' in field.widget.__class__.__name__.lower():
            field.widget.attrs['class'] = (css + ' form-select').strip()
        else:
            field.widget.attrs['class'] = (css + ' form-control').strip()

@user_passes_test(is_admin, login_url='admin_dashboard:login')
def database_browser_view(request, model_name='students'):
    """
    Direct Database CRUD browser for platform models with superuser separation & secret masking.
    """
    if model_name not in DATABASE_MODELS:
        model_name = 'students'

    model_info = DATABASE_MODELS[model_name]
    if model_info.get('superuser_only') and not request.user.is_superuser:
        return HttpResponse('Forbidden: Superuser privileges required for this table.', status=403)
    pin_redirect = _require_db_pin_redirect(request)
    if pin_redirect is not None:
        return pin_redirect
    model_cls = model_info['model']

    q = request.GET.get('q', '').strip()
    queryset = model_cls.objects.all().order_by('-id')

    if q and model_info.get('search_fields'):
        q_obj = Q()
        for field in model_info['search_fields']:
            q_obj |= Q(**{f"{field}__icontains": q})
        queryset = queryset.filter(q_obj)

    total_records = queryset.count()
    paginator = Paginator(queryset, 50)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)

    # Prepare model tabs with record counts (omit superuser-only tabs for non-superusers)
    model_tabs = []
    for key, info in DATABASE_MODELS.items():
        if info.get('superuser_only') and not request.user.is_superuser:
            continue
        try:
            cnt = info['model'].objects.count()
        except Exception:
            cnt = 0
        model_tabs.append({
            'key': key,
            'name': info['name'],
            'icon': info['icon'],
            'count': cnt,
            'is_active': (key == model_name),
        })

    from django.db.models.fields.files import FieldFile

    # Prepare column headers and row cells (mask secret SystemSetting values & preview uploaded files)
    fields = model_info['display_fields']
    rows = []
    for record in page_obj:
        cells = []
        for f in fields:
            val = getattr(record, f, None)
            is_file = isinstance(val, FieldFile)
            file_url = ''
            file_name = ''
            if is_file:
                if getattr(val, 'name', ''):
                    try:
                        file_url = val.url
                        file_name = os.path.basename(val.name)
                    except Exception:
                        file_url = ''
                val = file_name or ''
            elif callable(val):
                try:
                    val = val()
                except Exception:
                    val = str(val)
            if model_cls == SystemSetting and f == 'value' and is_sensitive_setting_key(getattr(record, 'key', '')):
                val = '******** (Masked Secret)'
            cells.append({
                'field': f,
                'val': val,
                'is_bool': isinstance(val, bool),
                'is_date': isinstance(val, (datetime, date)),
                'is_file': is_file,
                'file_url': file_url,
                'file_name': file_name,
            })
        rows.append({
            'id': record.id,
            'record': record,
            'cells': cells,
        })

    context = {
        'model_name': model_name,
        'model_info': model_info,
        'model_tabs': model_tabs,
        'page_obj': page_obj,
        'rows': rows,
        'fields': fields,
        'q': q,
        'total_records': total_records,
    }
    return render(request, 'admin_portal/database_crud.html', context)

@user_passes_test(is_admin, login_url='admin_dashboard:login')
def database_record_create_view(request, model_name):
    """
    Generic Record Creator with strict field allowlists, superuser gates, and password policy validation.
    """
    if model_name not in DATABASE_MODELS:
        return redirect('admin_dashboard:database_browser')

    model_info = DATABASE_MODELS[model_name]
    if model_info.get('superuser_only') and not request.user.is_superuser:
        return HttpResponse('Forbidden: Superuser privileges required for this model.', status=403)
    pin_redirect = _require_db_pin_redirect(request)
    if pin_redirect is not None:
        return pin_redirect
    model_cls = model_info['model']

    FormClass = modelform_factory(model_cls, fields=model_info['form_fields'])

    if request.method == 'POST':
        form = FormClass(request.POST, request.FILES)
        if form.is_valid():
            obj = form.save(commit=False)
            pwd_ok = True
            if model_cls == User:
                raw_pwd = request.POST.get('user_password', '').strip()
                if not request.user.is_superuser:
                    obj.is_superuser = False
                if raw_pwd:
                    try:
                        validate_password(raw_pwd, user=obj)
                        obj.set_password(raw_pwd)
                    except ValidationError as verr:
                        pwd_ok = False
                        form.add_error(None, verr.messages)
                else:
                    pwd_ok = False
                    form.add_error(None, "A strong password is required when creating an administrator account.")
            if pwd_ok:
                obj.save()
                messages.success(request, f"New record successfully created in {model_info['name']}.")
                return redirect('admin_dashboard:database_model', model_name=model_name)
    else:
        form = FormClass()

    _style_form(form)

    context = {
        'model_name': model_name,
        'model_info': model_info,
        'form': form,
        'is_edit': False,
        'is_user_model': (model_cls == User),
    }
    return render(request, 'admin_portal/database_form.html', context)

@user_passes_test(is_admin, login_url='admin_dashboard:login')
def database_record_edit_view(request, model_name, record_id):
    """
    Generic Record Editor with strict field allowlists, superuser gates, and password policy validation.
    """
    if model_name not in DATABASE_MODELS:
        return redirect('admin_dashboard:database_browser')

    model_info = DATABASE_MODELS[model_name]
    if model_info.get('superuser_only') and not request.user.is_superuser:
        return HttpResponse('Forbidden: Superuser privileges required for this model.', status=403)
    pin_redirect = _require_db_pin_redirect(request)
    if pin_redirect is not None:
        return pin_redirect
    model_cls = model_info['model']
    record = get_object_or_404(model_cls, id=record_id)

    FormClass = modelform_factory(model_cls, fields=model_info['form_fields'])

    if request.method == 'POST':
        form = FormClass(request.POST, request.FILES, instance=record)
        if form.is_valid():
            obj = form.save(commit=False)
            pwd_ok = True
            if model_cls == User:
                if not request.user.is_superuser:
                    obj.is_superuser = record.is_superuser
                raw_pwd = request.POST.get('user_password', '').strip()
                if raw_pwd:
                    try:
                        validate_password(raw_pwd, user=obj)
                        obj.set_password(raw_pwd)
                    except ValidationError as verr:
                        pwd_ok = False
                        form.add_error(None, verr.messages)
            if pwd_ok:
                obj.save()
                messages.success(request, f"Record #{record_id} in {model_info['name']} updated successfully.")
                return redirect('admin_dashboard:database_model', model_name=model_name)
    else:
        form = FormClass(instance=record)

    _style_form(form)

    context = {
        'model_name': model_name,
        'model_info': model_info,
        'record': record,
        'form': form,
        'is_edit': True,
        'is_user_model': (model_cls == User),
    }
    return render(request, 'admin_portal/database_form.html', context)

@user_passes_test(is_admin, login_url='admin_dashboard:login')
def database_record_delete_view(request, model_name, record_id):
    """
    Generic Record Deletion handler.
    """
    if model_name not in DATABASE_MODELS:
        return redirect('admin_dashboard:database_browser')

    model_info = DATABASE_MODELS[model_name]
    if model_info.get('superuser_only') and not request.user.is_superuser:
        return HttpResponse('Forbidden: Superuser privileges required for this model.', status=403)
    pin_redirect = _require_db_pin_redirect(request)
    if pin_redirect is not None:
        return pin_redirect
    model_cls = model_info['model']
    record = get_object_or_404(model_cls, id=record_id)

    if request.method == 'POST':
        if model_cls == User and record.id == request.user.id:
            messages.error(request, "Security protection: You cannot delete your currently active administrator account.")
            return redirect('admin_dashboard:database_model', model_name=model_name)

        record.delete()
        messages.success(request, f"Record #{record_id} permanently deleted from {model_info['name']}.")
        return redirect('admin_dashboard:database_model', model_name=model_name)

    context = {
        'model_name': model_name,
        'model_info': model_info,
        'record': record,
    }
    return render(request, 'admin_portal/database_confirm_delete.html', context)
