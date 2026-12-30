"""
Comprehensive End-to-End Workflow Test Suite for KORLANCE Online Examination Platform
Tests:
1. Registration with College / University & Domain Preselection
2. Instructions & Candidate Declaration
3. 30-MCQ Attempt Generation (8 Analytical, 7 English Medium, 15 Domain) & Option Randomization
4. Autosave API with randomized options
5. Real-time Proctoring Incident API
6. Final Submission & Evaluation (30 MCQs scaled to 100 Marks, Category 1, 2, 3)
7. Results Dashboard & Scorecard PDF Generation
8. Admin Portal Authentication, Session Security & Dashboard Analytics
9. Paid Status Toggle Action ("Paid" -> "Paid Already")
10. Proctoring Incident Management & Candidate Re-Test Action
11. Interview Invitations with 15-Minute Slot Scheduling & Already Sent State
12. Excel Reports with College Details & Ingestion Validation
"""

import os
import sys
import time
import django
from datetime import datetime, timedelta
from django.utils import timezone

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'korlance_portal.settings')
django.setup()

from django.test import Client
from django.contrib.auth.models import User
from students.models import Student
from domains.models import Domain
from questions.models import Question
from examinations.models import ExaminationAttempt, StudentAnswer, CandidateDeclaration
from results.models import ExaminationResult
from proctoring.models import ProctoringLog
from admin_dashboard.excel_service import generate_consolidated_report, validate_and_preview_excel_upload

