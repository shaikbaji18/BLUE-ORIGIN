import os
import sys
import django

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'korlance_portal.settings')
django.setup()

from django.test import Client
from students.models import Student
from domains.models import Domain

def test_all():
    c = Client()
    print("=" * 60)
    print("TESTING ALL BLUE ORIGIN PUBLIC, DISABLED EXAM & ADMIN URLS")
    print("=" * 60)

    # Public URLs + explicitly disabled Exam/Interview routes (must return 404)
    public_urls = [
        ('/', [302]),
        ('/homepage/', [200]),
        ('/domains/', [200]),
        ('/hompage/', [302]),
        ('/blue-origin/homepage/', [302]),
        ('/courses/ai-ml/', [200]),
        ('/enroll/', [200]),
        ('/register/', [404]),
        ('/instructions/', [404]),
        ('/results/', [404]),
        ('/exam/verify-passkey/', [404]),
        ('/api/exam/save-answer/', [404]),
        ('/api/proctoring/log/', [404]),
    ]

    errors = 0
    for url, allowed in public_urls:
        resp = c.get(url)
        status = resp.status_code
        if status in allowed:
            print(f"[OK] {url:<30} -> {status}")
        else:
            print(f"[FAIL] {url:<30} -> {status}")
            print("Content:", resp.content.decode('utf-8', errors='ignore')[:400])
            errors += 1

    # Verify BLUE ORIGIN brand, palette & 3D hooks appear on /homepage/
    home_html = c.get('/homepage/').content.decode('utf-8', errors='ignore')
    assert 'BLUE ORIGIN PRIVATE LIMITED' in home_html, 'Missing BLUE ORIGIN brand on homepage!'
    assert 'blue_origin_theme.css' in home_html, 'Missing BLUE ORIGIN theme CSS on homepage!'
    assert 'korlance_vision.mp4' in home_html, 'Missing hero video on homepage!'
    assert 'korlance_hero3d.js' in home_html and 'korlance_transitions.js' in home_html

    s = Student.objects.first()
    if s and s.invitation_token:
        invite_url = f"/exam/invite/{s.invitation_token}/"
        resp = c.get(invite_url)
        if resp.status_code == 404:
            print(f"[OK] {invite_url[:25]}...      -> 404 (Exam disabled)")
        else:
            print(f"[FAIL] {invite_url} -> {resp.status_code} (expected 404)")
            errors += 1

    print("\n" + "=" * 60)
    print("TESTING ALL ADMIN DASHBOARD URLS")
    print("=" * 60)

    # Login admin
    login_success = c.login(username='admin123', password='admin123')
    if not login_success:
        login_success = c.login(username='admin', password='Admin@BlueOrigin2026')
    print(f"Admin Login Success: {login_success}")
    assert login_success, "Could not log in as admin"

    admin_urls = [
        ('/thuu/', [200]),
        ('/thuu/login/', [200, 302]),
        ('/thuu/dashboard/', [200]),
        ('/thuu/students/', [200]),
        ('/thuu/students/?status=completed', [200]),
        ('/thuu/students/?status=not_attempted', [200]),
        ('/thuu/excel-upload/', [200]),
        ('/thuu/send-payment-link/', [200]),
        ('/thuu/offer-letters/', [200]),
        ('/thuu/leads-enrollments/', [200]),
        ('/thuu/payment-links/', [200]),
        ('/thuu/email-logs/', [200]),
        ('/thuu/domains/', [200]),
        ('/thuu/reports/', [200]),
        ('/thuu/reports/?view=day', [200]),
        ('/thuu/reports/?view=month', [200]),
        ('/thuu/reports/?view=all', [200]),
        ('/thuu/settings/', [200, 302]),
        # Removed Interview/Proctoring/Questions admin pages -> 404
        ('/thuu/invitations/', [404]),
        ('/thuu/send-interview-individual/', [404]),
        ('/thuu/proctoring/', [404]),
        ('/thuu/questions/', [404]),
    ]

    if s:
        admin_urls.append((f'/thuu/students/{s.id}/', [200]))

    for url, allowed in admin_urls:
        resp = c.get(url)
        if resp.status_code in allowed:
            print(f"[OK] {url:<45} -> {resp.status_code}")
        else:
            print(f"[FAIL] {url:<45} -> {resp.status_code} (expected {allowed})")
            content_sample = resp.content.decode('utf-8', errors='ignore')
            import re
            m = re.search(r'<h1>([^<]+)</h1>', content_sample)
            if m:
                print("  Exception:", m.group(1))
            else:
                print("  Content snippet:", content_sample[:300])
            errors += 1

    print("\n" + "=" * 60)
    if errors == 0:
        print("PERFECT: ALL PAGES RENDERED CLEANLY WITH ZERO ERRORS!")
    else:
        print(f"ATTENTION: {errors} PAGE(S) HAD RENDERING ERRORS.")
    print("=" * 60)
    assert errors == 0, f"{errors} page(s) failed!"

if __name__ == '__main__':
    test_all()
