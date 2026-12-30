<div align="center">

# BLUE ORIGIN — EdTech, Recruitment, Internship & Assessment Platform

*Full-Screen 1080p60 Hero Experience (`/homepage/`), Warm Champagne Gold & Ivory Design System, 23 Specialized Domains, Startup Partners Ecosystem, Google Sheets Lead Capture, Razorpay & UPI Checkout with PDF Receipts, Daily Payment Link Monitor, Async Admin Mail & Invite-Only AI Proctored Assessments*

---

![Python](https://img.shields.io/badge/PYTHON-3.14%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Django](https://img.shields.io/badge/DJANGO-6.1.4-092E20?style=for-the-badge&logo=django&logoColor=white)
![Bootstrap](https://img.shields.io/badge/BOOTSTRAP-5.3-7952B3?style=for-the-badge&logo=bootstrap&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLITE-DATABASE-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Chart.js](https://img.shields.io/badge/CHART.JS-ANALYTICS-FF6384?style=for-the-badge&logo=chartdotjs&logoColor=white)
![Email](https://img.shields.io/badge/EMAIL-SMTP%20%2F%20HTTPS%20API-EA4335?style=for-the-badge&logo=gmail&logoColor=white)
![ReportLab](https://img.shields.io/badge/REPORTLAB-OFFICIAL%20PDF-C0392B?style=for-the-badge)
![OpenPyXL](https://img.shields.io/badge/OPENPYXL-EXCEL%20SUITE-217346?style=for-the-badge)
![Security](https://img.shields.io/badge/SECURITY-INVITE--ONLY%20%2B%20PASSKEY-4CAF50?style=for-the-badge)
![License](https://img.shields.io/badge/LICENSE-PROPRIETARY-1976D2?style=for-the-badge&logo=github&logoColor=white)

---

</div>

---

## Key Features

- **Unified Design System (`static/css/blue_origin_theme.css`):**
  - Warm Champagne Gold (`#d4af37` / `#e8d8b9` / `#f3e6c2`) & Ivory (`#faf6ef`) on Obsidian (`#05070a`) applied across **all** public, course, student, payment, and `/thuu/` admin pages.
  - High-contrast WCAG-compliant typography (`DM Sans` / `Space Grotesk` / `Samsung Sharp Sans` stack) and silky **iOS-style native `@view-transition`** page navigation (`cubic-bezier(0.32, 0.72, 0, 1)`).
- **Cinematic 1080p60 Full-Screen Hero (`templates/portal/home.html`):**
  - Watermark-free, full-bleed `1920×1080 @ 60fps` video (`static/video/korlance_vision.mp4`) with celebration/portal ring cleanly removed.
  - Choreographed particle-dust-to-headline reveal timed directly to the video playback loop (starts pure video, champagne-gold dust forms the headline after the bag throw, info card & CTAs glide in at the desk).
  - Transparent borderless floating header (`BLUE ORIGIN` 3-diamond geometric mark + crisp font wordmark).
- **23 Career Domains & Interactive Course Previews:**
  - Full-width domain catalog (`/domains/`), individual course detail pages (`/courses/<slug>/`) with interactive `01 · Learn / 02 · Build / 03 · Certify` preview panels, syllabus accordions, and enrollment flow (`/enroll/`).
- **Assessment & Recruitment Automation:**
  - Candidate management, Excel batch uploads, Round 1 / Round 2 / Round 3 invitations, timed proctored online exams, question bank management, automated results, and consolidated Excel/PDF reports.
- **Payments, UPI Verification & Offer Letters:**
  - Razorpay checkout & signed webhooks, dynamic UPI checkout with screenshot validation, payment link health checks, downloadable PDF receipts, and admin-released offer letters.
- **Hardened Admin Executive Portal (`/thuu/`):**
  - Staff-only authorization, 30-minute sliding inactivity timeout, superuser-gated `/thuu/database/` & `/thuu/settings/`, **6-digit PIN gate** with brute-force lockouts & navigation auto-lock, and masked secret storage.
  - Full security review documented in **[BLUE_ORIGIN_SECURITY_AUDIT.md](BLUE_ORIGIN_SECURITY_AUDIT.md)**.

---

## Project Structure

```text
BlueOrigin Main/
├── .env.example                     # Safe template for backend environment variables
├── .gitignore                       # Excludes .env, db.sqlite3, venv/, media/, staticfiles/
├── BLUE_ORIGIN_SECURITY_AUDIT.md    # 30-category security audit report & test results
├── manage.py                        # Django CLI entrypoint
├── requirements.txt                 # Python dependencies
├── run_blue_origin.bat              # One-click Windows launcher
├── seed_full_database.py            # Seeds 23 domains & question bank
├── test_all_pages.py                # Automated route check (public, student, admin)
├── test_security_hardening.py       # 10-point security regression suite
├── korlance_portal/                 # Django settings, root URLs, WSGI
├── core/                            # Context processors, theme tokens & security helpers
├── portal/                          # Homepage, 23 domains, courses, enrollments, receipts
├── payments/                        # Payment offers, Razorpay/UPI webhooks, offer letters
├── admin_dashboard/                 # Executive Admin Portal (/thuu/) & session middleware
├── domains/, students/, questions/  # Domain, candidate & question bank apps
├── examinations/, proctoring/       # Exam delivery, anti-cheat & proctoring logs
├── results/, email_service/         # Scoring, PDF/Excel reports & SMTP/API mailer
├── templates/                       # Unified HTML templates (public, student, admin, emails)
└── static/
    ├── css/blue_origin_theme.css    # Single-source-of-truth design system
    ├── js/                          # 3D scenes, transitions & async helpers
    └── video/korlance_vision.mp4    # Full 1080p60 hero video (watermark removed)
```

---

## Quick Start (Local Development)

### Prerequisites
- **Python 3.11+** (tested on Python `3.14.2`)
- **Git**

### Option A — One-Click (Windows)
Double-click **`run_blue_origin.bat`**. It activates/creates `venv`, runs `manage.py check`, applies migrations, collects static assets, and starts the server at `http://127.0.0.1:8000/`.

### Option B — Manual PowerShell (Windows)
```powershell
git clone https://github.com/shaikbaji18/BLUE-ORIGIN-OG.git
cd BLUE-ORIGIN-OG

python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

Copy-Item .env.example .env
# Generate a strong secret key and paste it into DJANGO_SECRET_KEY in .env:
python -c "import secrets; print(secrets.token_urlsafe(50))"

python manage.py check
python manage.py migrate --noinput
python manage.py collectstatic --noinput
python manage.py runserver 127.0.0.1:8000
```

### Local URLs
| Page | URL |
| --- | --- |
| **Homepage (1080p60 Video Hero)** | `http://127.0.0.1:8000/homepage/` |
| **All 23 Domains** | `http://127.0.0.1:8000/domains/` |
| **Course Detail Example** | `http://127.0.0.1:8000/courses/ai-ml/` |
| **Course Enrollment** | `http://127.0.0.1:8000/enroll/` |
| **Executive Admin Portal** | `http://127.0.0.1:8000/thuu/` |

---

## Environment Variables (`.env`)

Never commit `.env` to Git. Copy `.env.example` → `.env` and fill in your values:

| Variable | Purpose |
| --- | --- |
| `DJANGO_SECRET_KEY` | Strong unique random key (required when `DEBUG=False`) |
| `DJANGO_DEBUG` | `True` for local dev, **`False`** in production |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated allowed domain names |
| `SITE_BASE_URL` | Canonical HTTPS base URL |
| `CSRF_TRUSTED_ORIGINS` | Trusted origins for CSRF protection |
| `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD` | SMTP credentials (or `RESEND_API_KEY` / `BREVO_API_KEY`) |
| `RAZORPAY_KEY_ID` / `RAZORPAY_KEY_SECRET` / `RAZORPAY_WEBHOOK_SECRET` | Razorpay server-side keys |
| `GOOGLE_SHEETS_WEBHOOK_URL` / `GOOGLE_SHEET_ID` | Optional Google Sheets lead sync |
| `PG_DB_HOST` / `PG_DB_NAME` / `PG_DB_USER` / `PG_DB_PASSWORD` | Optional PostgreSQL config for production |

---

## Testing & Security Verification

Run inside the activated `venv`:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python test_all_pages.py            # Verifies all public, student, course & /thuu/ admin routes
python test_security_hardening.py   # Runs all 10 security regression checks (Sec-01..Sec-10)
```

See **[BLUE_ORIGIN_SECURITY_AUDIT.md](BLUE_ORIGIN_SECURITY_AUDIT.md)** for full findings, evidence, test outputs, and production hardening recommendations.

---

## License & Collaboration

- Keep `.env`, `db.sqlite3`, `venv/`, `media/`, `staticfiles/`, and `private_exports/` **out of Git**.
- Use feature branches and Pull Requests for team collaboration (`git checkout -b feat/your-change`).
- Enable **Private visibility**, **Secret Scanning**, and **Dependabot** in GitHub repository settings.
