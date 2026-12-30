import os
import sys
import django

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'korlance_portal.settings')
django.setup()

from django.test import Client
from students.models import Student
from domains.models import Domain
from questions.models import Question

def test_all():
    c = Client()
    print("=" * 60)
    print("TESTING ALL PUBLIC & STUDENT URLS")
    print("=" * 60)

    # Public URLs
    public_urls = [
        ('/', [302]),
        ('/homepage/', [200]),
        ('/domains/', [200]),
        ('/hompage/', [302]),
        ('/korlance/homepage/', [302]),
        ('/courses/ai-ml/', [200]),
        ('/enroll/', [200]),
        ('/register/', [404]),
        ('/instructions/', [200, 302]),
        ('/results/', [200, 302]),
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

    s = Student.objects.first()
    if s and s.invitation_token:
        invite_url = f"/exam/invite/{s.invitation_token}/"
        resp = c.get(invite_url)
        if resp.status_code in [200, 302]:
            print(f"[OK] {invite_url[:25]}...      -> {resp.status_code}")
        else:
            print(f"[FAIL] {invite_url} -> {resp.status_code}")
            errors += 1

    print("\n" + "=" * 60)
    print("TESTING ALL ADMIN DASHBOARD URLS")
    print("=" * 60)

    # Login admin
    login_success = c.login(username='admin123', password='admin123')
    if not login_success:
        login_success = c.login(username='admin', password='Admin@Korlance2026')
    print(f"Admin Login Success: {login_success}")
    assert login_success, "Could not log in as admin"

    admin_urls = [
        '/thuu/',
        '/thuu/login/',
        '/thuu/dashboard/',
        '/thuu/students/',
        '/thuu/students/?status=completed',
        '/thuu/students/?status=not_attempted',
        '/thuu/excel-upload/',
        '/thuu/invitations/',
        '/thuu/invitations/?tab=round1',
        '/thuu/invitations/?tab=round2',
        '/thuu/invitations/?tab=round3',
        '/thuu/send-payment-link/',
        '/thuu/offer-letters/',
        '/thuu/leads-enrollments/',
        '/thuu/payment-links/',
        '/thuu/email-logs/',
        '/thuu/email-logs/?type=invitation',
        '/thuu/email-logs/?type=round2_interview',
        '/thuu/email-logs/?type=round3_telephonic',
        '/thuu/proctoring/',
        '/thuu/questions/',
        '/thuu/questions/add/',
        '/thuu/domains/',
        '/thuu/reports/',
        '/thuu/reports/?view=day',
        '/thuu/reports/?view=month',
        '/thuu/reports/?view=all',
        '/thuu/settings/',
    ]

    if s:
        admin_urls.append(f'/thuu/students/{s.id}/')

    q = Question.objects.first()
    if q:
        admin_urls.append(f'/thuu/questions/{q.id}/edit/')

    for url in admin_urls:
        resp = c.get(url)
        if resp.status_code == 200:
            print(f"[OK] {url:<45} -> 200")
        elif resp.status_code == 302:
            print(f"[REDIRECT] {url:<45} -> 302 to {resp.url}")
        else:
            print(f"[FAIL] {url:<45} -> {resp.status_code}")
            print("Error details:")
            content_sample = resp.content.decode('utf-8', errors='ignore')
            # Extract exception title if Django debug page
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

if __name__ == '__main__':
    test_all()
