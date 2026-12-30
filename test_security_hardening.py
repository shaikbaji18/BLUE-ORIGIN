"""
Dedicated Security Regression Test Suite for KORLANCE Platform.
Verifies access control, IDOR protection, privilege escalation blocking,
rate limiting, XSS encoding, upload safety, formula sanitization, and payment integrity
using isolated temporary test records (safe rollback/cleanup).
"""

import hashlib
import hmac
import json
import os
import uuid

import django
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'korlance_portal.settings')
django.setup()

from django.contrib.auth.models import User
from django.test import Client
from django.utils import timezone
from datetime import timedelta

from core.models import SystemSetting
from core.security import sanitize_spreadsheet_cell
from domains.models import Domain
from examinations.models import ExaminationAttempt
from payments.models import PaymentOffer
from portal.models import Course, CourseEnrollment, InternshipLead
from students.models import Student


def run_security_tests():
    print('=' * 70)
    print('RUNNING KORLANCE SECURITY HARDENING REGRESSION SUITE')
    print('=' * 70)
    cache.clear()
    suffix = uuid.uuid4().hex[:8]
    domain = Domain.objects.filter(is_active=True).first()
    assert domain is not None, 'Expected at least one active domain'

    created_objs = []
    orig_smtp_pwd = SystemSetting.get_value('SMTP_PASSWORD', '')
    orig_db_pin_qs = SystemSetting.objects.filter(key='DB_MANAGER_PIN_HASH').first()
    orig_db_pin_hash = orig_db_pin_qs.value if orig_db_pin_qs else None
    orig_db_mob_qs = SystemSetting.objects.filter(key='DB_RECOVERY_MOBILE').first()
    orig_db_mob = orig_db_mob_qs.value if orig_db_mob_qs else None

    try:
        # 1. Create temporary staff (non-superuser), ordinary user, and superuser accounts
        staff_user = User.objects.create_user(
            username=f'sec_staff_{suffix}',
            email=f'sec_staff_{suffix}@korlance.local',
            password='Str0ng!StaffPass#99',
            is_staff=True,
            is_superuser=False,
        )
        normal_user = User.objects.create_user(
            username=f'sec_norm_{suffix}',
            email=f'sec_norm_{suffix}@korlance.local',
            password='Str0ng!NormPass#99',
            is_staff=False,
            is_superuser=False,
        )
        super_user = User.objects.create_user(
            username=f'sec_super_{suffix}',
            email=f'sec_super_{suffix}@korlance.local',
            password='Str0ng!SuperPass#99',
            is_staff=True,
            is_superuser=True,
        )
        created_objs.extend([staff_user, normal_user, super_user])

        # Test 1: Legacy /admin Removed (404) & Unauthenticated / Non-Staff Denied Access Control
        anon = Client()
        assert anon.get('/admin').status_code == 404
        assert anon.get('/admin/').status_code == 404
        assert anon.get('/admin/login/').status_code == 404
        for url in ['/thuu/dashboard/', '/thuu/students/', '/thuu/settings/', '/thuu/database/students/']:
            r = anon.get(url)
            assert r.status_code == 302 and '/thuu/login/' in r.url, f'Anon allowed on {url}: {r.status_code}'

        norm_client = Client()
        assert norm_client.login(username=normal_user.username, password='Str0ng!NormPass#99')
        assert norm_client.get('/thuu/dashboard/').status_code == 302
        print('[PASS] Sec-01: Anonymous & non-staff access to admin routes denied (302 -> login).')

        # Test 2: Privilege Escalation Blocking (is_staff cannot access Users/Settings CRUD or /django-admin/)
        staff_client = Client()
        assert staff_client.login(username=staff_user.username, password='Str0ng!StaffPass#99')
        assert staff_client.get('/thuu/database/users/').status_code == 403
        assert staff_client.post('/thuu/database/users/create/', {'username': 'evil', 'is_superuser': 'on'}).status_code == 403
        assert staff_client.get(f'/thuu/database/users/{staff_user.id}/edit/').status_code == 403
        assert staff_client.get('/thuu/database/settings/').status_code == 403
        assert staff_client.get('/django-admin/').status_code in (302, 403)
        print('[PASS] Sec-02: Vertical privilege escalation & sensitive DB tabs blocked for non-superuser staff (403).')

        # Test 3: Database & Settings PIN Gate (6-Hole Lock, Back Auto-Lock, Rate Limit, Mobile Reset) + Secret Masking
        SystemSetting.objects.filter(key='DB_MANAGER_PIN_HASH').delete()
        SystemSetting.set_value('DB_RECOVERY_MOBILE', '9494422654')
        sentinel_secret = f'GMAIL_APP_PWD_SECRET_{suffix}'
        SystemSetting.set_value('SMTP_PASSWORD', sentinel_secret)
        super_client = Client()
        assert super_client.login(username=super_user.username, password='Str0ng!SuperPass#99')

        # Locked database AND System/SMTP settings both redirect to PIN gate
        assert super_client.get('/thuu/settings/').status_code == 302
        assert super_client.get('/thuu/database/settings/').status_code == 302

        # Minimal 6-hole PIN page has no visible 0-9 keypad buttons
        pin_gate_html = super_client.get('/thuu/database-pin/').content.decode()
        assert 'pin-hole' in pin_gate_html
        assert 'iphoneKeypad' not in pin_gate_html

        # Setup 6-digit PIN + brute-force lockout + mobile reset check
        setup_r = super_client.post('/thuu/database-pin/', {'pin': '482913', 'confirm_pin': '482913', 'next': '/thuu/settings/'})
        assert setup_r.status_code == 302
        super_client.post('/thuu/database-pin/lock/')
        assert super_client.get('/thuu/settings/').status_code == 302
        assert super_client.get('/thuu/database/settings/').status_code == 302

        # Wrong mobile reset blocked (403)
        assert super_client.post('/thuu/database-pin/reset/', {'action': 'send_reset_otp', 'recovery_mobile': '9999999999'}).status_code == 403

        # Wrong PIN brute-force rate limit -> 429
        for _ in range(5):
            super_client.post('/thuu/database-pin/', {'pin': '000000'})
        assert super_client.post('/thuu/database-pin/', {'pin': '482913'}).status_code == 429

        # Clear brute-force cache, unlock with valid 6-digit PIN -> secrets remain masked on BOTH Settings & DB Browser
        cache.clear()
        unlock_r = super_client.post('/thuu/database-pin/', {'pin': '482913', 'next': '/thuu/settings/'})
        assert unlock_r.status_code == 302
        settings_resp = super_client.get('/thuu/settings/')
        assert settings_resp.status_code == 200
        assert 'no-store' in settings_resp.headers.get('Cache-Control', '')
        settings_html = settings_resp.content.decode()
        assert sentinel_secret not in settings_html, 'Plaintext SMTP_PASSWORD leaked in /thuu/settings/ HTML!'
        db_settings_html = super_client.get('/thuu/database/settings/').content.decode()
        assert sentinel_secret not in db_settings_html, 'Plaintext SMTP_PASSWORD leaked in /thuu/database/settings/!'

        # Clicking Back onto PIN gate locks immediately & requires re-entering PIN
        back_pin_resp = super_client.get('/thuu/database-pin/')
        assert back_pin_resp.status_code == 200
        assert super_client.get('/thuu/settings/').status_code == 302
        assert super_client.get('/thuu/database/settings/').status_code == 302

        # Unlock again, then navigating Back/away to another admin page (/thuu/dashboard/) locks DB & Settings immediately
        cache.clear()
        assert super_client.post('/thuu/database-pin/', {'pin': '482913', 'next': '/thuu/database/'}).status_code == 302
        assert super_client.get('/thuu/database/').status_code == 200
        assert super_client.get('/thuu/dashboard/').status_code == 200
        assert super_client.get('/thuu/database/').status_code == 302
        assert super_client.get('/thuu/settings/').status_code == 302
        print('[PASS] Sec-03: 6-hole PIN protects DB & Settings, Back/navigation auto-lock, brute-force lockouts (429), mobile check, and secret masking verified.')

        # Test 4: Dangerous GET Mutations Blocked (405 Method Not Allowed)
        s_del = Student.objects.create(
            full_name=f'GetDel {suffix}', email=f'getdel_{suffix}@example.com', mobile_number='9876543210', domain=domain
        )
        created_objs.append(s_del)
        assert super_client.get(f'/thuu/students/{s_del.id}/delete/').status_code == 405
        assert super_client.get(f'/thuu/students/{s_del.id}/send-interview/').status_code == 405
        assert super_client.get(f'/thuu/students/{s_del.id}/send-telephonic/').status_code == 405
        assert Student.objects.filter(id=s_del.id).exists()
        print('[PASS] Sec-04: State-changing GET requests blocked cleanly (405 Method Not Allowed).')

        # Test 5: Exam Save-Answer & Proctoring API IDOR Protection
        s1 = Student.objects.create(
            full_name=f'Victim {suffix}',
            email=f'victim_{suffix}@example.com',
            mobile_number='9111111111',
            domain=domain,
            invitation_sent=True,
            passkey_required=True,
        )
        s2 = Student.objects.create(
            full_name=f'Attacker {suffix}',
            email=f'attacker_{suffix}@example.com',
            mobile_number='9222222222',
            domain=domain,
            invitation_sent=True,
            passkey_required=True,
        )
        created_objs.extend([s1, s2])
        victim_attempt = ExaminationAttempt.objects.create(
            student=s1, domain=domain, total_questions=30, expires_at=timezone.now() + timedelta(minutes=30)
        )
        created_objs.append(victim_attempt)

        # Unauthenticated API call -> 401
        assert anon.post(
            '/api/exam/save-answer/',
            data=json.dumps({'attempt_uuid': str(victim_attempt.attempt_uuid), 'question_id': 1, 'selected_option': 'A'}),
            content_type='application/json',
        ).status_code == 401
        assert anon.post(
            '/api/proctoring/log/',
            data=json.dumps({'attempt_uuid': str(victim_attempt.attempt_uuid), 'incident_type': 'tab_switch'}),
            content_type='application/json',
        ).status_code == 401

        # Cross-student IDOR -> 403
        att_client = Client()
        att_client.get(f'/exam/invite/{s2.invitation_token}/')
        att_client.post('/exam/verify-passkey/', {'passkey': s2.exam_passkey})
        assert att_client.post(
            '/api/exam/save-answer/',
            data=json.dumps({'attempt_uuid': str(victim_attempt.attempt_uuid), 'question_id': 1, 'selected_option': 'A'}),
            content_type='application/json',
        ).status_code == 403
        assert att_client.post(
            '/api/proctoring/log/',
            data=json.dumps({'attempt_uuid': str(victim_attempt.attempt_uuid), 'incident_type': 'tab_switch'}),
            content_type='application/json',
        ).status_code == 403
        print('[PASS] Sec-05: Unauthenticated & cross-student IDOR on exam/proctoring APIs blocked (401/403).')

        # Test 6: Brute-Force Lockout on Passkey Verification & Admin Login
        cache.clear()
        s_lock = Client()
        s_lock.get(f'/exam/invite/{s1.invitation_token}/')
        for _ in range(5):
            s_lock.post('/exam/verify-passkey/', {'passkey': '000000'})
        locked_resp = s_lock.post('/exam/verify-passkey/', {'passkey': s1.exam_passkey})
        assert locked_resp.status_code == 429, f'Expected 429 passkey lockout, got {locked_resp.status_code}'

        login_anon = Client()
        for _ in range(6):
            login_anon.post('/thuu/login/', {'username': super_user.username, 'password': 'wrong-password'})
        locked_login = login_anon.post('/thuu/login/', {'username': super_user.username, 'password': 'Str0ng!SuperPass#99'})
        assert locked_login.status_code == 429, f'Expected 429 admin login lockout, got {locked_login.status_code}'
        print('[PASS] Sec-06: Brute-force rate limits enforced on Admin Login and 6-Digit Passkey (429).')

        # Test 7: Stored XSS Neutralization in Admin Dashboard & Leads Charts (json_script)
        cache.clear()
        xss_payload = f'</script><script>alert("xss_{suffix}")</script>'
        lead = InternshipLead.objects.create(
            name=f'Lead {suffix}',
            email=f'lead_{suffix}@example.com',
            phone='9876543210',
            college='=1+1',
            branch='CSE',
            year='4th Year',
            usn='1BG22CS001',
            preferred_domain=xss_payload,
            duration='3 Months',
        )
        created_objs.append(lead)
        dash_html = super_client.get('/thuu/dashboard/').content.decode()
        le_html = super_client.get('/thuu/leads-enrollments/').content.decode()
        assert '<script>alert(' not in dash_html and f'\\u003C/script\\u003E' in dash_html, 'Dashboard XSS escape failed!'
        assert '<script>alert(' not in le_html and f'\\u003C/script\\u003E' in le_html, 'Leads page XSS escape failed!'
        print('[PASS] Sec-07: Stored XSS payloads escaped via json_script on Admin Dashboard & Leads charts.')

        # Test 8: Malicious File Upload & Formula Injection Prevention
        svg_payload = SimpleUploadedFile('evil.svg', b'<svg onload=alert(1)></svg>', content_type='image/svg+xml')
        r_svg = super_client.post('/thuu/send-payment-link/', {
            'action': 'save_partner_logo',
            'partner_name': f'EvilPartner {suffix}',
            'logo_image': svg_payload,
        }, follow=True)
        assert not os.path.exists(os.path.join('media', 'partner_logos', 'evil.svg')), 'Dangerous SVG logo was saved!'
        assert sanitize_spreadsheet_cell('=HYPERLINK("http://evil")').startswith("'")
        assert sanitize_spreadsheet_cell('+1234').startswith("'")
        assert sanitize_spreadsheet_cell(1234) == 1234
        csv_resp = super_client.get('/thuu/leads-enrollments/export/leads/csv/')
        assert b"'=1+1" in csv_resp.content, 'CSV formula neutralization failed!'
        print('[PASS] Sec-08: Dangerous SVG/script uploads blocked & CSV/Sheets formula injection neutralized.')

        # Test 9: Payment Integrity (Webhook Underpayment Rejected, Expired Offer Returns 410, Unpaid PDF Blocked)
        SystemSetting.set_value('RAZORPAY_WEBHOOK_SECRET', f'wh_sec_{suffix}')
        course = Course.objects.filter(is_active=True).first()
        enr = CourseEnrollment.objects.create(
            course=course,
            name=f'PayTest {suffix}',
            email=f'pay_{suffix}@example.com',
            phone='9876543210',
            amount=course.price,
            razorpay_order_id=f'order_sec_{suffix}',
        )
        created_objs.append(enr)
        assert anon.get(f'/receipt/course/{enr.enrollment_token}/?format=pdf').status_code == 403

        underpaid_payload = json.dumps({
            'event': 'payment.captured',
            'payload': {'payment': {'entity': {'id': f'pay_{suffix}', 'order_id': enr.razorpay_order_id, 'amount': 100, 'currency': 'INR'}}},
        }).encode('utf-8')
        sig = hmac.new(f'wh_sec_{suffix}'.encode(), underpaid_payload, hashlib.sha256).hexdigest()
        wh_resp = anon.post('/webhooks/razorpay/', data=underpaid_payload, content_type='application/json', HTTP_X_RAZORPAY_SIGNATURE=sig)
        assert wh_resp.status_code == 400, f'Expected underpayment rejection (400), got {wh_resp.status_code}'
        enr.refresh_from_db()
        assert enr.status == 'pending'

        exp_offer = PaymentOffer.objects.create(
            student=s1,
            razorpay_link='https://rzp.io/l/testoffer',
            actual_price=7999,
            discounted_price=4999,
            expires_at=timezone.now() - timedelta(hours=2),
        )
        created_objs.append(exp_offer)
        assert anon.get(f'/offer/{exp_offer.offer_token}/').status_code == 410
        bad_link_resp = super_client.post(
            '/thuu/payment-links/',
            {
                'action': 'save_course_link',
                'course_id': course.id,
                'price': '-500',
                'payment_link_url': 'https://evil.com/phish',
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        assert bad_link_resp.status_code == 400, f'Expected 400 for bad link/price, got {bad_link_resp.status_code}'
        course.refresh_from_db()
        assert course.price > 0 and course.payment_link_url != 'https://evil.com/phish'
        print('[PASS] Sec-09: Razorpay underpayment rejected, expired offers hidden (410), negative prices/non-RZP links blocked.')

        # Test 10: Security Response Headers & Host Header Protection
        pub_resp = anon.get('/homepage/')
        assert 'Content-Security-Policy' in pub_resp.headers
        assert pub_resp.headers.get('X-Content-Type-Options') == 'nosniff'
        assert pub_resp.headers.get('X-Frame-Options') == 'DENY'
        assert 'Permissions-Policy' in pub_resp.headers
        bad_host = anon.get('/homepage/', HTTP_HOST='evil-phisher.com')
        assert bad_host.status_code == 400, f'Expected 400 DisallowedHost, got {bad_host.status_code}'
        print('[PASS] Sec-10: Defense-in-depth CSP, X-Frame-Options, nosniff, and Host validation verified.')

        print('=' * 70)
        print('ALL 10 SECURITY HARDENING REGRESSION TESTS PASSED!')
        print('=' * 70)
    finally:
        cache.clear()
        SystemSetting.set_value('SMTP_PASSWORD', orig_smtp_pwd)
        if orig_db_pin_hash is None:
            SystemSetting.objects.filter(key='DB_MANAGER_PIN_HASH').delete()
        else:
            SystemSetting.set_value('DB_MANAGER_PIN_HASH', orig_db_pin_hash)
        if orig_db_mob is None:
            SystemSetting.objects.filter(key='DB_RECOVERY_MOBILE').delete()
        else:
            SystemSetting.set_value('DB_RECOVERY_MOBILE', orig_db_mob)
        SystemSetting.objects.filter(key='RAZORPAY_WEBHOOK_SECRET', value=f'wh_sec_{suffix}').delete()
        for obj in reversed(created_objs):
            try:
                obj.delete()
            except Exception:
                pass


if __name__ == '__main__':
    run_security_tests()