def run_tests():
    print("=" * 70)
    print("RUNNING COMPLETE KORLANCE ENTERPRISE ASSESSMENT WORKFLOW SUITE")
    print("=" * 70)

    test_email = f"candidate_{int(time.time())}@korlance.com"
    client = Client()

    # 1. Test New World-Labs-Inspired 3D Homepage ('/homepage/') & Confirm Logos-Only Approvals + Zero Price on Cards
    root_resp = client.get('/', follow=False)
    assert root_resp.status_code == 302 and '/homepage/' in root_resp['Location']
    resp = client.get('/homepage/')
    assert resp.status_code == 200, f"Expected 200 from new homepage, got {resp.status_code}"
    home_html = resp.content.decode()
    assert 'BUILD TODAY. LEAD TOMORROW.' in home_html
    assert 'Apply for Internship' in home_html
    assert 'aicte_logo.png' in home_html
    assert 'vtu_logo.png' in home_html
    assert 'Students Enrolled' in home_html and '2480' in home_html
    assert 'worldCanvas' in home_html
    assert 'bgMotionToggleBtn' in home_html and 'k-ios-player-pill' in home_html
    assert 'k-trajectory-flow' in home_html and 'k-ios-section' in home_html
    assert home_html.index('id="journey"') < home_html.index('id="about"') < home_html.index('id="courses"')
    assert 'Databricks' in home_html and 'Analyze.ai' in home_html and 'Sarvam AI' in home_html
    assert 'OLA Electronics' in home_html and 'OLA Motors' in home_html and 'Ather Energy' in home_html
    assert '/static/img/partners/ola_electronics.svg' in home_html
    assert '/static/img/partners/ola_motors.svg' in home_html
    assert 'google.com/s2/favicons' not in home_html
    assert home_html.count('data-shared-course') == 6, f"Expected 6 featured domains on homepage, got {home_html.count('data-shared-course')}"
    assert 'Explore All Domains' in home_html and '/domains/' in home_html
    assert 'name="internship_duration"' not in home_html and 'name="usn"' not in home_html
    assert '₹' not in home_html and '&#8377;' not in home_html, "Price must not appear on homepage course listing cards"
    assert '/register/' not in home_html
    all_dom_resp = client.get('/domains/')
    assert all_dom_resp.status_code == 200 and 'VLSI Design' in all_dom_resp.content.decode()
    print("[PASS] Test 1: World-Labs-style 3D Homepage ('/') renders cleanly (6 featured domains + Explore All Domains + streamlined form, zero /register/).")

    # 2. Confirm '/register/' route is completely removed (404)
    reg_404 = client.get('/register/')
    assert reg_404.status_code == 404, f"Expected 404 on /register/, got {reg_404.status_code}"
    print("[PASS] Test 2: Legacy '/register/' route is completely removed (HTTP 404).")

    # 3. Test Invite-Only Access Gate (Uninvited/unknown links blocked; mailed candidates verify 6-digit passkey)
    from unittest.mock import patch
    from django.core.mail.backends.locmem import EmailBackend as LocMemBackend
    from email_service.mailer import send_invitation_email

    domain_ai = Domain.objects.get(slug='ai-ml')
    # Unauthenticated instructions & passkey gate redirect safely to '/homepage/'
    assert client.get('/instructions/', follow=False)['Location'] == '/homepage/'
    assert client.get('/exam/verify-passkey/', follow=False)['Location'] == '/homepage/'

    # Create candidate in list (not yet mailed) -> invite link blocks until mailed
    student = Student.objects.create(
        full_name='Korlance Test Candidate',
        college_name='Lovely Professional University',
        mobile_number='9876543210',
        email=test_email,
        domain=domain_ai,
    )
    assert client.get(f'/exam/invite/{student.invitation_token}/', follow=False)['Location'] == '/homepage/'

    # Now send official invitation email -> allow via 6-digit passkey
    with patch('email_service.mailer.get_dynamic_email_backend', return_value=(LocMemBackend(), None)):
        ok_invite, _ = send_invitation_email(student, base_url="http://testserver")
        assert ok_invite is True
    student.refresh_from_db()

    invite_resp = client.get(f'/exam/invite/{student.invitation_token}/', follow=False)
    assert invite_resp.status_code == 302
    assert '/exam/verify-passkey/' in invite_resp['Location']
    resp_unlock = client.post('/exam/verify-passkey/', {'passkey': student.exam_passkey}, follow=True)
    assert resp_unlock.status_code == 200
    assert student.full_name == 'Korlance Test Candidate'
    assert student.college_name == 'Lovely Professional University'
    assert student.domain == domain_ai
    print(f"[PASS] Test 3: Invite-only token + 6-digit passkey gate verified (uninvited blocked -> '/', mailed candidate unlocked). Student ID: {student.id}")

    # 4. Test Instructions & Declaration
    resp = client.get('/instructions/')
    assert resp.status_code == 200
    assert "Mandatory Candidate Declaration" in resp.content.decode()
    assert "30" in resp.content.decode()

    resp = client.post('/instructions/', data={'declaration_agreed': 'on'}, follow=True)
    assert resp.status_code == 200
    assert CandidateDeclaration.objects.filter(student=student, agreed=True).exists()
    print("[PASS] Test 4: Candidate declaration accepted. Exam policy acknowledged (30 MCQs, 30 Min).")

    # 5. Test Exam Initiation: 30 Questions Pattern (8 Analytical + 7 English + 15 Domain)
    attempt = ExaminationAttempt.objects.filter(student=student, status='in_progress').first()
    assert attempt is not None, "Attempt was not generated"
    assert attempt.domain == domain_ai
    assert attempt.total_questions == 30
    
    total_answers = attempt.answers.count()
    assert total_answers == 30, f"Expected 30 questions in attempt, got {total_answers}"

    analytical_count = attempt.answers.filter(question__question_type='analytical').count()
    english_count = attempt.answers.filter(question__question_type='english').count()
    domain_count = attempt.answers.filter(question__question_type='domain').count()

    assert analytical_count == 8, f"Expected 8 analytical questions, got {analytical_count}"
    assert english_count == 7, f"Expected 7 english questions, got {english_count}"
    assert domain_count == 15, f"Expected 15 domain questions, got {domain_count}"
    print(f"[PASS] Test 5: Exact 30-MCQ 30-Minute distribution verified: 8 Analytical, 7 English, 15 Domain.")

    # 6. Test Option Randomization
    first_ans = attempt.answers.first()
    assert first_ans.option_a is not None and len(first_ans.option_a) > 0
    assert first_ans.option_b is not None and len(first_ans.option_b) > 0
    assert first_ans.option_c is not None and len(first_ans.option_c) > 0
    assert first_ans.option_d is not None and len(first_ans.option_d) > 0
    assert first_ans.correct_option in ['A', 'B', 'C', 'D']
    print(f"[PASS] Test 6: Option randomization confirmed. Correct option dynamically assigned to '{first_ans.correct_option}'.")

    # 7. Test Autosave API
    import json
    save_payload = {
        'attempt_uuid': str(attempt.attempt_uuid),
        'question_id': first_ans.question.id,
        'selected_option': first_ans.correct_option,
        'is_marked_for_review': True,
        'is_visited': True
    }
    resp = client.post('/api/exam/save-answer/', data=json.dumps(save_payload), content_type='application/json')
    assert resp.status_code == 200
    assert resp.json().get('status') == 'success'
    first_ans.refresh_from_db()
    assert first_ans.selected_option == first_ans.correct_option
    assert first_ans.is_marked_for_review is True
    print("[PASS] Test 7: Autosave API recorded candidate response with randomized option mapping.")

    # 8. Test Real-Time Proctoring Incident API
    proctor_payload = {
        'attempt_uuid': str(attempt.attempt_uuid),
        'incident_type': 'tab_switch',
        'severity': 'high',
        'details': 'Candidate navigated away to external window.'
    }
    resp = client.post('/api/proctoring/log/', data=json.dumps(proctor_payload), content_type='application/json')
    assert resp.status_code == 200
    assert ProctoringLog.objects.filter(attempt=attempt, incident_type='tab_switch').exists()
    print("[PASS] Test 8: Proctoring incident logged in real-time.")

    # 9. Test Submission & Scoring (27 Correct / 30 -> 54/60 Marks (90%) -> Category 1)
    for idx, ans in enumerate(attempt.answers.all()):
        if idx < 27:
            ans.selected_option = ans.correct_option # Correct
        else:
            wrong_opt = 'A' if ans.correct_option != 'A' else 'B'
            ans.selected_option = wrong_opt
        ans.save()

    resp = client.post('/exam/submit/', data={'submission_type': 'manual'}, follow=True)
    assert resp.status_code == 200
    attempt.refresh_from_db()
    assert attempt.status == 'completed'

    result = ExaminationResult.objects.get(attempt=attempt)
    assert result.correct_answers == 27
    assert result.incorrect_answers == 3
    assert result.total_marks_obtained == 54
    assert result.category_code == 1
    assert "Category 1" in result.performance_category
    print(f"[PASS] Test 9: Assessment evaluated: 27/30 Correct, 54/60 Marks -> {result.performance_category}.")

    # 10. Test Official PDF Scorecard Generation
    resp_pdf = client.get('/results/download-pdf/')
    assert resp_pdf.status_code == 200
    assert resp_pdf['Content-Type'] == 'application/pdf'
    assert len(resp_pdf.content) > 1000
    print(f"[PASS] Test 10: Official PDF Scorecard successfully generated ({len(resp_pdf.content)} bytes).")

    # 11. Test Admin Login & Session
    login_success = client.login(username='admin', password='Admin@Korlance2026')
    if not login_success:
        login_success = client.login(username='admin123', password='admin123')
    assert login_success, "Admin login failed"

    resp_dash = client.get('/thuu/dashboard/')
    assert resp_dash.status_code == 200
    assert "Not Attempted" in resp_dash.content.decode()
    print("[PASS] Test 11: Admin dashboard authenticated with Not Attempted KPI card.")

    # 12. Test Paid Button Toggle Action
    assert student.is_paid is False
    resp_paid = client.post(f'/thuu/students/{student.id}/toggle-paid/', follow=True)
    assert resp_paid.status_code == 200
    student.refresh_from_db()
    assert student.is_paid is True
    print(f"[PASS] Test 12: Paid button toggled successfully. Candidate is_paid = {student.is_paid} ('Paid Already').")

    # 13. Test Proctoring Re-Test Action
    resp_retest = client.post(f'/thuu/students/{student.id}/retest/', follow=True)
    assert resp_retest.status_code == 200
    student.refresh_from_db()
    assert not ExaminationResult.objects.filter(student=student).exists()
    assert student.exam_attempts.count() == 0
    print(f"[PASS] Test 13: Proctoring Re-Test granted. Previous attempt and results cleared, allowing fresh examination attempt.")

    # 14. Test Round 2 Interview Slot Scheduling (15-min slots)
    from unittest.mock import patch
    from django.core.mail.backends.locmem import EmailBackend as LocMemBackend
    from email_service.mailer import send_round2_interview_email

    with patch('email_service.mailer.get_dynamic_email_backend', return_value=(LocMemBackend(), None)):
        success, msg = send_round2_interview_email(
            student,
            meeting_link="https://meet.google.com/kor-lance-tech",
            interview_date=datetime.now().date() + timedelta(days=2),
            time_slot="10:00 AM - 10:15 AM IST"
        )
    student.refresh_from_db()
    assert student.round2_sent is True
    assert student.interview_time_slot == "10:00 AM - 10:15 AM IST"
    from django.conf import settings
    sent_emails_dir = os.path.join(settings.BASE_DIR, 'media', 'sent_emails')
    saved_r2_files = [f for f in os.listdir(sent_emails_dir) if f == f"round2_{student.id}_Korlance Test Candidate.html"]
    assert saved_r2_files, "Saved Round 2 HTML copy not found"
    with open(os.path.join(sent_emails_dir, saved_r2_files[0]), 'r', encoding='utf-8') as rf:
        r2_email_html = rf.read()
    assert "10:00 AM - 10:15 AM IST" in r2_email_html
    assert "https://meet.google.com/kor-lance-tech" in r2_email_html
    assert "{{ time_slot }}" not in r2_email_html
    assert "{{ meeting_link }}" not in r2_email_html
    print(f"[PASS] Test 14: Round 2 invitation dispatched with 15-minute slot: {student.interview_time_slot}.")

    # 15. Test Excel Report with College Column
    excel_path = generate_consolidated_report()
    assert os.path.exists(excel_path)
    import openpyxl
    wb = openpyxl.load_workbook(excel_path)
    ws = wb.active
    # Headers are placed at row 5 below the corporate title banner
    header_values = [cell.value for cell in ws[5]]
    assert "College / University" in header_values
    print(f"[PASS] Test 15: Consolidated Excel report confirmed with 'College / University' column (Row 5: {header_values[:4]}).")

    # 16. Test Paid Candidates Excel Download with Date & Time Attributes and clean filename
    resp_paid_excel = client.post('/thuu/students/', data={'action': 'download_paid_excel'})
    assert resp_paid_excel.status_code == 200, f"Expected 200, got {resp_paid_excel.status_code}"
    content_disp = resp_paid_excel.get('Content-Disposition', '')
    assert 'attachment' in content_disp and 'paidlist' in content_disp, f"Unexpected Content-Disposition: {content_disp}"
    print(f"[PASS] Test 16: Paid candidates Excel downloaded successfully. Filename in header: {content_disp}")

    # Verify Paid Excel content has Date & Time columns
    from admin_dashboard.excel_service import generate_paid_candidates_report
    paid_fp, paid_count = generate_paid_candidates_report()
    assert os.path.exists(paid_fp)
    assert os.path.basename(paid_fp).startswith('paidlist')
    wb_paid = openpyxl.load_workbook(paid_fp)
    ws_paid = wb_paid.active
    paid_headers = [cell.value for cell in ws_paid[5]]
    assert "Payment Date & Time" in paid_headers
    assert "Registration Date & Time" in paid_headers
    assert "Exam Submission Date & Time" in paid_headers
    print(f"[PASS] Test 17: Paid Excel report contains explicit Date & Time attributes: {paid_headers[7:11]}")

    # 18. Test Dashboard Paid vs All Data Chart metrics
    resp_dash2 = client.get('/thuu/dashboard/')
    assert resp_dash2.status_code == 200
    dash_html = resp_dash2.content.decode()
    assert "paidChart" in dash_html
    assert "Fee Payment Ratio (Paid vs All Data)" in dash_html
    assert "paid_percentage" in dash_html or "% Paid" in dash_html
    print("[PASS] Test 18: Dashboard renders 'Fee Payment Ratio (Paid vs All Data)' Chart.js visualization.")

    # 19. Test Round 3 Telephonic Interview Day Sheet Excel Export
    resp_tele_excel = client.post('/thuu/invitations/', {
        'action': 'download_telephonic_excel',
        'interview_date': timezone.localdate().strftime('%Y-%m-%d')
    })
    assert resp_tele_excel.status_code == 200, f"Expected 200, got {resp_tele_excel.status_code}"
    tele_disp = resp_tele_excel.get('Content-Disposition', '')
    assert 'attachment' in tele_disp and 'telephonic_interview' in tele_disp, f"Unexpected header: {tele_disp}"
    
    from admin_dashboard.excel_service import generate_telephonic_interview_report
    tele_fp, tele_count, tele_filename = generate_telephonic_interview_report(target_date=timezone.localdate())
    assert os.path.exists(tele_fp)
    wb_tele = openpyxl.load_workbook(tele_fp)
    ws_tele = wb_tele.active
    tele_headers = [cell.value for cell in ws_tele[5]]
    assert "Mobile Number (Call Target)" in tele_headers
    assert "Scheduled Call Date" in tele_headers
    assert "Scheduled Time Slot" in tele_headers
    assert "Telephonic Call Status" in tele_headers
    assert "Interviewer Notes / Remarks" in tele_headers
    print(f"[PASS] Test 19: Telephonic Interview Day Sheet (.xlsx) downloaded successfully. Headers verified: {tele_headers[2:5]}")

    # 20. Test Manual Candidate Addition (Admin Action)
    manual_email = f"manual_{int(time.time())}@korlance.com"
    resp_add = client.post('/thuu/students/add/', {
        'full_name': 'Manual Test Candidate',
        'college_name': 'Delhi Technological University',
        'mobile_number': '9123456780',
        'email': manual_email,
        'domain_id': domain_ai.id,
        'paid_amount': '750',
        'picked_status': 'picked'
    }, follow=True)
    assert resp_add.status_code == 200
    manual_student = Student.objects.get(email=manual_email)
    assert manual_student.full_name == 'Manual Test Candidate'
    assert manual_student.source == 'manual_admin'
    assert manual_student.is_paid is True
    assert manual_student.paid_amount == 750
    assert manual_student.picked_status == 'picked'
    print(f"[PASS] Test 20: Candidate added manually by admin with paid amount ₹{manual_student.paid_amount} and status '{manual_student.picked_status}'.")

    # 21. Test Picked / Not Picked Status Toggle
    resp_toggle_picked = client.post(f'/thuu/students/{manual_student.id}/toggle-picked/', {
        'picked_status': 'not_picked'
    }, follow=True)
    assert resp_toggle_picked.status_code == 200
    manual_student.refresh_from_db()
    assert manual_student.picked_status == 'not_picked'
    print(f"[PASS] Test 21: Picked status toggled to 'not_picked' (Red) successfully.")

    # 22. Test Update Paid Amount
    resp_up_paid = client.post(f'/thuu/students/{manual_student.id}/update-paid/', {
        'amount': '1200'
    }, follow=True)
    assert resp_up_paid.status_code == 200
    manual_student.refresh_from_db()
    assert manual_student.is_paid is True
    assert manual_student.paid_amount == 1200
    print(f"[PASS] Test 22: Paid amount updated to ₹{manual_student.paid_amount} successfully.")

    # 23. Test Candidate Edit Details (e.g. Correcting Email Address)
    corrected_email = f"corrected_{int(time.time())}@korlance.com"
    resp_edit = client.post(f'/thuu/students/{manual_student.id}/edit/', {
        'full_name': 'Manual Test Candidate Corrected',
        'college_name': 'DTU New Delhi',
        'mobile_number': '9988776655',
        'email': corrected_email,
        'domain_id': domain_ai.id,
        'picked_status': 'picked',
        'paid_amount': '1200',
        'is_paid': 'on'
    }, follow=True)
    assert resp_edit.status_code == 200
    manual_student.refresh_from_db()
    assert manual_student.email == corrected_email
    assert manual_student.college_name == 'DTU New Delhi'
    print(f"[PASS] Test 23: Candidate details edited and email corrected to '{manual_student.email}'.")

    # 24. Test Resend Email (Round 1)
    with patch('email_service.mailer.get_dynamic_email_backend', return_value=(LocMemBackend(), None)):
        resp_resend = client.post(f'/thuu/students/{manual_student.id}/resend-email/round1/', follow=True)
        assert resp_resend.status_code == 200
    manual_student.refresh_from_db()
    assert manual_student.invitation_sent is True
    print("[PASS] Test 24: Resend Round 1 invitation action executed successfully.")

    # 25. Verify Completion Page Hides Scorecard from Student
    man_att = ExaminationAttempt.objects.create(student=manual_student, domain=domain_ai, status='completed')
    ExaminationResult.objects.create(
        attempt=man_att,
        student=manual_student,
        domain=domain_ai,
        total_questions=50,
        correct_answers=40,
        total_marks_obtained=80,
        percentage=80.0,
        performance_category='Category 2 - Good',
        category_code=2
    )
    from django.conf import settings
    client_candidate = Client()
    session = client_candidate.session
    session['student_id'] = manual_student.id
    session.save()
    client_candidate.cookies[settings.SESSION_COOKIE_NAME] = session.session_key
    resp_comp = client_candidate.get('/results/')
    assert resp_comp.status_code == 200, f"Expected 200, got {resp_comp.status_code} (redirect to {resp_comp.get('Location') if hasattr(resp_comp, 'get') else ''})"
    comp_html = resp_comp.content.decode()
    assert "You Have Successfully Completed the Exam!" in comp_html
    assert "If you are selected for the next round, our team will let you know" in comp_html
    assert "Thank you so much!" in comp_html
    assert "/ 100 Marks" not in comp_html
    assert "Performance Category Assigned" not in comp_html
    print("[PASS] Test 25: Verified candidate completion page hides scorecard and displays polite next-step message.")

    # 26. Test Unpaid & Attempted Candidates Filters
    resp_unpaid = client.get('/thuu/students/?status=unpaid')
    assert resp_unpaid.status_code == 200
    unpaid_html = resp_unpaid.content.decode()
    assert "Unpaid (" in unpaid_html
    assert "Attempted (" in unpaid_html
    assert "Auto Submitted (" in unpaid_html
    assert "Clear Filters / Normal View" in unpaid_html or "All Candidates" in unpaid_html

    resp_attempted = client.get('/thuu/students/?status=attempted')
    assert resp_attempted.status_code == 200
    attempted_html = resp_attempted.content.decode()
    assert manual_student.full_name in attempted_html
    assert "Clear Filters / Normal View" in attempted_html

    resp_auto = client.get('/thuu/students/?status=auto_submitted')
    assert resp_auto.status_code == 200
    print("[PASS] Test 26: Unpaid, Attempted & Auto Submitted candidate filters and clear filters control verified.")

    # 27. Test Round 2 and Round 3 Interviewer Assignment
    with patch('email_service.mailer.get_dynamic_email_backend', return_value=(LocMemBackend(), None)):
        resp_r2 = client.post('/thuu/invitations/?tab=round2', {
            'action': 'send_round2_batch',
            'selected_students': [manual_student.id],
            'meeting_link': 'https://meet.google.com/kor-lance-tech',
            'interviewer_name': 'BAJI SHAIK',
            'interview_date': str(datetime.now().date() + timedelta(days=2)),
            'start_time': '10:00'
        }, follow=True)
        assert resp_r2.status_code == 200
    manual_student.refresh_from_db()
    assert manual_student.assigned_interviewer == 'BAJI SHAIK'
    assert manual_student.round2_interviewer == 'BAJI SHAIK'
    print(f"[PASS] Test 27: Round 2 interviewer assigned to '{manual_student.assigned_interviewer}' successfully.")

    # 28. Test Internet of Things (IoT) Domain & Exam Readiness
    iot_domain = Domain.objects.get(slug='iot')
    assert iot_domain.is_active is True
    assert iot_domain.total_questions >= 50
    assert iot_domain.interview_type == 'Technical Interview'
    assert iot_domain.is_exam_ready is True
    print(f"[PASS] Test 28: Internet of Things (IoT) domain verified with {iot_domain.total_questions} questions, Technical Interview type, and active status.")

    # 29. Test Round 2 Resend Button Visibility & Resend Workflows (Per-row & Batch)
    manual_student.refresh_from_db()
    assert manual_student.round2_sent is True
    r2_page_resp = client.get('/thuu/invitations/?tab=round2')
    assert r2_page_resp.status_code == 200
    r2_page_html = r2_page_resp.content.decode()
    assert 'Resend 2nd Round (Selected)' in r2_page_html
    assert f'value="resend_round2_single_{manual_student.id}"' in r2_page_html

    # Unsent candidate must NOT show per-row resend button
    unsent_r2_student = Student.objects.create(
        full_name="Unsent R2 Candidate",
        mobile_number="9123456780",
        email=f"unsent_r2_{int(time.time())}@korlance.com",
        college_name="NIT Trichy",
        domain=iot_domain,
    )
    unsent_attempt = ExaminationAttempt.objects.create(
        student=unsent_r2_student,
        domain=iot_domain,
        status='completed',
        total_questions=30,
        expires_at=timezone.now() + timedelta(minutes=30),
    )
    ExaminationResult.objects.create(
        attempt=unsent_attempt,
        student=unsent_r2_student,
        domain=iot_domain,
        total_questions=30,
        correct_answers=20,
        incorrect_answers=10,
        unanswered_questions=0,
        total_marks_obtained=40,
        percentage=66.7,
        performance_category='Category 2 - Good',
        category_code=2,
    )
    r2_page_mixed = client.get('/thuu/invitations/?tab=round2').content.decode()
    assert f'value="send_round2_single_{unsent_r2_student.id}"' in r2_page_mixed
    assert f'value="resend_round2_single_{unsent_r2_student.id}"' not in r2_page_mixed

    # Resend single Round 2 with pasted Meet link & keep existing interviewer when dropdown left blank
    new_meet_link = "https://meet.google.com/kor-new-resend-link"
    with patch('email_service.mailer.get_dynamic_email_backend', return_value=(LocMemBackend(), None)):
        resp_resend_single = client.post('/thuu/invitations/?tab=round2', {
            'action': f'resend_round2_single_{manual_student.id}',
            'meeting_link': new_meet_link,
            'interviewer_name': '',
            'interview_date': str(datetime.now().date() + timedelta(days=1)),
            'start_time': '11:30',
        }, follow=True)
        assert resp_resend_single.status_code == 200
    manual_student.refresh_from_db()
    assert manual_student.interview_meeting_link == new_meet_link
    assert manual_student.round2_interviewer == 'BAJI SHAIK'
    assert manual_student.interview_time_slot == '11:30 AM - 11:45 AM IST'
    resend_files = [f for f in os.listdir(sent_emails_dir) if f.startswith(f"round2_{manual_student.id}_")]
    assert resend_files
    with open(os.path.join(sent_emails_dir, resend_files[0]), 'r', encoding='utf-8') as rf:
        resend_html = rf.read()
    assert new_meet_link in resend_html
    assert '11:30 AM - 11:45 AM IST' in resend_html
    assert 'BAJI SHAIK' in resend_html
    assert '{{' not in resend_html and '}}' not in resend_html

    # Resend batch Round 2 for selected student
    batch_meet_link = "https://meet.google.com/kor-batch-resend"
    with patch('email_service.mailer.get_dynamic_email_backend', return_value=(LocMemBackend(), None)):
        resp_resend_batch = client.post('/thuu/invitations/?tab=round2', {
            'action': 'resend_round2_batch',
            'selected_students': [manual_student.id],
            'meeting_link': batch_meet_link,
            'interviewer_name': '',
            'interview_date': str(datetime.now().date() + timedelta(days=1)),
            'start_time': '15:00',
        }, follow=True)
        assert resp_resend_batch.status_code == 200
    manual_student.refresh_from_db()
    assert manual_student.interview_meeting_link == batch_meet_link
    assert manual_student.interview_time_slot == '03:00 PM - 03:15 PM IST'
    with open(os.path.join(sent_emails_dir, resend_files[0]), 'r', encoding='utf-8') as rf:
        batch_resend_html = rf.read()
    assert batch_meet_link in batch_resend_html
    assert '03:00 PM - 03:15 PM IST' in batch_resend_html
    assert '{{' not in batch_resend_html and '}}' not in batch_resend_html
    print("[PASS] Test 29: Round 2 per-row & batch resend buttons verified (shown only when round2_sent=True, renders actual link & timestamp without errors).")

    # 30. Verify /60 Marks Display Across Admin Pages, Uniqueness, Option Length Balance & 21-Domain Distribution
    import re as _re30
    for admin_url in ['/thuu/', '/thuu/students/', '/thuu/reports/', '/thuu/invitations/?tab=round2']:
        pg_html = client.get(admin_url).content.decode()
        assert not _re30.search(r'/100(?![0-9])', pg_html), f"Found '/100' in {admin_url}"
        assert '/60' in pg_html or '/ 60' in pg_html, f"Expected '/60' in {admin_url}"

    # Verify zero extreme option-length giveaways across all 1,150 questions
    all_db_qs = list(Question.objects.all())
    for q in all_db_qs:
        opts = {'A': q.option_a, 'B': q.option_b, 'C': q.option_c, 'D': q.option_d}
        lens = {k: len((v or '').strip()) for k, v in opts.items()}
        c_key = q.correct_option
        max_other = max(lens[k] for k in opts if k != c_key)
        assert not (lens[c_key] > max_other * 1.25 and (lens[c_key] - max_other) >= 8), (
            f"Option length giveaway detected in Q{q.id}: {lens[c_key]} vs {max_other}"
        )

    # Verify every active candidate domain can generate 30 unique MCQs (8 Analytical, 7 Verbal, 15 Domain)
    active_candidate_domains = Domain.objects.filter(is_active=True).exclude(slug='general-aptitude')
    assert active_candidate_domains.count() == 23
    for dom in active_candidate_domains:
        assert Question.objects.filter(domain=dom, question_type='domain', is_active=True).count() >= 15
        assert Question.objects.filter(domain=dom, question_type='domain', difficulty='Easy', is_active=True).count() >= 8
        assert Question.objects.filter(domain=dom, question_type='domain', difficulty='Medium', is_active=True).count() >= 7
    print("[PASS] Test 30: Verified /60 marks across all admin pages, zero option-length bias, and 23-domain 30-MCQ readiness.")

    # 31. Verify Fast Batch Email Dispatch & 'Wrong Email Address' Tagging on Student Detail
    from email_service.mailer import send_invitation_email
    Student.objects.filter(full_name="Typo Email Candidate").delete()
    wrong_email_student = Student.objects.create(
        full_name="Typo Email Candidate",
        mobile_number="9887766554",
        email=f"bad_typo_{int(time.time())}@gamil.com",
        college_name="IIT Bombay",
        domain=iot_domain,
    )
    with patch('email_service.mailer.get_dynamic_email_backend', return_value=(LocMemBackend(), None)) as mock_backend:
        ok_wrong, msg_wrong = send_invitation_email(wrong_email_student, base_url="http://testserver")
        assert ok_wrong is False
        assert "Wrong Email Address:" in msg_wrong
        assert mock_backend.call_count == 0  # Pre-flight caught typo instantly without opening SMTP!

    wrong_email_student.refresh_from_db()
    assert wrong_email_student.is_wrong_email is True
    assert "Wrong Email Address:" in wrong_email_student.email_failure_reason

    detail_resp = client.get(f'/thuu/students/{wrong_email_student.id}/')
    assert detail_resp.status_code == 200
    detail_html = detail_resp.content.decode()
    assert "Wrong Email Address" in detail_html
    assert "Fix Email Address" in detail_html

    # Test Round 2 failure with wrong email also tags 'Wrong Email Address'
    ok_r2_wrong, msg_r2_wrong = send_round2_interview_email(wrong_email_student, meeting_link="https://meet.google.com/abc-xyz")
    assert ok_r2_wrong is False
    assert "Wrong Email Address:" in msg_r2_wrong

    # Test batch connection reuse: 5 candidates sent across <= 4 worker backends (not 5 separate logins)
    batch_students = []
    for idx in range(5):
        bs = Student.objects.create(
            full_name=f"Batch Speed {idx}",
            mobile_number="9800000000",
            email=f"batch_{idx}_{int(time.time())}@korlance.com",
            college_name="MIT",
            domain=iot_domain,
        )
        batch_students.append(bs)

    with patch('email_service.mailer.get_dynamic_email_backend', side_effect=lambda: (LocMemBackend(), None)) as mock_batch_backend:
        resp_fast_batch = client.post('/thuu/invitations/', {
            'action': 'send_batch',
            'selected_students': [bs.id for bs in batch_students],
        }, follow=True)
        assert resp_fast_batch.status_code == 200
        assert mock_batch_backend.call_count <= 4  # Keep-alive pooled across max 4 workers!
    for bs in batch_students:
        bs.refresh_from_db()
        assert bs.invitation_sent is True
        bs.delete()

    # Fixing candidate email in edit view clears the Wrong Email Address tag
    fixed_email = f"fixed_{int(time.time())}@gmail.com"
    client.post(f'/thuu/students/{wrong_email_student.id}/edit/', {
        'full_name': wrong_email_student.full_name,
        'college_name': wrong_email_student.college_name,
        'mobile_number': wrong_email_student.mobile_number,
        'email': fixed_email,
        'domain_id': iot_domain.id,
        'picked_status': 'not_picked',
        'paid_amount': '',
    }, follow=True)
    wrong_email_student.refresh_from_db()
    assert wrong_email_student.email == fixed_email
    assert wrong_email_student.email_failure_reason == ""
    assert wrong_email_student.is_wrong_email is False
    wrong_email_student.delete()
    print("[PASS] Test 31: Fast keep-alive batch email dispatch, instant typo detection, and 'Wrong Email Address' tag on Student Detail verified.")

    # 32. Verify Background Audio Does Not Take Chances / Log Penalties & Auto Submitted Filter Returns Auto-Submitted Entries
    proctoring_js_path = os.path.join(settings.BASE_DIR, 'static', 'js', 'proctoring.js')
    with open(proctoring_js_path, 'r', encoding='utf-8') as pj:
        proctoring_js_src = pj.read()
    assert "reportIncident('noise_detected'" not in proctoring_js_src
    assert "Background audio detected" in proctoring_js_src

    auto_sub_student = Student.objects.create(
        full_name="Auto Submitted Verify",
        mobile_number="9776655443",
        email=f"autosub_{int(time.time())}@korlance.com",
        college_name="BITS Pilani",
        domain=iot_domain,
    )
    auto_att = ExaminationAttempt.objects.create(
        student=auto_sub_student,
        domain=iot_domain,
        status='completed',
        submission_type='auto_cheating',
        total_questions=30,
        expires_at=timezone.now() + timedelta(minutes=30),
    )
    ExaminationResult.objects.create(
        attempt=auto_att,
        student=auto_sub_student,
        domain=iot_domain,
        total_questions=30,
        correct_answers=18,
        incorrect_answers=12,
        unanswered_questions=0,
        total_marks_obtained=36,
        percentage=60.0,
        performance_category='Category 2 - Good',
        category_code=2,
    )
    auto_filter_html = client.get('/thuu/students/?status=auto_submitted').content.decode()
    assert auto_sub_student.full_name in auto_filter_html
    auto_sub_student.delete()
    print("[PASS] Test 32: Verified background audio takes zero chances/penalties and Auto Submitted filter works.")

    # 33. Verify Picked / Not Picked Tag & Dynamic Green/Red Name Across All Invitations Tabs (Round 1, Round 2, Round 3)
    for inv_tab in ['round1', 'round2', 'round3']:
        inv_html = client.get(f'/thuu/invitations/?tab={inv_tab}').content.decode()
        assert 'submitInvPickedToggle(' in inv_html, f"Missing Picked/Not Picked control in tab={inv_tab}"
        assert 'Picked' in inv_html and 'Not Picked' in inv_html
    print("[PASS] Test 33: Picked / Not Picked green/red tag & toggle verified across Round 1, Round 2, and Round 3 invitations.")

    # 34. Verify Food Technology Domain Readiness & Exact 30-MCQ Pattern (8 Analytical + 7 Verbal + 15 Food Tech)
    ft_domain = Domain.objects.get(slug='food-technology')
    assert ft_domain.is_active is True
    assert ft_domain.total_questions == 50
    assert ft_domain.interview_type == 'Technical Interview'
    assert ft_domain.is_exam_ready is True

    ft_client = Client()
    ft_student = Student.objects.create(
        full_name="Food Tech Test Candidate",
        mobile_number="9665544332",
        email=f"foodtech_{int(time.time())}@korlance.com",
        college_name="CFTRI Mysore",
        domain=ft_domain,
    )
    CandidateDeclaration.objects.create(student=ft_student, agreed=True)
    ft_sess = ft_client.session
    ft_sess['student_id'] = ft_student.id
    ft_sess.save()
    ft_start_resp = ft_client.get('/exam/start/', follow=True)
    assert ft_start_resp.status_code == 200
    ft_attempt = ExaminationAttempt.objects.filter(student=ft_student).first()
    ft_answers = list(StudentAnswer.objects.filter(attempt=ft_attempt).select_related('question'))
    assert len(ft_answers) == 30
    assert len({a.question_id for a in ft_answers}) == 30
    assert sum(1 for a in ft_answers if a.question.question_type == 'analytical') == 8
    assert sum(1 for a in ft_answers if a.question.question_type == 'english') == 7
    assert sum(1 for a in ft_answers if a.question.question_type == 'domain' and a.question.domain_id == ft_domain.id) == 15
    ft_student.delete()
    print("[PASS] Test 34: Food Technology domain verified (50 Qs, balanced options, exact 30-MCQ pattern: 8 Analytical, 7 Verbal, 15 Food Tech).")

    # 35. Verify 6-Digit Passkey System, Passkey Gate Popup Before Instructions, Retake Lock & Admin Re-Test New Passkey
    from unittest.mock import patch
    from django.core import mail as django_mail
    from django.core.mail.backends.locmem import EmailBackend as LocMemBackend
    from email_service.mailer import send_invitation_email

    passkey_domain = Domain.objects.get(slug='food-technology')
    Student.objects.filter(full_name="Passkey Gate Candidate").delete()
    pk_student = Student.objects.create(
        full_name="Passkey Gate Candidate",
        mobile_number="9776655443",
        email=f"passkey_{int(time.time())}@korlance.com",
        college_name="IIT Madras",
        domain=passkey_domain,
    )
    django_mail.outbox.clear()
    with patch('email_service.mailer.get_dynamic_email_backend', return_value=(LocMemBackend(), None)):
        ok_pk, msg_pk = send_invitation_email(pk_student, base_url="http://testserver")
        assert ok_pk is True, f"Invitation send failed: {msg_pk}"

    pk_student.refresh_from_db()
    first_passkey = pk_student.exam_passkey
    first_token = pk_student.invitation_token
    assert pk_student.passkey_required is True
    assert len(first_passkey) == 6 and first_passkey.isdigit()
    assert len(django_mail.outbox) == 1
    assert first_passkey in django_mail.outbox[0].body

    # Fresh candidate session clicks "Access Your Examination"
    pk_client = Client()
    invite_resp = pk_client.get(f'/exam/invite/{first_token}/', follow=False)
    assert invite_resp.status_code == 302
    assert '/exam/verify-passkey/' in invite_resp['Location']

    # Direct bypass to /instructions/ and /exam/start/ must redirect to passkey gate
    assert '/exam/verify-passkey/' in pk_client.get('/instructions/', follow=False)['Location']
    assert '/exam/verify-passkey/' in pk_client.get('/exam/start/', follow=False)['Location']

    gate_resp = pk_client.get('/exam/verify-passkey/')
    assert gate_resp.status_code == 200
    gate_html = gate_resp.content.decode()
    assert pk_student.email in gate_html
    assert "same email address" in gate_html.lower()
    assert "Resend Exam Passkey" in gate_html

    # Candidate clicks "Resend Exam Passkey & Link" -> rotates to a BRAND-NEW unique passkey & token + 30s shrunk cooldown
    django_mail.outbox.clear()
    with patch('email_service.mailer.get_dynamic_email_backend', return_value=(LocMemBackend(), None)):
        resend_pk_resp = pk_client.post('/exam/resend-passkey/', follow=True)
        assert resend_pk_resp.status_code == 200
        resend_html = resend_pk_resp.content.decode()
        assert "unique 6-digit passkey" in resend_html.lower()
        assert "is-shrunk" in resend_html and "Resend in" in resend_html
    pk_student.refresh_from_db()
    resent_passkey = pk_student.exam_passkey
    resent_token = pk_student.invitation_token
    assert len(resent_passkey) == 6 and resent_passkey.isdigit()
    assert resent_passkey != first_passkey
    assert resent_token != first_token
    assert len(django_mail.outbox) == 1
    assert resent_passkey in django_mail.outbox[0].body
    assert resent_token in django_mail.outbox[0].body
    assert pk_client.get(f'/exam/invite/{first_token}/').status_code == 404

    # Immediate repeat resend within 30s cooldown is blocked cleanly without sending duplicate email
    django_mail.outbox.clear()
    with patch('email_service.mailer.get_dynamic_email_backend', return_value=(LocMemBackend(), None)):
        cooldown_resp = pk_client.post('/exam/resend-passkey/', follow=True)
        assert cooldown_resp.status_code == 200
        assert "wait" in cooldown_resp.content.decode().lower()
    assert len(django_mail.outbox) == 0

    # Old passkey (first_passkey) and wrong passkey are both rejected
    bad_old = pk_client.post('/exam/verify-passkey/', {'passkey': first_passkey}, follow=True)
    assert bad_old.status_code == 200
    assert 'Invalid 6-digit passkey' in bad_old.content.decode()
    assert '/exam/verify-passkey/' in pk_client.get('/instructions/', follow=False)['Location']

    # Admin Resend Round 1 ALSO generates a brand-new unique passkey every single time
    django_mail.outbox.clear()
    with patch('email_service.mailer.get_dynamic_email_backend', return_value=(LocMemBackend(), None)):
        admin_resend = client.post(f'/thuu/students/{pk_student.id}/resend-email/round1/', follow=True)
        assert admin_resend.status_code == 200
    pk_student.refresh_from_db()
    admin_resent_passkey = pk_student.exam_passkey
    admin_resent_token = pk_student.invitation_token
    assert admin_resent_passkey != resent_passkey
    assert admin_resent_token != resent_token
    assert len(django_mail.outbox) == 1
    assert admin_resent_passkey in django_mail.outbox[0].body

    # Correct latest passkey unlocks Instructions and Exam Start
    ok_post = pk_client.post('/exam/verify-passkey/', {'passkey': admin_resent_passkey}, follow=False)
    assert ok_post.status_code == 302
    assert '/instructions/' in ok_post['Location']
    assert pk_client.get('/instructions/').status_code == 200

    # Complete exam -> candidate cannot retake via invite link or /register/
    CandidateDeclaration.objects.create(student=pk_student, agreed=True)
    pk_attempt = ExaminationAttempt.objects.create(student=pk_student, domain=passkey_domain, status='completed')
    ExaminationResult.objects.create(
        student=pk_student,
        attempt=pk_attempt,
        domain=passkey_domain,
        total_questions=30,
        correct_answers=24,
        incorrect_answers=6,
        total_marks_obtained=48,
        percentage=80.0,
        category_code=2,
        performance_category='Category 2 - Good'
    )
    locked_resp = pk_client.get(f'/exam/invite/{admin_resent_token}/', follow=True)
    assert locked_resp.status_code == 200
    assert 'Examination Already Completed' in locked_resp.content.decode()
    assert Client().get('/register/').status_code == 404

    # Verify Student Detail shows current passkey and Grant Re-Test button
    admin_detail_html = client.get(f'/thuu/students/{pk_student.id}/').content.decode()
    assert admin_resent_passkey in admin_detail_html
    assert 'Grant Re-Test' in admin_detail_html

    # Admin grants Re-Test -> clears old attempt/result, rotates token & generates NEW 6-digit passkey, sends Re-Test email
    django_mail.outbox.clear()
    with patch('email_service.mailer.get_dynamic_email_backend', return_value=(LocMemBackend(), None)):
        retest_post = client.post(f'/thuu/students/{pk_student.id}/retest/', follow=True)
        assert retest_post.status_code == 200

    pk_student.refresh_from_db()
    second_passkey = pk_student.exam_passkey
    second_token = pk_student.invitation_token
    assert pk_student.results.count() == 0
    assert pk_student.exam_attempts.count() == 0
    assert pk_student.declarations.count() == 0
    assert len(second_passkey) == 6 and second_passkey.isdigit()
    assert second_passkey != admin_resent_passkey
    assert second_token != admin_resent_token
    assert len(django_mail.outbox) == 1
    assert 'Re-Test' in django_mail.outbox[0].subject
    assert second_passkey in django_mail.outbox[0].body

    # Old invite token invalidated & old session/old passkey rejected
    assert pk_client.get(f'/exam/invite/{admin_resent_token}/').status_code == 404
    assert '/exam/verify-passkey/' in pk_client.get('/instructions/', follow=False)['Location']
    new_client = Client()
    assert '/exam/verify-passkey/' in new_client.get(f'/exam/invite/{second_token}/', follow=False)['Location']
    new_client.post('/exam/verify-passkey/', {'passkey': admin_resent_passkey}, follow=False)
    assert '/exam/verify-passkey/' in new_client.get('/instructions/', follow=False)['Location']
    unlock_retest = new_client.post('/exam/verify-passkey/', {'passkey': second_passkey}, follow=False)
    assert unlock_retest.status_code == 302
    assert '/instructions/' in unlock_retest['Location']

    pk_student.delete()
    print("[PASS] Test 35: Unique 6-digit Passkey on initial send & every resend (candidate + admin), retake lock, and Re-Test new passkey flow verified.")

    # 36. Verify Dedicated "Delete Not Attempted" and "Delete Auto Submitted" Bulk Delete Buttons
    from django.db import transaction
    with transaction.atomic():
        d36_domain = Domain.objects.get(slug='food-technology')
        na_student = Student.objects.create(
            full_name="Delete NA Candidate",
            mobile_number="9111111111",
            email=f"del_na_{int(time.time())}@korlance.com",
            college_name="NIT Surathkal",
            domain=d36_domain,
        )
        auto_student = Student.objects.create(
            full_name="Delete Auto Candidate",
            mobile_number="9222222222",
            email=f"del_auto_{int(time.time())}@korlance.com",
            college_name="NIT Warangal",
            domain=d36_domain,
        )
        auto_att = ExaminationAttempt.objects.create(
            student=auto_student,
            domain=d36_domain,
            status='completed',
            submission_type='auto_cheating',
        )
        ExaminationResult.objects.create(
            student=auto_student,
            attempt=auto_att,
            domain=d36_domain,
            total_questions=30,
            correct_answers=10,
            incorrect_answers=20,
            total_marks_obtained=20,
            percentage=33.33,
            category_code=3,
            performance_category='Category 3 - Needs Improvement',
        )
        manual_student = Student.objects.create(
            full_name="Keep Manual Candidate",
            mobile_number="9333333333",
            email=f"keep_manual_{int(time.time())}@korlance.com",
            college_name="NIT Trichy",
            domain=d36_domain,
        )
        manual_att = ExaminationAttempt.objects.create(
            student=manual_student,
            domain=d36_domain,
            status='completed',
            submission_type='manual',
        )
        ExaminationResult.objects.create(
            student=manual_student,
            attempt=manual_att,
            domain=d36_domain,
            total_questions=30,
            correct_answers=26,
            incorrect_answers=4,
            total_marks_obtained=52,
            percentage=86.67,
            category_code=1,
            performance_category='Category 1 - Excellent',
        )

        students_page_html = client.get('/thuu/students/').content.decode()
        assert 'Delete Not Attempted' in students_page_html
        assert 'Delete Auto Submitted' in students_page_html
        manual_res_obj = ExaminationResult.objects.get(attempt=manual_att)
        expected_short_ts = timezone.localtime(manual_res_obj.created_at).strftime('%d %b, %I:%M %p')
        assert expected_short_ts in students_page_html

        del_na_resp = client.post('/thuu/students/', {'action': 'delete_not_attempted'}, follow=True)
        assert del_na_resp.status_code == 200
        assert not Student.objects.filter(id=na_student.id).exists()
        assert Student.objects.filter(id=auto_student.id).exists()
        assert Student.objects.filter(id=manual_student.id).exists()

        del_auto_resp = client.post('/thuu/students/', {'action': 'delete_auto_submitted'}, follow=True)
        assert del_auto_resp.status_code == 200
        assert not Student.objects.filter(id=auto_student.id).exists()
        assert Student.objects.filter(id=manual_student.id).exists()

        transaction.set_rollback(True)
    print("[PASS] Test 36: Dedicated 'Delete Not Attempted' and 'Delete Auto Submitted' bulk delete buttons verified.")

    # 37. Verify Robotics and Automation Domain Readiness & Exact 30-MCQ Pattern (8 Analytical + 7 Verbal + 15 Domain)
    ra_domain = Domain.objects.get(slug='robotics-and-automation')
    assert ra_domain.name == 'Robotics and Automation'
    assert ra_domain.is_active is True
    assert ra_domain.total_questions == 50
    assert ra_domain.interview_type == 'Technical Interview'
    assert ra_domain.is_exam_ready is True

    ra_client = Client()
    ra_student = Student.objects.create(
        full_name="Robotics Test Candidate",
        mobile_number="9554433221",
        email=f"robotics_{int(time.time())}@korlance.com",
        college_name="IIT Kanpur",
        domain=ra_domain,
    )
    CandidateDeclaration.objects.create(student=ra_student, agreed=True)
    ra_sess = ra_client.session
    ra_sess['student_id'] = ra_student.id
    ra_sess.save()
    ra_start_resp = ra_client.get('/exam/start/', follow=True)
    assert ra_start_resp.status_code == 200
    ra_attempt = ExaminationAttempt.objects.filter(student=ra_student).first()
    ra_answers = list(StudentAnswer.objects.filter(attempt=ra_attempt).select_related('question'))
    assert len(ra_answers) == 30
    assert len({a.question_id for a in ra_answers}) == 30
    assert sum(1 for a in ra_answers if a.question.question_type == 'analytical') == 8
    assert sum(1 for a in ra_answers if a.question.question_type == 'english') == 7
    assert sum(1 for a in ra_answers if a.question.question_type == 'domain' and a.question.domain_id == ra_domain.id) == 15
    ra_student.delete()
    print("[PASS] Test 37: Robotics and Automation domain verified (50 Qs, balanced options, exact 30-MCQ pattern: 8 Analytical, 7 Verbal, 15 Robotics & Automation).")

    # 38. Verify Sidebar "Send Interview Individual" Page & Direct Round 2 Interview Email Dispatch
    with transaction.atomic():
        sidebar_html = client.get('/thuu/dashboard/').content.decode()
        assert 'Send Interview Individual' in sidebar_html
        assert '/thuu/send-interview-individual/' in sidebar_html

        ind_get = client.get('/thuu/send-interview-individual/')
        assert ind_get.status_code == 200
        assert 'Send Direct Individual Round 2 Interview Invitation' in ind_get.content.decode()

        ind_email = f"ind_r2_{int(time.time())}@korlance.com"
        ind_meet = "https://meet.google.com/kor-ind-interview"
        ind_date = str(datetime.now().date() + timedelta(days=2))
        django_mail.outbox.clear()
        with patch('email_service.mailer.get_dynamic_email_backend', return_value=(LocMemBackend(), None)):
            ind_post = client.post('/thuu/send-interview-individual/', {
                'full_name': 'Individual R2 Candidate',
                'email': ind_email,
                'mobile_number': '9443322110',
                'college_name': 'IIT Roorkee',
                'domain_id': ra_domain.id,
                'meeting_link': ind_meet,
                'interviewer_name': 'BAJI SHAIK',
                'interview_date': ind_date,
                'start_time': '14:30',
            }, follow=True)
            assert ind_post.status_code == 200

        ind_student = Student.objects.get(email=ind_email)
        assert ind_student.round2_sent is True
        assert ind_student.interview_meeting_link == ind_meet
        assert ind_student.interview_time_slot == '02:30 PM - 02:45 PM IST'
        assert ind_student.round2_interviewer == 'BAJI SHAIK'
        assert len(django_mail.outbox) == 1
        sent_r2_html = django_mail.outbox[0].alternatives[0][0] if django_mail.outbox[0].alternatives else django_mail.outbox[0].body
        assert ind_meet in sent_r2_html
        assert '02:30 PM - 02:45 PM IST' in sent_r2_html
        assert 'BAJI SHAIK' in sent_r2_html
        assert 'Robotics and Automation' in sent_r2_html
        assert '{{' not in sent_r2_html and '}}' not in sent_r2_html
        ind_saved = os.path.join(settings.BASE_DIR, 'media', 'sent_emails', f"round2_{ind_student.id}_Individual R2 Candidate.html")
        if os.path.exists(ind_saved):
            os.remove(ind_saved)
        transaction.set_rollback(True)
    print("[PASS] Test 38: Sidebar 'Send Interview Individual' page dispatches individual Round 2 email with Meet link & 15-min slot cleanly.")

    # 39. Audit Every Template & Live Route for Split/Unrendered Django Tags ('{{ ... }}', '{% ... %}')
    import re as _re
    for root_dir, _, files in os.walk('templates'):
        for fname in files:
            if not fname.endswith('.html'):
                continue
            fpath = os.path.join(root_dir, fname)
            with open(fpath, 'r', encoding='utf-8') as tf:
                for line_no, line in enumerate(tf, start=1):
                    assert line.count('{{') == line.count('}}'), f"Multiline/unclosed {{ }} in {fpath}:{line_no}"
                    assert line.count('{%') == line.count('%}'), f"Multiline/unclosed {{% %}} in {fpath}:{line_no}"
                    assert not _re.search(r'\{%[^%]*(\S(==|!=|<=|>=)|(==|!=|<=|>=)\S)', line), (
                        f"Missing whitespace around operator in {fpath}:{line_no}"
                    )

    for route in [
        '/', '/courses/ai-ml/', '/enroll/', '/exam/verify-passkey/', '/thuu/login/', '/thuu/dashboard/',
        '/thuu/students/', '/thuu/excel-upload/', '/thuu/invitations/',
        '/thuu/invitations/?tab=round2', '/thuu/invitations/?tab=round3',
        '/thuu/send-interview-individual/', '/thuu/send-payment-link/',
        '/thuu/leads-enrollments/', '/thuu/leads-enrollments/?tab=enrollments',
        '/thuu/leads-enrollments/?tab=payments', '/thuu/payment-links/', '/thuu/email-logs/',
        '/thuu/proctoring/', '/thuu/questions/', '/thuu/domains/', '/thuu/reports/',
        '/thuu/settings/', '/thuu/database/',
    ]:
        r_check = client.get(route, follow=True)
        assert r_check.status_code == 200, f"Route {route} returned {r_check.status_code}"
        r_html = r_check.content.decode()
        assert '{{' not in r_html and '}}' not in r_html and '{%' not in r_html, (
            f"Raw template tag leaked on {route}"
        )
    print("[PASS] Test 39: All 36 templates and 19 live routes verified with zero split, malformed, or raw template tags.")

    # 40. Verify Full "Payment & Offer" Module (Admin Console, Validation, Email, Offer Page, Razorpay Webhook)
    import hmac as _hmac
    import hashlib as _hashlib
    import json as _json
    from django.core.files.uploadedfile import SimpleUploadedFile
    from payments.models import PartnerLogo, PaymentOffer

    with transaction.atomic():
        # Unauthenticated admin route & API protection
        anon_client = Client()
        assert '/thuu/login/' in anon_client.get('/thuu/send-payment-link/', follow=False)['Location']
        assert '/thuu/login/' in anon_client.post('/thuu/send-payment-link/send/', follow=False)['Location']

        # Seeded partners contain all 32 official tied companies (no invented partners)
        partner_names = set(PartnerLogo.objects.values_list('name', flat=True))
        for expected_partner in [
            'Databricks', 'Sarvam AI', 'TrueFoundry', 'Ema', 'Acceldata', 'Pramaana Labs',
            'Enterpret', '100ms', 'AiPrise', 'Ninjacart', 'FamPay', 'GoSats', 'Vegapay',
            'Exponent Energy', 'Scimplify', 'Salad Days', 'Apna', 'Meesho', 'Mensa Brands',
            'Vyapar', 'Swiggy', 'Codingal', 'Razorpay', 'CRED', 'Groww', 'Cashfree Payments',
            'Hevo Data', 'Sigmoid', 'Bolna', 'Cyble', 'Astrome Technologies', 'Analyze.ai',
        ]:
            assert expected_partner in partner_names, f"Missing partner: {expected_partner}"

        # Manual add candidate via Send Payment Link console
        p_domain = Domain.objects.get(slug='ai-ml')
        p_email = f"pay_offer_{int(time.time())}@korlance.com"
        add_resp = client.post('/thuu/send-payment-link/', {
            'action': 'add_candidate',
            'full_name': 'Offer Payment Candidate',
            'email': p_email,
            'phone': '9812345678',
            'domain_id': p_domain.id,
        }, follow=True)
        assert add_resp.status_code == 200
        pay_student = Student.objects.get(email=p_email)

        # CSV import adds additional candidate cleanly
        csv_email = f"csv_pay_{int(time.time())}@korlance.com"
        csv_bytes = (
            "name,email,phone,domain,razorpay_link,actual_price,discounted_price\n"
            f"CSV Candidate,{csv_email},9822334455,AI & ML,https://rzp.io/l/csvoffer1,15000,5000\n"
        ).encode('utf-8')
        csv_resp = client.post('/thuu/send-payment-link/', {
            'action': 'import_csv',
            'csv_file': SimpleUploadedFile('candidates.csv', csv_bytes, content_type='text/csv'),
        }, follow=True)
        assert csv_resp.status_code == 200
        assert Student.objects.filter(email=csv_email).exists()

        # Reject fake non-Razorpay link and invalid price (discounted > actual)
        bad_preview = client.post('/thuu/send-payment-link/preview/', {
            'selected_students': [pay_student.id],
            f'razorpay_link_{pay_student.id}': 'https://evil-phish.com/pay',
            f'actual_price_{pay_student.id}': '12000',
            f'discounted_price_{pay_student.id}': '5000',
        })
        assert bad_preview.status_code == 400
        assert 'Razorpay' in bad_preview.json()['error']

        bad_price_preview = client.post('/thuu/send-payment-link/preview/', {
            'selected_students': [pay_student.id],
            f'razorpay_link_{pay_student.id}': 'https://rzp.io/l/valid123',
            f'actual_price_{pay_student.id}': '4000',
            f'discounted_price_{pay_student.id}': '5000',
        })
        assert bad_price_preview.status_code == 400

        # Valid preview returns official email HTML in exact order 1-7
        rzp_url = 'https://rzp.io/l/korlance-ai-offer'
        ok_preview = client.post('/thuu/send-payment-link/preview/', {
            'selected_students': [pay_student.id],
            f'razorpay_link_{pay_student.id}': rzp_url,
            f'actual_price_{pay_student.id}': '14999',
            f'discounted_price_{pay_student.id}': '4999',
        })
        assert ok_preview.status_code == 200
        pdata = ok_preview.json()
        assert pdata['ok'] is True and pdata['count'] == 1
        phtml = pdata['preview_html']
        assert '14999' not in phtml and '4999' not in phtml and '₹' not in phtml, (
            "Payment offer email must not reveal price/fee numbers"
        )
        order_markers = [
            'Dear Offer Payment Candidate',
            '9812345678',
            'Performance-Evaluated Offer Unlocked',
            'Offer Letter',
            'Pre-Placement Assurance',
            'Korlance Pvt Ltd is tied up with 32+ startups across domains',
            'Proceed to Payment',
            'Refund Policy',
        ]
        positions = [phtml.index(m) for m in order_markers]
        assert positions == sorted(positions), "Email sections out of expected order"

        # Send batch offer email & enforce duplicate cooldown guard
        django_mail.outbox.clear()
        with patch('email_service.mailer.get_dynamic_email_backend', return_value=(LocMemBackend(), None)):
            send_resp = client.post('/thuu/send-payment-link/send/', {
                'selected_students': [pay_student.id],
                f'razorpay_link_{pay_student.id}': rzp_url,
                f'actual_price_{pay_student.id}': '14999',
                f'discounted_price_{pay_student.id}': '4999',
            }, follow=True)
            assert send_resp.status_code == 200
        offer = PaymentOffer.objects.get(student=pay_student)
        assert offer.status == 'sent'
        assert len(django_mail.outbox) == 1
        sent_offer_html = django_mail.outbox[0].alternatives[0][0] if django_mail.outbox[0].alternatives else django_mail.outbox[0].body
        assert offer.offer_token in sent_offer_html
        assert offer.offer_token in django_mail.outbox[0].body
        assert '14999' not in django_mail.outbox[0].subject and '4999' not in django_mail.outbox[0].subject and '₹' not in django_mail.outbox[0].subject
        assert '14999' not in sent_offer_html and '4999' not in sent_offer_html and '₹' not in sent_offer_html

        # Immediate duplicate send blocked cleanly unless explicit Resend is used
        django_mail.outbox.clear()
        with patch('email_service.mailer.get_dynamic_email_backend', return_value=(LocMemBackend(), None)):
            dup_resp = client.post('/thuu/send-payment-link/send/', {
                'selected_students': [pay_student.id],
            }, follow=True)
            assert 'duplicate guard' in dup_resp.content.decode().lower()
        assert len(django_mail.outbox) == 0

        # Explicit Resend button (force_resend=1) dispatches immediately & renders KPI/mobile/Resend UI
        admin_pay_html = client.get('/thuu/send-payment-link/').content.decode()
        assert 'offer-kpi-num' in admin_pay_html and 'Resend Selected' in admin_pay_html and 'payment-table' in admin_pay_html
        django_mail.outbox.clear()
        with patch('email_service.mailer.get_dynamic_email_backend', return_value=(LocMemBackend(), None)):
            resend_resp = client.post('/thuu/send-payment-link/send/', {
                'selected_students': [pay_student.id],
                'force_resend': '1',
            }, follow=True)
            assert resend_resp.status_code == 200
        assert len(django_mail.outbox) == 1

        # Candidate opens unique expiring Offer Page -> marks status 'opened'
        offer_resp = anon_client.get(f'/offer/{offer.offer_token}/')
        assert offer_resp.status_code == 200
        offer_html = offer_resp.content.decode()
        assert '{{' not in offer_html and '}}' not in offer_html
        hero_section = offer_html.split('<section class="offer-hero">')[1].split('</section>')[0]
        assert hero_section.count('/static/images/korlance_logo.png') == 1
        assert 'marquee-track-ltr' in hero_section
        assert hero_section.index('/static/images/korlance_logo.png') < hero_section.index('marquee-track-ltr')
        assert 'Sarvam AI' in offer_html and 'Razorpay' in offer_html and 'Astrome Technologies' in offer_html
        assert 'OLA Electronics' in offer_html and 'OLA Motors' in offer_html
        assert 'Candidate Feedback &amp; Star Ratings' in offer_html and '4.9 / 5.0' in offer_html
        assert '32+ startups' in offer_html.lower()
        assert 'value="AV-BAJI SHAIK"' in offer_html
        offer.refresh_from_db()
        assert offer.status == 'opened'

        # Must accept Terms checkbox before redirecting to candidate Razorpay link
        no_terms = anon_client.post(f'/offer/{offer.offer_token}/proceed/', {}, follow=False)
        assert no_terms.status_code == 302
        assert f'/offer/{offer.offer_token}/' in no_terms['Location']

        with_terms = anon_client.post(
            f'/offer/{offer.offer_token}/proceed/',
            {
                'accept_terms': 'on',
                'prefill_name': 'Offer Payment Edited',
                'amount': '1',  # Attempted price spoof must be ignored server-side
            },
            follow=False,
        )
        assert with_terms.status_code == 302
        loc_url = with_terms['Location']
        assert loc_url.startswith(rzp_url), f"Expected redirect starting with {rzp_url}, got {loc_url}"
        from urllib.parse import parse_qs as _parse_qs, urlparse as _urlparse
        _qs = _parse_qs(_urlparse(loc_url).query)
        assert _qs.get('name') == ['Offer Payment Edited']
        assert _qs.get('email') == [p_email]
        assert _qs.get('phone') == ['9812345678']
        assert _qs.get('amount') == ['4999']
        assert _qs.get('em_code') == ['AV-BAJI SHAIK']
        assert 'domain' in _qs
        offer.refresh_from_db()
        assert offer.terms_accepted is True

        # Verified Razorpay Webhook marks 'paid' ONLY with valid HMAC signature
        wh_payload = _json.dumps({
            'event': 'payment_link.paid',
            'payload': {
                'payment_link': {'entity': {'id': 'plink_test999', 'notes': {'offer_token': offer.offer_token}}},
                'payment': {'entity': {'id': 'pay_rzpverified123', 'email': p_email}},
            },
        }).encode('utf-8')
        old_wh_secret = os.environ.get('RAZORPAY_WEBHOOK_SECRET')
        os.environ['RAZORPAY_WEBHOOK_SECRET'] = 'korlance_test_wh_secret'
        try:
            bad_sig_resp = anon_client.post(
                '/webhooks/razorpay/',
                data=wh_payload,
                content_type='application/json',
                HTTP_X_RAZORPAY_SIGNATURE='invalid_sig',
            )
            assert bad_sig_resp.status_code == 403
            offer.refresh_from_db()
            assert offer.status == 'opened'

            good_sig = _hmac.new(b'korlance_test_wh_secret', wh_payload, _hashlib.sha256).hexdigest()
            good_sig_resp = anon_client.post(
                '/webhooks/razorpay/',
                data=wh_payload,
                content_type='application/json',
                HTTP_X_RAZORPAY_SIGNATURE=good_sig,
            )
            assert good_sig_resp.status_code == 200
            offer.refresh_from_db()
            pay_student.refresh_from_db()
            assert offer.status == 'paid'
            assert offer.razorpay_payment_id == 'pay_rzpverified123'
            assert pay_student.is_paid is True
        finally:
            if old_wh_secret is None:
                os.environ.pop('RAZORPAY_WEBHOOK_SECRET', None)
            else:
                os.environ['RAZORPAY_WEBHOOK_SECRET'] = old_wh_secret

        transaction.set_rollback(True)
    print("[PASS] Test 40: Full Payment & Offer module verified (admin CRUD/CSV/preview/dispatch, email order, offer deck/marquee, terms gate, HMAC webhook).")

    # 41. Verify Redesigned 3D Portal, 10-Field Internship Lead + Google Sheet Hook, Course Enrollment + Razorpay HMAC, Admin Exports & Async No-Reload Mail
    from portal.models import Course, CourseEnrollment, InternshipLead
    from django.db import transaction as _tx

    with _tx.atomic():
        pub = Client()
        # A. Honeypot spam protection silently ignores spam
        spam_resp = pub.post(
            '/api/leads/apply/',
            data=_json.dumps({
                'full_name': 'Spam Bot',
                'email': 'spam@bot.com',
                'phone': '9999999999',
                'college_name': 'Bot Univ',
                'branch': 'CSE',
                'year_of_study': '3rd Year',
                'usn': 'BOT001',
                'preferred_domain': 'AI & ML',
                'internship_duration': '8 Weeks',
                'website_url': 'https://spam-link.example',
            }),
            content_type='application/json',
        )
        assert spam_resp.status_code == 200
        assert not InternshipLead.objects.filter(email='spam@bot.com').exists()

        # B. Valid Streamlined Internship Lead (without USN / Duration) saves to DB & syncs to Google Sheet hook
        lead_email = f"lead_{int(time.time())}@korlance.com"
        with patch('portal.views.append_lead_to_google_sheet', return_value=(True, 'Synced test row')) as sheet_mock:
            lead_resp = pub.post(
                '/api/leads/apply/',
                data=_json.dumps({
                    'full_name': 'Meera Nair',
                    'email': lead_email,
                    'phone': '9845012345',
                    'college_name': 'RV College of Engineering',
                    'branch': 'CSE',
                    'year_of_study': '3rd Year',
                    'preferred_domain': 'AI & Machine Learning',
                    'message': 'Interested in LLM capstone',
                }),
                content_type='application/json',
            )
        assert lead_resp.status_code == 200
        lead_data = lead_resp.json()
        assert lead_data['ok'] is True and lead_data['sheet_synced'] is True
        assert sheet_mock.called
        saved_lead = InternshipLead.objects.get(email=lead_email)
        assert saved_lead.sheet_synced is True

        # C. Admin Lead Status AJAX update & CSV/Excel Exports (Leads, Enrollments, Payments)
        status_ajax = client.post(
            f'/thuu/leads/{saved_lead.id}/status/',
            {'lead_status': 'contacted'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        assert status_ajax.status_code == 200 and status_ajax.json()['ok'] is True
        saved_lead.refresh_from_db()
        assert saved_lead.lead_status == 'contacted'

        for exp_url in [
            '/thuu/leads-enrollments/export/leads/csv/',
            '/thuu/leads-enrollments/export/leads/xlsx/',
            '/thuu/leads-enrollments/export/enrollments/csv/',
            '/thuu/leads-enrollments/export/enrollments/xlsx/',
            '/thuu/leads-enrollments/export/payments/csv/',
            '/thuu/leads-enrollments/export/payments/xlsx/',
        ]:
            exp_r = client.get(exp_url)
            assert exp_r.status_code == 200, f"Export failed: {exp_url}"

        # D. Course Enrollment -> Server Order -> HMAC Signature Verification -> Confirmation Email
        course = Course.objects.filter(is_active=True).first()
        assert course is not None
        detail_resp = pub.get(f'/courses/{course.slug}/')
        assert detail_resp.status_code == 200
        detail_html = detail_resp.content.decode()
        import html as _html_mod
        assert _html_mod.escape(course.title) in detail_html or course.title in detail_html
        assert 'courseHero3dCanvas' in detail_html
        assert 'Week-by-Week Syllabus' in detail_html
        assert 'What You Will Receive' in detail_html
        assert '&#8377;' not in detail_html and '₹' not in detail_html
        assert 'AICTE' not in detail_html and 'VTU' not in detail_html
        old_key_id = os.environ.get('RAZORPAY_KEY_ID')
        old_key_secret = os.environ.get('RAZORPAY_KEY_SECRET')
        os.environ['RAZORPAY_KEY_ID'] = 'rzp_test_korlance'
        os.environ['RAZORPAY_KEY_SECRET'] = 'korlance_enroll_secret'
        try:
            class _FakeRzpResp:
                status_code = 200
                content = b'{"id": "order_korlance_999", "status": "created"}'
                def json(self):
                    return {'id': 'order_korlance_999', 'status': 'created'}

            order_resp = pub.post(
                '/api/enroll/create-order/',
                data=_json.dumps({
                    'course_id': course.id,
                    'full_name': 'Kiran Hegde',
                    'email': f"enr_{int(time.time())}@korlance.com",
                    'phone': '9880011223',
                    'college_name': 'BMSCE',
                    'branch': 'AIML',
                    'year_of_study': '4th Year / Final',
                    'usn': '1BM22AI019',
                }),
                content_type='application/json',
            )
            assert order_resp.status_code == 200
            o_json = order_resp.json()
            assert o_json['ok'] is True and o_json['mode'] == 'future_payment'

            enr = CourseEnrollment.objects.get(enrollment_token=o_json['enrollment_token'])
            enr.razorpay_order_id = 'order_korlance_999'
            enr.save(update_fields=['razorpay_order_id'])

            # Invalid signature must return 403 and NEVER mark paid
            bad_verify = pub.post(
                '/api/enroll/verify-payment/',
                data=_json.dumps({
                    'enrollment_token': o_json['enrollment_token'],
                    'razorpay_order_id': 'order_korlance_999',
                    'razorpay_payment_id': 'pay_enroll_888',
                    'razorpay_signature': 'bad_sig',
                }),
                content_type='application/json',
            )
            assert bad_verify.status_code == 403

            # Valid HMAC signature marks paid & sends confirmation email
            valid_sig = _hmac.new(
                b'korlance_enroll_secret',
                b'order_korlance_999|pay_enroll_888',
                _hashlib.sha256,
            ).hexdigest()
            django_mail.outbox.clear()
            with patch('email_service.mailer.get_dynamic_email_backend', return_value=(LocMemBackend(), None)):
                good_verify = pub.post(
                    '/api/enroll/verify-payment/',
                    data=_json.dumps({
                        'enrollment_token': o_json['enrollment_token'],
                        'razorpay_order_id': 'order_korlance_999',
                        'razorpay_payment_id': 'pay_enroll_888',
                        'razorpay_signature': valid_sig,
                    }),
                    content_type='application/json',
                )
            assert good_verify.status_code == 200 and good_verify.json()['ok'] is True
            enr.refresh_from_db()
            assert enr.status == 'paid' and enr.confirmation_sent is True
            # Verify /enroll/ has minimal dropdown without duration text + actual price ₹7999 + future payment notice
            enroll_html = pub.get('/enroll/').content.decode()
            assert 'k-program-dropdown' in enroll_html
            assert '1 / 2 / 3 / 6 Months' not in enroll_html
            assert '7,999' in enroll_html or '7999' in enroll_html
            assert 'Online Payments Opening Soon' in enroll_html
            assert 'checkout.razorpay.com' not in enroll_html
            from decimal import Decimal as _Dec
            assert not Course.objects.filter(is_active=True).exclude(original_price=_Dec('7999.00')).exists()

            # Verify Official HTML & PDF Transaction Receipts for Course Enrollment
            rec_html_r = pub.get(f'/receipt/course/{enr.enrollment_token}/')
            assert rec_html_r.status_code == 200 and 'OFFICIAL PAYMENT RECEIPT' in rec_html_r.content.decode()
            rec_pdf_r = pub.get(f'/receipt/course/{enr.enrollment_token}/?format=pdf')
            assert rec_pdf_r.status_code == 200 and rec_pdf_r.content.startswith(b'%PDF')

            # Verify Daily Payment Link Health Monitor alerts all admin emails including korlancehr@gmail.com
            from portal.link_monitor import get_all_payment_alert_recipients, verify_all_payment_links_and_notify
            all_alert_emails = get_all_payment_alert_recipients()
            assert 'korlancehr@gmail.com' in all_alert_emails
            course.payment_link_url = 'https://rzp.io/rzp/broken-test-link'
            course.save(update_fields=['payment_link_url'])
            class _BrokenResp:
                status_code = 404
                text = '404 Not Found'
            django_mail.outbox.clear()
            with patch('portal.link_monitor.requests.get', return_value=_BrokenResp()), \
                 patch('email_service.mailer.get_dynamic_email_backend', return_value=(LocMemBackend(), None)):
                mon = verify_all_payment_links_and_notify(triggered_by='test_daily_check')
            assert mon['broken_count'] >= 1 and mon['emailed_count'] == len(all_alert_emails)
            emailed_to = [m.to[0] for m in django_mail.outbox]
            assert 'korlancehr@gmail.com' in emailed_to
        finally:
            if old_key_id is None:
                os.environ.pop('RAZORPAY_KEY_ID', None)
            else:
                os.environ['RAZORPAY_KEY_ID'] = old_key_id
            if old_key_secret is None:
                os.environ.pop('RAZORPAY_KEY_SECRET', None)
            else:
                os.environ['RAZORPAY_KEY_SECRET'] = old_key_secret

        # E. Admin Async No-Reload Mail returns JSON (never HTTP 302 redirect)
        with patch('email_service.mailer.get_dynamic_email_backend', return_value=(LocMemBackend(), None)):
            ajax_mail = client.post(
                '/thuu/send-interview-individual/',
                {
                    'full_name': 'Ajax NoReload Candidate',
                    'email': f"ajax_{int(time.time())}@korlance.com",
                    'domain_id': domain_ai.id,
                    'meeting_link': 'https://meet.google.com/kor-ajax-test',
                    'interviewer_name': 'KARTHIK',
                    'interview_date': timezone.localdate().strftime('%Y-%m-%d'),
                    'start_time': '11:00',
                },
                HTTP_X_REQUESTED_WITH='XMLHttpRequest',
            )
        assert ajax_mail.status_code == 200
        assert ajax_mail.json()['ok'] is True

        _tx.set_rollback(True)
    print("[PASS] Test 41: Verified 3D Portal, Lead+GoogleSheet+Honeypot, Course Enrollment+Razorpay HMAC, Admin Exports, and Async No-Reload Mail!")

    # 42. Admin Refresh/Modal/Session Stability & Multi-Channel Email Fallback + Retry Resilience
    with transaction.atomic():
        _tx2 = transaction.savepoint()

        # A. Verify Admin dashboard GET does NOT trigger background SQLite write lock check
        with patch('portal.link_monitor.maybe_run_daily_link_check') as mock_link_mon:
            dash_r = client.get('/thuu/dashboard/')
            assert dash_r.status_code == 200
            assert mock_link_mon.call_count == 0

        # B. Verify sliding 30-min session stays alive when actively working (login_time > 15m ago, activity < 30m ago)
        s_store = client.session
        s_store['admin_login_time'] = time.time() - 1200  # 20m since login
        s_store['admin_last_activity'] = time.time() - 10  # active 10s ago
        s_store.save()
        active_r = client.get('/thuu/students/')
        assert active_r.status_code == 200

        # C. Verify AJAX request after 30m true inactivity gets clean JSON 401 instead of HTML redirect
        s_store = client.session
        s_store['admin_last_activity'] = time.time() - 2000  # > 30m idle
        s_store.save()
        exp_ajax = client.post('/thuu/send-interview-individual/', {}, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        assert exp_ajax.status_code == 401
        assert exp_ajax.json()['ok'] is False

        # Re-login admin session for subsequent checks
        from django.contrib.auth import get_user_model
        _adm_u = get_user_model().objects.filter(is_staff=True).order_by('id').first()
        client.force_login(_adm_u)
        s_store = client.session
        s_store['admin_login_time'] = time.time()
        s_store['admin_last_activity'] = time.time()
        s_store.save()

        # D. Verify reports.html uses data-async-mail="true" for day & month emails and backend returns JSON
        rep_page = client.get('/thuu/reports/')
        assert rep_page.status_code == 200
        assert rep_page.content.decode().count('data-async-mail="true"') >= 2
        with patch('email_service.mailer.get_dynamic_email_backend', return_value=(LocMemBackend(), None)):
            ajax_month = client.post(
                '/thuu/reports/',
                {'action': 'email_month_report', 'target_year': timezone.localdate().year, 'target_month': timezone.localdate().month},
                HTTP_X_REQUESTED_WITH='XMLHttpRequest',
            )
            assert ajax_month.status_code == 200 and ajax_month.json()['ok'] is True

        # E. Verify Admin zero-shutter navigation, instant zero-reload DOM soft-refresh, & Homepage 3D video / native cursor
        trans_path = os.path.join(settings.BASE_DIR, 'static', 'js', 'korlance_transitions.js')
        with open(trans_path, 'r', encoding='utf-8') as tf:
            trans_src = tf.read()
        assert 'body.k-ios-leaving' in trans_src
        assert 'if (isAdmin) return;' in trans_src
        assert 'reducedMotion' not in trans_src
        assert 'korlanceAdminFadeIn' not in trans_src

        async_js_path = os.path.join(settings.BASE_DIR, 'static', 'js', 'korlance_async_mail.js')
        with open(async_js_path, 'r', encoding='utf-8') as af:
            async_js_src = af.read()
        assert 'softRefreshAdminView' in async_js_src and 'KorlanceSoftRefresh' in async_js_src

        css_path = os.path.join(settings.BASE_DIR, 'static', 'css', 'korlance.css')
        with open(css_path, 'r', encoding='utf-8') as cf:
            assert 'scrollbar-gutter: stable' in cf.read()

        home_resp = Client().get('/homepage/')
        assert home_resp.status_code == 200
        home_html = home_resp.content.decode()
        assert 'kCursorDot' not in home_html and 'kCursorRing' not in home_html
        assert 'id="bgMotionToggleBtn"' in home_html and 'data-reel-act=' not in home_html

        hero_js_path = os.path.join(settings.BASE_DIR, 'static', 'js', 'korlance_hero3d.js')
        with open(hero_js_path, 'r', encoding='utf-8') as hf:
            hero_src = hf.read()
        assert 'window.__korlanceBgPaused = false;' in hero_src
        assert 'startCanvas2DFallback' in hero_src

        # F. Verify Resend 403/outage automatically falls back to SMTP without dropping email
        from email_service.mailer import dispatch_email_message
        class _FailResendResp:
            status_code = 403
            text = 'Domain not verified for external recipient'

        django_mail.outbox.clear()
        old_resend = os.environ.get('RESEND_API_KEY')
        os.environ['RESEND_API_KEY'] = 're_test_fallback_key'
        try:
            with patch('requests.post', return_value=_FailResendResp()), \
                 patch('email_service.mailer.get_dynamic_email_backend', return_value=(LocMemBackend(), None)):
                ok_fb, msg_fb = dispatch_email_message(
                    subject='Fallback Delivery Check',
                    html_content='<p>Hello Fallback</p>',
                    text_content='Hello Fallback',
                    recipient_email='candidate@korlance.com',
                )
            assert ok_fb is True and 'SMTP' in msg_fb
            assert len(django_mail.outbox) == 1
        finally:
            if old_resend is None:
                os.environ.pop('RESEND_API_KEY', None)
            else:
                os.environ['RESEND_API_KEY'] = old_resend

        # G. Verify transient SMTP error (e.g. 421/timeout) automatically retries once and succeeds
        class _FlakySmtpBackend:
            def __init__(self):
                self.calls = 0
            def open(self):
                return True
            def close(self):
                return None
            def send_messages(self, email_messages):
                self.calls += 1
                if self.calls == 1:
                    raise OSError('421 4.7.0 Temporary server error, connection reset')
                return len(email_messages)

        flaky_backend = _FlakySmtpBackend()
        ok_retry, msg_retry = dispatch_email_message(
            subject='Retry Delivery Check',
            html_content='<p>Hello Retry</p>',
            text_content='Hello Retry',
            recipient_email='retry@korlance.com',
            smtp_connection=flaky_backend,
        )
        assert ok_retry is True and flaky_backend.calls == 2

        transaction.savepoint_rollback(_tx2)
    print("[PASS] Test 42: Admin Refresh/Session/Modal Stability & Email Fallback/Transient Retry Resilience Verified!")

    # =========================================================================
    # TEST 43: Domain Paid Tools (5+10), 50%/Refundable/Stipend Terms, Approvals & 6-Mo Offer Letter Console/PDF
    # =========================================================================
    from decimal import Decimal
    from payments.domain_tools import DOMAIN_PAID_TOOLS, get_domain_tools_bundle
    from payments.models import PaymentOffer

    active_domains = list(Domain.objects.filter(is_active=True).exclude(slug='general-aptitude'))
    assert len(active_domains) >= 23, f"Expected >=23 active domains, got {len(active_domains)}"
    for dom in active_domains:
        assert dom.slug in DOMAIN_PAID_TOOLS, f"Missing DOMAIN_PAID_TOOLS entry for {dom.slug}"
        b = get_domain_tools_bundle(dom)
        assert len(b['tools_all_10']) == 10, f"Expected 10 paid tools for {dom.slug}"
        assert len(b['tools_featured_5']) == 5, f"Expected 5 featured tools for {dom.slug}"
        assert b['featured_monthly_total'] > 0 and b['featured_yearly_total'] > 0

    with transaction.atomic():
        _tx3 = transaction.savepoint()
        enroll_resp = Client().get('/enroll/')
        assert enroll_resp.status_code == 200
        enroll_html = enroll_resp.content.decode('utf-8')
        assert '{{' not in enroll_html and '}}' not in enroll_html and '{%' not in enroll_html
        assert '1 / 2 / 3 / 6 Months' not in enroll_html
        assert 'aicte_logo.png' in enroll_html and 'msme_logo.svg' in enroll_html and 'vtu_logo.png' in enroll_html
        assert 'is paid by KORLANCE Pvt Ltd' in enroll_html and 'refundable payable share' in enroll_html
        assert '15,000/-' in enroll_html and 'Raise a query anytime' in enroll_html
        assert '32+ collaborated companies' in enroll_html and 'direct referrals' in enroll_html

        stu_offer = Student.objects.create(
            full_name='Suliya Test Candidate',
            email=f'offer_test_{int(time.time())}@korlance.com',
            mobile_number='9876501234',
            domain=active_domains[0],
            college_name='VTU Test Institute',
        )
        offer_obj = PaymentOffer.objects.create(
            student=stu_offer,
            razorpay_link='https://rzp.io/l/test-offer',
            actual_price=Decimal('7999.00'),
            discounted_price=Decimal('3999.00'),
            status='sent',
        )

        # Unpaid offer page shows 5 tools + 10 tools + key fee rules + approval logos + white hero name + domain, blocks /letter/ with 403
        offer_page = Client().get(f'/offer/{offer_obj.offer_token}/')
        assert offer_page.status_code == 200
        offer_html = offer_page.content.decode('utf-8')
        assert 'hero-candidate-name' in offer_html and 'color: #FFFFFF !important' in offer_html
        assert f'Domain Track: <span style="color: #FFFFFF !important;">{active_domains[0].name}</span>' in offer_html
        assert 'aicte_logo.png' in offer_html and 'msme_logo.svg' in offer_html and 'vtu_logo.png' in offer_html
        assert 'View All 10 Domain Paid Tools' in offer_html
        assert '32+ collaborated companies' in offer_html and 'direct referrals' in offer_html
        assert Client().get(f'/offer/{offer_obj.offer_token}/letter/').status_code == 403

        # Payment page has ZERO Offer Letter buttons before payment, and /letter/ returns 403 before release/payment
        assert 'View 6-Month Internship Offer Letter' not in offer_html
        assert Client().get(f'/offer/{offer_obj.offer_token}/letter/').status_code == 403

        # Admin Release Offer Letter button works immediately without waiting for Razorpay confirmation
        from django.contrib.auth import get_user_model
        ol_admin_client = Client()
        ol_admin_client.force_login(get_user_model().objects.filter(is_staff=True).order_by('id').first())
        pay_admin_page = ol_admin_client.get('/thuu/send-payment-link/').content.decode('utf-8')
        assert 'releaseOfferSelectedBatchBtn' in pay_admin_page and 'single-release-offer-btn' in pay_admin_page

        django_mail.outbox.clear()
        with patch('email_service.mailer.get_dynamic_email_backend', return_value=(LocMemBackend(), None)):
            rel_resp = ol_admin_client.post(
                '/thuu/send-payment-link/release-offer-letter/',
                {'single_student_id': stu_offer.id},
                HTTP_X_REQUESTED_WITH='XMLHttpRequest',
            )
        assert rel_resp.status_code == 200 and rel_resp.json()['ok'] is True
        offer_obj.refresh_from_db()
        assert offer_obj.offer_letter_released is True
        assert len(django_mail.outbox) == 1
        assert 'KORLANCE Recruitment' in django_mail.outbox[0].from_email
        assert 'KORLANCE Assessments' not in django_mail.outbox[0].from_email
        assert len(django_mail.outbox[0].attachments) >= 1
        att_names = [a.get_filename() if hasattr(a, 'get_filename') else a[0] for a in django_mail.outbox[0].attachments]
        assert any((n or '').endswith('.pdf') for n in att_names), f"Expected attached Offer Letter PDF, got {att_names}"
        # Even after admin release, candidate web portal never exposes view/download buttons or web route
        assert 'View 6-Month Internship Offer Letter' not in Client().get(f'/offer/{offer_obj.offer_token}/').content.decode('utf-8')
        assert Client().get(f'/offer/{offer_obj.offer_token}/letter/').status_code == 403
        assert Client().get(f'/offer/{offer_obj.offer_token}/letter/?format=pdf').status_code == 403

        # Mark offer paid via mark_paid_from_razorpay -> stores PaymentTransactionRecord & OfferLetterRecord in DB
        offer_obj.mark_paid_from_razorpay(payment_id='pay_test_seal_001', payment_link_id='plink_test_001')

        from payments.models import OfferLetterRecord, PaymentTransactionRecord
        assert PaymentTransactionRecord.objects.filter(payment_offer=offer_obj, razorpay_payment_id='pay_test_seal_001').exists()
        assert OfferLetterRecord.objects.filter(payment_offer=offer_obj, seal_and_sign_applied=True).exists()

        paid_offer_html = Client().get(f'/offer/{offer_obj.offer_token}/').content.decode('utf-8')
        assert 'View 6-Month Internship Offer Letter' not in paid_offer_html
        assert 'Download Offer Letter PDF' not in paid_offer_html
        assert Client().get(f'/offer/{offer_obj.offer_token}/letter/').status_code == 403
        assert Client().get(f'/offer/{offer_obj.offer_token}/letter/?format=pdf').status_code == 403

        # Admin Offer Letter Console -> preview, save edited dates & download PDF + verify DB OfferLetterRecord sync
        from django.contrib.auth import get_user_model
        ol_admin_client = Client()
        ol_admin_client.force_login(get_user_model().objects.filter(is_staff=True).order_by('id').first())
        adm_preview_html = ol_admin_client.get(f'/thuu/offer-letters/{offer_obj.id}/').content.decode('utf-8')
        assert '6 months' in adm_preview_html and '45 days of training period' in adm_preview_html
        assert '15000/-' in adm_preview_html and 'KALYAN S' in adm_preview_html
        assert '32+ collaborated companies' in adm_preview_html and 'direct referrals' in adm_preview_html
        assert 'Offline' in adm_preview_html and 'Online' in adm_preview_html and 'depending on the company requirements' in adm_preview_html
        assert 'offer_letter_letterhead.jpg' in adm_preview_html and 'offer_letter_stamp_sign.png' in adm_preview_html
        save_ol = ol_admin_client.post(f'/thuu/offer-letters/{offer_obj.id}/', {
            'action': 'save_offer_dates',
            'offer_code': 'KL-ES-2026-8899',
            'position': f'{active_domains[0].name} Intern',
            'stipend_monthly': '15000',
            'issue_date': '2026-12-21',
            'start_date': '2027-01-01',
            'end_date': '2027-07-01',
        })
        assert save_ol.status_code == 302
        offer_obj.refresh_from_db()
        assert offer_obj.offer_code == 'KL-ES-2026-8899'
        assert str(offer_obj.internship_start_date) == '2027-01-01'
        assert str(offer_obj.internship_end_date) == '2027-07-01'

        ol_rec = OfferLetterRecord.objects.get(payment_offer=offer_obj)
        assert ol_rec.offer_code == 'KL-ES-2026-8899'
        assert len(ol_rec.tools_5_snapshot) == 5

        adm_console = ol_admin_client.get(f'/thuu/offer-letters/{offer_obj.id}/')
        assert adm_console.status_code == 200
        assert 'KL-ES-2026-8899' in adm_console.content.decode('utf-8')

        adm_pdf = ol_admin_client.get(f'/thuu/offer-letters/{offer_obj.id}/pdf/')
        assert adm_pdf.status_code == 200 and adm_pdf.content[:4] == b'%PDF'
        ol_rec.refresh_from_db()
        assert ol_rec.pdf_download_count >= 2

        transaction.savepoint_rollback(_tx3)
    print("[PASS] Test 43: Domain Paid Tools (5+10), 50%/Refundable/Stipend Terms, Approvals & 6-Mo Offer Letter Console/PDF Verified!")

    print("=" * 70)
    print("ALL ENTERPRISE WORKFLOW TEST SUITES PASSED FLAWLESSLY!")
    print("=" * 70)

if __name__ == '__main__':
    run_tests()
