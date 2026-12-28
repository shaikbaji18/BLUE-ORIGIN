"""
Examination Engine Views for KORLANCE Online Assessment
Handles:
- Instructions and Candidate Declaration
- Examination start and randomized 50-MCQ attempt generation
- 40-Minute Proctored Live Interface
- Autosave API (JSON)
- Final Submission & Instant Evaluation
"""

import json
import random
from datetime import timedelta
from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.contrib import messages
from core.security import build_safe_base_url, extract_client_ip
from students.models import Student
from domains.models import Domain
from questions.models import Question
from examinations.models import ExaminationAttempt, StudentAnswer, CandidateDeclaration
from results.models import ExaminationResult
from email_service.mailer import send_completion_email, send_candidate_result_notification_email

def _is_passkey_verified(request, student):
    """Return True if student does not require a passkey or has verified the active passkey in session."""
    if not student.passkey_required:
        return True
    expected_key = f"{student.id}:{student.exam_passkey}"
    return request.session.get('passkey_verified_key') == expected_key


@never_cache
def instructions_view(request):
    """
    Official Examination Instructions Page.
    Includes candidate declaration and rules.
    """
    student_id = request.session.get('student_id')
    if not student_id:
        return redirect('home')

    student = get_object_or_404(Student, id=student_id)

    # Check if student already completed exam - redirect to passkey/locked notice or registration
    existing_result = ExaminationResult.objects.filter(student=student).first()
    if existing_result:
        return redirect('students:passkey_verify' if student.passkey_required else 'home')

    if not _is_passkey_verified(request, student):
        return redirect('students:passkey_verify')

    if request.method == 'POST':
        declaration_agreed = request.POST.get('declaration_agreed') == 'on'
        if not declaration_agreed:
            messages.error(request, "You must accept the candidate declaration to start the examination.")
            return render(request, 'student/instructions.html', {'student': student})

        # Record candidate declaration
        ip_addr = extract_client_ip(request)
        user_agent = (request.META.get('HTTP_USER_AGENT', '') or '')[:500]

        CandidateDeclaration.objects.create(
            student=student,
            agreed=True,
            ip_address=ip_addr,
            user_agent=user_agent
        )

        return redirect('examinations:start')

    return render(request, 'student/instructions.html', {'student': student})

