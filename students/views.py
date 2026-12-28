"""
Students Passkey Verification and Invitation Access Views for KORLANCE
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from core.security import (
    build_safe_base_url,
    extract_client_ip,
    is_rate_limited,
    record_rate_hit,
    reset_rate_limit,
)
from students.models import Student

RESEND_COOLDOWN_SECONDS = 30
PASSKEY_MAX_ATTEMPTS = 5
PASSKEY_LOCKOUT_SECONDS = 300


def _get_resend_cooldown_seconds(request, student_id):
    """Return remaining cooldown seconds for candidate passkey resend."""
    import math
    import time

    cooldown = request.session.get('passkey_resend_cooldown')
    if not isinstance(cooldown, dict) or cooldown.get('student_id') != student_id:
        return 0
    remaining = float(cooldown.get('until', 0)) - time.time()
    return max(0, math.ceil(remaining)) if remaining > 0 else 0


def passkey_verify_view(request):
    """
    Branded 6-digit passkey gate shown before Exam Instructions for invited / re-tested candidates.
    Prevents unauthorized retakes after exam submission.
    """
    import hmac

    student_id = request.session.get('student_id')
    if not student_id:
        return redirect('home')

    student = get_object_or_404(Student, id=student_id)
    already_completed = student.results.exists()
    if already_completed:
        request.session.pop('passkey_verified_key', None)
        return render(request, 'student/verify_passkey.html', {
            'student': student,
            'already_completed': True,
            'resend_cooldown_seconds': 0,
        })

    if not student.passkey_required:
        return redirect('examinations:instructions')

    expected_key = f"{student.id}:{student.exam_passkey}"
    if request.session.get('passkey_verified_key') == expected_key:
        return redirect('examinations:instructions')

    if request.method == 'POST':
        client_ip = extract_client_ip(request) or 'anon'
        rl_id = f"{student.id}:{client_ip}"
        if is_rate_limited('passkey_verify', rl_id, limit=PASSKEY_MAX_ATTEMPTS):
            messages.error(
                request,
                'Too many incorrect passkey attempts. Please wait 5 minutes or request a new passkey email.'
            )
            return render(request, 'student/verify_passkey.html', {
                'student': student,
                'already_completed': False,
                'resend_cooldown_seconds': _get_resend_cooldown_seconds(request, student.id),
            }, status=429)

        entered = (request.POST.get('passkey') or '').strip()
        if entered and student.exam_passkey and hmac.compare_digest(entered, student.exam_passkey):
            reset_rate_limit('passkey_verify', rl_id)
            request.session['passkey_verified_key'] = expected_key
            request.session.pop('passkey_resend_cooldown', None)
            request.session.set_expiry(3600)
            return redirect('examinations:instructions')
        record_rate_hit('passkey_verify', rl_id, window_seconds=PASSKEY_LOCKOUT_SECONDS)
        messages.error(
            request,
            'Invalid 6-digit passkey. Please check the exact passkey sent to your registered email address.'
        )

    return render(request, 'student/verify_passkey.html', {
        'student': student,
        'already_completed': False,
        'resend_cooldown_seconds': _get_resend_cooldown_seconds(request, student.id),
    })


def resend_passkey_view(request):
    """
    Resends a new unique 6-digit passkey and invitation link to an authorized candidate's email
    when requested from the Passkey Verification page (enforces a 30-second resend cooldown).
    """
    import time

    if request.method != 'POST':
        return redirect('students:passkey_verify')

    student_id = request.session.get('student_id')
    if not student_id:
        return redirect('home')

    student = get_object_or_404(Student, id=student_id)
    if student.results.exists():
        return redirect('students:passkey_verify')

    if not (student.invitation_sent or student.passkey_required):
        request.session.pop('student_id', None)
        request.session.pop('passkey_verified_key', None)
        messages.error(
            request,
            'You are unauthorized to take the exam. Only invited candidates can request an exam passkey.'
        )
        return redirect('home')

    cooldown_remaining = _get_resend_cooldown_seconds(request, student.id)
    if cooldown_remaining > 0:
        messages.warning(
            request,
            f"Please wait {cooldown_remaining} seconds before requesting another passkey email."
        )
        return redirect('students:passkey_verify')

    request.session.pop('passkey_verified_key', None)

    from email_service.mailer import send_invitation_email

    base_url = build_safe_base_url(request)
    email_ok = False
    email_msg = ''
    try:
        email_ok, email_msg = send_invitation_email(student, base_url=base_url, regenerate_passkey=True)
    except Exception as exc:
        email_msg = str(exc)

    if email_ok:
        request.session['passkey_resend_cooldown'] = {
            'student_id': student.id,
            'until': time.time() + RESEND_COOLDOWN_SECONDS,
        }
        messages.success(
            request,
            f"A new examination link and unique 6-digit passkey have been sent to {student.email}. Please check your Inbox or Spam folder."
        )
    else:
        messages.error(
            request,
            f"Could not resend examination passkey email right now ({email_msg or 'email service unavailable'}). Please contact the Administrator."
        )

    return redirect('students:passkey_verify')


def invite_access_view(request, token):
    """
    Direct access view via secure invitation link.
    Routes authorized candidates to the 6-digit passkey popup before Exam Instructions.
    """
    student = get_object_or_404(Student, invitation_token=token)
    if not (student.invitation_sent or student.passkey_required or student.results.exists()):
        request.session.pop('student_id', None)
        request.session.pop('passkey_verified_key', None)
        messages.error(
            request,
            'You are unauthorized to take the exam. Please wait for your official KORLANCE examination invitation email.'
        )
        return redirect('home')

    request.session['student_id'] = student.id
    request.session['student_name'] = student.full_name
    request.session['student_domain'] = student.domain.name

    if student.results.exists() or student.passkey_required:
        expected_key = f"{student.id}:{student.exam_passkey}"
        if student.results.exists() or request.session.get('passkey_verified_key') != expected_key:
            return redirect('students:passkey_verify')

    return redirect('examinations:instructions')