def exam_start_view(request):
    """
    Initializes or resumes the 50-minute examination attempt.
    Selects 50 questions across 3 levels (Easy, Medium, Hard):
    - 10 Analytical Reasoning questions (in three levels: 4 Easy, 4 Medium, 2 Hard)
    - 10 English Grammar Basic questions (in three levels: 5 Easy, 3 Medium, 2 Hard)
    - 30 Domain Specific questions (in three levels: 10 Easy, 12 Medium, 8 Hard)
    Randomizes option order (A, B, C, D) for each candidate.
    """
    student_id = request.session.get('student_id')
    if not student_id:
        return redirect('home')

    student = get_object_or_404(Student, id=student_id)

    # If already has a completed result, redirect
    existing_result = ExaminationResult.objects.filter(student=student).first()
    if existing_result:
        return redirect('results:dashboard')

    if not _is_passkey_verified(request, student):
        return redirect('students:passkey_verify')

    # Look for existing in_progress attempt
    attempt = ExaminationAttempt.objects.filter(student=student, status='in_progress').first()

    if not attempt:
        domain = student.domain

        # 1. 8 Analytical Reasoning questions (Easy & Medium; standard labels maintained)
        a_easy = list(Question.objects.filter(question_type='analytical', difficulty='Easy', is_active=True).order_by('?')[:4])
        a_med = list(Question.objects.filter(question_type='analytical', difficulty='Medium', is_active=True).order_by('?')[:4])
        analytical_qs = a_easy + a_med
        if len(analytical_qs) < 8:
            remaining = 8 - len(analytical_qs)
            fallback = list(Question.objects.filter(question_type='analytical', is_active=True).exclude(id__in=[q.id for q in analytical_qs]).order_by('?')[:remaining])
            analytical_qs.extend(fallback)

        # 2. 7 Verbal English questions (Easy & Medium; standard labels maintained)
        e_easy = list(Question.objects.filter(question_type='english', difficulty='Easy', is_active=True).order_by('?')[:4])
        e_med = list(Question.objects.filter(question_type='english', difficulty='Medium', is_active=True).order_by('?')[:3])
        english_qs = e_easy + e_med
        if len(english_qs) < 7:
            remaining = 7 - len(english_qs)
            fallback = list(Question.objects.filter(question_type='english', is_active=True).exclude(id__in=[q.id for q in english_qs]).order_by('?')[:remaining])
            english_qs.extend(fallback)

        # 3. 15 Domain-based questions (Easy & Medium; standard labels maintained)
        d_easy = list(Question.objects.filter(domain=domain, question_type='domain', difficulty='Easy', is_active=True).order_by('?')[:8])
        d_med = list(Question.objects.filter(domain=domain, question_type='domain', difficulty='Medium', is_active=True).order_by('?')[:7])
        domain_qs = d_easy + d_med
        if len(domain_qs) < 15:
            remaining = 15 - len(domain_qs)
            fallback = list(Question.objects.filter(domain=domain, is_active=True).exclude(id__in=[q.id for q in domain_qs]).order_by('?')[:remaining])
            domain_qs.extend(fallback)

        selected_questions = analytical_qs + english_qs + domain_qs

        # Fallback if total is less than 30
        if len(selected_questions) < 30:
            remaining_needed = 30 - len(selected_questions)
            fallback = list(Question.objects.filter(is_active=True).exclude(id__in=[q.id for q in selected_questions]).order_by('?')[:remaining_needed])
            selected_questions.extend(fallback)

        # Shuffle question order so sections and difficulties are interleaved dynamically
        random.shuffle(selected_questions)

        now = timezone.now()
        ip_addr = extract_client_ip(request)
        user_agent = (request.META.get('HTTP_USER_AGENT', '') or '')[:500]

        request.session.set_expiry(3600)

        attempt = ExaminationAttempt.objects.create(
            student=student,
            domain=domain,
            total_questions=30,
            expires_at=now + timedelta(minutes=30),
            ip_address=ip_addr,
            browser_fingerprint=user_agent
        )

        # Create 50 StudentAnswer records with randomized options per candidate
        answer_records = []
        letter_map = ['A', 'B', 'C', 'D']
        for idx, q in enumerate(selected_questions):
            opts = [('A', q.option_a), ('B', q.option_b), ('C', q.option_c), ('D', q.option_d)]
            random.shuffle(opts)
            shuffled_correct = 'A'
            for opt_idx, (orig_letter, opt_text) in enumerate(opts):
                if orig_letter == q.correct_option:
                    shuffled_correct = letter_map[opt_idx]
                    break

            answer_records.append(
                StudentAnswer(
                    attempt=attempt,
                    question=q,
                    order_index=idx + 1,
                    option_a=opts[0][1],
                    option_b=opts[1][1],
                    option_c=opts[2][1],
                    option_d=opts[3][1],
                    correct_option=shuffled_correct,
                    selected_option='',
                    is_marked_for_review=False,
                    is_visited=(idx == 0) # Mark first question as visited
                )
            )
        StudentAnswer.objects.bulk_create(answer_records)

    return redirect('examinations:live')

@never_cache
def exam_live_view(request):
    """
    Renders the live proctored examination interface.
    """
    student_id = request.session.get('student_id')
    if not student_id:
        return redirect('home')

    student = get_object_or_404(Student, id=student_id)
    attempt = ExaminationAttempt.objects.filter(student=student, status='in_progress').first()

    # Once exam is completed, user cannot access exam anymore.
    # Moving backward redirects directly to the exam application page as requested.
    existing_result = ExaminationResult.objects.filter(student=student).first()
    if existing_result or not attempt:
        return redirect('home')

    # Server-side timer expiration check
    if attempt.is_expired:
        return evaluate_and_submit_attempt(request, attempt, submission_type='auto_timer')

    # Load 50 answers with questions
    student_answers = attempt.answers.select_related('question').order_by('order_index')

    questions_payload = [
        {
            'order_index': ans.order_index,
            'question_id': ans.question.id,
            'difficulty': ans.question.difficulty,
            'question_text': ans.question.question_text,
            'option_a': ans.option_a or ans.question.option_a,
            'option_b': ans.option_b or ans.question.option_b,
            'option_c': ans.option_c or ans.question.option_c,
            'option_d': ans.option_d or ans.question.option_d,
            'selected_option': ans.selected_option,
            'is_marked_for_review': ans.is_marked_for_review,
            'is_visited': ans.is_visited,
            'status_color': ans.status_color
        }
        for ans in student_answers
    ]

    context = {
        'student': student,
        'domain': student.domain,
        'attempt': attempt,
        'time_remaining_seconds': attempt.time_remaining_seconds,
        'questions_json': json.dumps(questions_payload),
    }

    return render(request, 'student/exam_interface.html', context)

@require_POST
def save_answer_api(request):
    """
    Continuous AJAX Autosave API.
    Enforces authenticated session & attempt ownership before saving responses.
    """
    student_id = request.session.get('student_id')
    if not student_id:
        return JsonResponse({'status': 'error', 'message': 'Authentication required.'}, status=401)

    try:
        data = json.loads(request.body)
        if not isinstance(data, dict):
            return JsonResponse({'status': 'error', 'message': 'Invalid JSON payload.'}, status=400)
        attempt_uuid = data.get('attempt_uuid')
        question_id = data.get('question_id')
        selected_option = str(data.get('selected_option', '') or '').strip().upper()
        is_marked = bool(data.get('is_marked_for_review', False))
        is_visited = bool(data.get('is_visited', True))

        if selected_option not in ('', 'A', 'B', 'C', 'D'):
            return JsonResponse({'status': 'error', 'message': 'Invalid answer option.'}, status=400)

        attempt = ExaminationAttempt.objects.select_related('student').get(
            attempt_uuid=attempt_uuid, status='in_progress'
        )
        if attempt.student_id != student_id or not _is_passkey_verified(request, attempt.student):
            return JsonResponse({'status': 'error', 'message': 'Forbidden.'}, status=403)

        # Check if time expired
        if attempt.is_expired:
            return JsonResponse({'status': 'expired', 'message': 'Examination time has expired.'})

        ans = StudentAnswer.objects.get(attempt=attempt, question_id=question_id)
        ans.selected_option = selected_option
        ans.is_marked_for_review = is_marked
        ans.is_visited = is_visited
        if selected_option:
            ans.answered_at = timezone.now()
        ans.save()

        return JsonResponse({'status': 'success'})
    except (ExaminationAttempt.DoesNotExist, StudentAnswer.DoesNotExist):
        return JsonResponse({'status': 'error', 'message': 'Active question attempt not found.'}, status=404)
    except Exception:
        return JsonResponse({'status': 'error', 'message': 'Unable to save answer.'}, status=400)

@require_POST
def exam_submit_view(request):
    """
    Handles candidate examination submission (manual or auto_timer).
    """
    student_id = request.session.get('student_id')
    if not student_id:
        return redirect('home')

    student = get_object_or_404(Student, id=student_id)
    if not _is_passkey_verified(request, student):
        return redirect('students:passkey_verify')
    attempt = ExaminationAttempt.objects.filter(student=student, status='in_progress').first()

    if not attempt:
        return redirect('results:dashboard')

    submission_type = (request.POST.get('submission_type', 'manual') or 'manual').strip()
    if submission_type not in ('manual', 'auto_timer', 'auto_cheating', 'proctor_disqualified'):
        submission_type = 'manual'
    return evaluate_and_submit_attempt(request, attempt, submission_type=submission_type)

def evaluate_and_submit_attempt(request, attempt, submission_type='manual'):
    """
    Evaluates answers against secure keys, awards marks, sets categories,
    sends automated emails asynchronously, and locks the attempt.
    High-performance bulk-update and non-blocking background email dispatch.
    """
    attempt.status = 'completed'
    attempt.submission_type = submission_type
    attempt.submitted_at = timezone.now()
    attempt.save(update_fields=['status', 'submission_type', 'submitted_at'])

    correct_count = 0
    incorrect_count = 0
    unanswered_count = 0

    answers = list(attempt.answers.select_related('question').all())

    for ans in answers:
        target_correct = ans.correct_option or ans.question.correct_option
        if not ans.selected_option:
            ans.is_correct = False
            ans.marks_awarded = 0
            unanswered_count += 1
        elif ans.selected_option == target_correct:
            ans.is_correct = True
            ans.marks_awarded = ans.question.marks # 2 marks
            correct_count += 1
        else:
            ans.is_correct = False
            ans.marks_awarded = 0
            incorrect_count += 1

    # Bulk update all answers in 1 single fast query instead of 30 round-trip queries
    StudentAnswer.objects.bulk_update(answers, ['is_correct', 'marks_awarded'])

    # Total score calculation out of 60 marks (30 questions * 2 marks)
    total_q = attempt.total_questions or 30
    total_marks = correct_count * 2
    percentage = Decimal(str(round((total_marks / 60) * 100, 2))) if total_q > 0 else Decimal('0.00')

    # Determine Performance Category (for admin evaluation only)
    category_name, category_code, remark = ExaminationResult.evaluate(total_marks)

    result, _ = ExaminationResult.objects.update_or_create(
        attempt=attempt,
        defaults={
            'student': attempt.student,
            'domain': attempt.domain,
            'total_questions': total_q,
            'correct_answers': correct_count,
            'incorrect_answers': incorrect_count,
            'unanswered_questions': unanswered_count,
            'total_marks_obtained': total_marks,
            'percentage': percentage,
            'performance_category': category_name,
            'category_code': category_code,
        }
    )

    # Disptach emails asynchronously in a background thread so the candidate receives results instantly (<50ms)
    base_url = build_safe_base_url(request) if request else ""
    import threading

    def _async_send_completion_emails(res_id, b_url):
        from django.db import close_old_connections
        close_old_connections()
        try:
            from results.models import ExaminationResult
            from email_service.mailer import send_completion_email, send_candidate_result_notification_email
            from core.models import SystemSetting

            res_obj = ExaminationResult.objects.select_related('student', 'domain').get(id=res_id)
            try:
                success, msg = send_completion_email(res_obj, base_url=b_url)
                print(f"[COMPLETION EMAIL RESULT]: success={success}, msg={msg}", flush=True)
            except Exception as e1:
                print(f"[ASYNC EMAIL ERROR] send_completion_email: {e1}", flush=True)

            try:
                admin_notif_email = SystemSetting.get_value('ADMIN_NOTIFICATION_EMAIL', 'korlancehr@gmail.com')
                success2, msg2 = send_candidate_result_notification_email(res_obj, recipient_email=admin_notif_email, base_url=b_url)
                print(f"[ADMIN NOTIFICATION EMAIL RESULT]: success={success2}, msg={msg2}", flush=True)
            except Exception as e2:
                print(f"[ASYNC EMAIL ERROR] send_candidate_result_notification_email: {e2}", flush=True)
        except Exception as e_main:
            print(f"[ASYNC THREAD ERROR]: {e_main}", flush=True)
        finally:
            close_old_connections()

    threading.Thread(target=_async_send_completion_emails, args=(result.id, base_url), daemon=False).start()

    return redirect('results:dashboard')
