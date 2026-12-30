# KORLANCE Enterprise Security Audit & Hardening Report

**Project:** KORLANCE Online Examination, Internship Leads & Course Enrollment Platform  
**Pre-Hardening Checkpoint Commit:** `7000468`  
**Audit Date:** 2026-12-15  
**Scope:** Application architecture analysis, 30-category security audit, defensive remediation, and local verification testing across Django backend, templates, static JS, and configuration.

---

## 1. Executive Security Summary

This audit evaluated the **KORLANCE** web platform against 30 industry security risk domains while preserving all existing UI colors, animations, layouts, routes, and examination/payment workflows.

Key **Critical** and **High** risks identified during the static audit and dynamic verification included:
- Unsafe default configuration (`DEBUG=True` default, fallback `SECRET_KEY`, `ALLOWED_HOSTS=['*']`, env variable mismatch with `.env.example`, and report exports stored inside publicly served `MEDIA_ROOT`).
- Missing session ownership enforcement (**IDOR**) in `/api/exam/save-answer/` and `/api/proctoring/log/`.
- Vertical **privilege escalation** (`is_staff` users able to elevate accounts to `is_superuser` via `DATABASE_MODELS['users']` `fields='__all__'`), exposed plaintext `SMTP_PASSWORD` in Settings HTML / DB browser, and un-gated `/django-admin/`.
- **Stored XSS** vectors via `|safe` chart JSON embeds inside `<script>` tags (populated from public lead inputs), `innerHTML` DOM assignments, and unvalidated `PartnerLogo` SVG/HTML file uploads.
- Missing Razorpay **amount and currency cross-checks** in webhook & API verification, unchecked negative `Course.price` in admin payment-link edits, missing brute-force rate limits on admin login and 6-digit passkeys, and **CSV/Excel/Google Sheets formula injection**.

All confirmed Critical and High code-level issues identified in this audit have been remediated and verified with automated workflow (`test_platform_workflows.py`), page rendering (`test_all_pages.py`), and security regression (`test_security_hardening.py`) test suites. **No platform can be guaranteed 100% secure**; dependency CVE scanning (`pip-audit`), cloud infrastructure/WAF checks, and live external third-party webhook/SMTP delivery remain unverified or operational responsibilities noted in Sections 11–14.

---

## 2. Application Architecture

| Component | Verified Technology / Implementation |
|---|---|
| **Backend Framework** | Python + **Django 6.1.3** (`korlance_portal/settings.py`), WSGI via `gunicorn` (`Procfile`), static files via `whitenoise 6.12.0` |
| **Database** | **SQLite 3** (`db.sqlite3`, timeout 30s) with Django ORM parameterized queries |
| **Frontend** | Django server-rendered HTML templates + Bootstrap 5 / FontAwesome / Chart.js / Three.js / GSAP / Lenis + vanilla JS (`static/js/*.js`) |
| **Admin Authentication** | Django Auth (`is_authenticated and (is_staff or is_superuser)`) + `AdminSessionSecurityMiddleware` (1800s sliding timeout); `/django-admin/` gated to active superusers |
| **Candidate Auth** | Invite token (`secrets.token_urlsafe(32)`) + 6-digit CSPRNG passkey (`secrets.randbelow`, verified via `hmac.compare_digest`) stored in server session |
| **Payments** | **Razorpay** Orders/Checkout (`portal/services.py`), Payment Links + HMAC-SHA256 Webhook (`payments/views.py`), Server API Sync (`payments/services.py`) |
| **External Services** | Resend REST API, Brevo REST API, Gmail SMTP (`email_service/mailer.py`); Google Sheets Webhook / API v4 (`portal/sheets.py`) |
| **Not Present** | No JWT auth, no OAuth/SSO, no GraphQL, no WebSockets, no AI/LLM integrations, no DB Row-Level Security (RLS) |

---

## 3. All 30 Security Audit Categories

| # | Category | Classification | Status / Notes |
|---|---|---|---|
| 01 | Broken Access Control | **Vulnerable -> Remediated** | Admin DB `User`/`SystemSetting` gated to `is_superuser`; state-changing GET routes converted to `@require_POST` |
| 02 | IDOR / BOLA | **Vulnerable -> Remediated** | Session ownership + passkey verification enforced in `save_answer_api` & `log_incident_api`; expired offers return `410`; unpaid receipt PDFs return `403` |
| 03 | Exposed API Keys | **Vulnerable -> Remediated** | `SMTP_PASSWORD` masked in `/admin/settings/` HTML & `/admin/database/settings/`; `.git` history clean (`0` committed secrets) |
| 04 | Price Manipulation | **Vulnerable -> Remediated** | Server-side `course.price` used on checkout; added positive decimal validation (`>0`, `<=1,000,000`) on admin price edits + Razorpay link URL allowlist |
| 05 | Negative Quantity Exploit | **Verified secure for tested scope** | Enrollments are single-unit; price validation tightened cleanly across `payments` and `portal/admin_views.py` |
| 06 | Fake Payment | **Vulnerable -> Remediated** | Added `amount` (paise) and `currency == 'INR'` verification alongside HMAC-SHA256 signature verification in webhook & Razorpay API sync |
| 07 | Coupon & Reward Abuse | **Not applicable** | No coupon or reward redemption system in codebase |
| 08 | Privilege Escalation | **Vulnerable -> Remediated** | Restricted `User` & `SystemSetting` CRUD + `/django-admin/` to `is_superuser`; removed `fields='__all__'`; added `validate_password()` |
| 09 | Auth & OTP Bypass | **Vulnerable -> Remediated** | Added cache-backed brute-force lockout (`429`) on `admin_login_view` and 6-digit `passkey_verify_view` |
| 10 | Prompt Injection | **Not applicable** | No AI/LLM integrations present |
| 11 | Cross-Site Scripting (XSS) | **Vulnerable -> Remediated** | Replaced `|safe` JS chart/question embeds with `json_script` / `escapejs`; removed unsafe `innerHTML`; sandboxed email preview in `<iframe sandbox srcdoc>`; added CSP |
| 12 | Malicious File Upload | **Vulnerable -> Remediated** | Enforced strict raster extensions (`.png/.jpg/.jpeg/.webp`, no SVG/HTML), 2 MB cap & Pillow `verify()` on logos; 5 MB cap & PKzip magic check on spreadsheets |
| 13 | Env Variable Exposure | **Vulnerable -> Remediated** | Fixed `.env.example` vs `settings.py` env name mismatch; `DEBUG` defaults `False`; non-debug requires strong `SECRET_KEY`; reports moved out of `MEDIA_ROOT` |
| 14 | SQL / NoSQL Injection | **Verified secure (SQL)** / **Remediated (Formula Injection)** | ORM parameterized queries used everywhere; added `sanitize_spreadsheet_cell()` across CSV, Excel exports, and Google Sheets sync |
| 15 | JWT Vulnerabilities | **Not applicable** | Uses opaque session IDs & CSPRNG tokens rather than JWT |
| 16 | Rate Limit Bypass & DoS | **Vulnerable -> Remediated** | Added IP rate limiting on lead/checkout APIs, upload memory caps (`DATA_UPLOAD_MAX_MEMORY_SIZE = 5 MB`), and non-public export dir |
| 17 | Row-Level Security (RLS) Bypass | **Not applicable** | SQLite + Django ORM (no Supabase/PostgreSQL RLS) |
| 18 | Predictable Security Tokens | **Verified secure (Tokens)** / **Remediated (Host Poisoning)** | `secrets.token_urlsafe` & `secrets.randbelow` used; disabled `USE_X_FORWARDED_HOST`, enforced `ALLOWED_HOSTS`, and added `build_safe_base_url()` |
| 19 | Cross-Site Request Forgery | **Vulnerable (GET side-effects) -> Remediated** | Enforced `@require_POST` on deletes and dispatch actions; `SameSite='Lax'` cookies; CSRF active everywhere except HMAC-signed Razorpay webhook |
| 20 | CORS Misconfiguration | **Verified secure for tested scope** | No `Access-Control-Allow-Origin: *` or permissive CORS middleware present |
| 21 | Server-Side Request Forgery (SSRF) | **Verified secure for tested scope** | Link monitor enforces HTTPS + Razorpay host allowlist; admin link updates now enforce `validate_razorpay_url()` |
| 22 | Insecure Session Management | **Vulnerable -> Remediated** | Unified `SESSION_COOKIE_AGE = 1800`, `HttpOnly`, `SameSite='Lax'`, `EXPIRE_AT_BROWSER_CLOSE=True`, prod `Secure` cookies, 3600s active exam window |
| 23 | OAuth / SSO Vulnerabilities | **Not applicable** | No third-party OAuth/SSO providers used |
| 24 | Prototype Pollution | **Verified secure for tested scope** | No recursive JS deep-merge utilities operating on untrusted objects |
| 25 | Regular Expression DoS | **Verified secure for tested scope** | Email/phone regexes are linear-time; bounded input field lengths enforced cleanly in APIs |
| 26 | WebSocket Hijacking | **Not applicable** | No WebSockets / Django Channels configured |
| 27 | Server-Side Template Injection | **Verified secure for tested scope** | Django Templates with autoescape enabled; zero dynamic `Template(user_input)` calls |
| 28 | Dependency Vulnerabilities | **Unverified** | `pip-audit` / `safety` not installed; packages in `requirements.txt` use `>=` ranges (Section 12) |
| 29 | Mass Assignment | **Vulnerable -> Remediated** | Replaced `fields='__all__'` with explicit `form_fields` allowlists on all `DATABASE_MODELS`; allowlisted `selected_option`, `submission_type`, and `severity` |
| 30 | Security Misconfiguration | **Vulnerable -> Remediated** | Added CSP, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Permissions-Policy`, `Referrer-Policy`, HTTPS HSTS/SSL settings when `not DEBUG`, safe referer redirects |

---

## 4. Confirmed Vulnerabilities, Affected Files & Line References

1. **Settings & Debug Misconfiguration (`CRITICAL`)** — `korlance_portal/settings.py:18-44, 173-194`, `korlance_portal/urls.py:40-44`
   - Env mismatch (`DJANGO_DEBUG`/`DJANGO_ALLOWED_HOSTS` vs `DEBUG`/`ALLOWED_HOSTS=['*']`), fallback `SECRET_KEY`, insecure `http://` trusted origins, public `/media/` serving exports in `DEBUG=True`.
2. **Exam & Proctoring API IDOR (`CRITICAL`)** — `examinations/views.py:241-290`, `proctoring/views.py:11-43`
   - `save_answer_api` and `log_incident_api` accepted `attempt_uuid` without verifying `request.session['student_id']` ownership or valid options.
3. **Admin Privilege Escalation & Plaintext Secret Exposure (`CRITICAL` / `HIGH`)** — `admin_dashboard/views.py:2107, 2165-2346`, `templates/admin_portal/settings.html:87`
   - Non-superuser `is_staff` users could access `User` (`fields='__all__'`) and `SystemSetting` CRUD; `settings.html` rendered `SMTP_PASSWORD` in HTML value.
4. **Stored XSS in Charts, DOM & Previews (`HIGH`)** — `templates/admin_portal/dashboard.html:643-695`, `templates/admin_portal/leads_enrollments.html:485-510`, `templates/portal/home.html:586`, `static/js/korlance_async_mail.js:104-112`, `templates/admin_portal/send_payment_link.html:647-649`, `templates/student/exam_interface.html:1052`
   - Raw `|safe` script variables and unescaped `innerHTML` sinks.
5. **Webhook / API Underpayment & Unchecked Admin Prices/Links (`HIGH`)** — `payments/views.py:549-612`, `payments/services.py:376-385`, `portal/admin_views.py:366-399`
   - Missing `amount_paid` and `INR` currency checks in Razorpay webhook and sync API; unchecked negative prices and arbitrary URLs in admin payment link manager.
6. **Missing Rate Limits on Auth & Public APIs (`HIGH`)** — `admin_dashboard/views.py:79-115`, `students/views.py:52-61`, `portal/views.py:196-388`
   - No lockout on Admin Login or 6-digit Passkey verification; no throttling on lead/checkout endpoints.
7. **Unvalidated File Uploads & Formula Injection (`HIGH`)** — `payments/views.py:208-216, 276-292`, `admin_dashboard/excel_service.py:253, 534-541, 1108-2253`, `portal/admin_views.py:204-246`, `portal/sheets.py:21-90`
   - SVG/arbitrary `PartnerLogo` uploads, missing file size/magic-byte checks, unescaped spreadsheet formulas (`=`, `+`, `-`, `@`), and Excel reports written into `MEDIA_ROOT`.
8. **Host Poisoning, GET Side-Effects & Open Referer Redirects (`MEDIUM`)** — `korlance_portal/settings.py:22-26`, `admin_dashboard/views.py:533-593, 860-965, 1706`
   - Spoofable `build_absolute_uri`, GET delete/mail handlers, and unvalidated `HTTP_REFERER` redirects.

---

## 5. Implemented Fixes & Files Created/Modified

- **`core/security.py` *(Created)***: Centralized helpers `sanitize_spreadsheet_cell`, `build_safe_base_url`, `safe_redirect_target`, `extract_client_ip`, `is_rate_limited` / `record_rate_hit` / `reset_rate_limit`, `validate_uploaded_spreadsheet`, `validate_uploaded_partner_image`, `is_sensitive_setting_key`, and `get_private_exports_dir`.
- **`korlance_portal/settings.py`**: Strict env parsing (`DJANGO_DEBUG`/`DEBUG`), fail-closed `SECRET_KEY` when `not DEBUG`, explicit `ALLOWED_HOSTS` (no `['*']`), `USE_X_FORWARDED_HOST=False`, HTTPS `CSRF_TRUSTED_ORIGINS`, `HttpOnly` / `SameSite='Lax'` / `Secure` cookies, HSTS & SSL redirect in prod, `DATA_UPLOAD_MAX_MEMORY_SIZE = 5 MB`, aligned `SESSION_COOKIE_AGE = 1800`.
- **`korlance_portal/urls.py`**: Restricted `/django-admin/` `admin.site.has_permission` strictly to active superusers.
- **`admin_dashboard/middleware.py`**: Added `Content-Security-Policy`, `Permissions-Policy`, `X-Content-Type-Options: nosniff`, and `Cache-Control: no-store, private` headers on sensitive routes.
- **`admin_dashboard/views.py`**: Rate-limited `admin_login_view` (`429` after repeated failures); enforced `@require_POST` on deletes/dispatches; validated `HTTP_REFERER` redirects; used `build_safe_base_url()`; masked `SMTP_PASSWORD` in `settings_view` and secret keys in `database_browser_view`; restricted `users` & `settings` DB CRUD to superusers with explicit `form_fields` and `validate_password()`; validated uploaded spreadsheets.
- **`examinations/views.py` & `proctoring/views.py`**: Enforced session `student_id` ownership and passkey verification (`401`/`403`) on `save_answer_api` & `log_incident_api`, allowlisted options/severities/submission types, sanitized client IP extraction, and set 3600s expiry on active exam start.
- **`students/views.py`**: Added 5-attempt / 300s rate limiting (`429`) on `passkey_verify_view` and safe canonical base URL generation.
- **`payments/views.py` & `payments/services.py`**: Enforced amount (paise) and currency (`INR`) verification on webhook & API sync; added image/spreadsheet upload validation; blocked PII display on expired offers (`410`).
- **`portal/views.py`, `portal/admin_views.py`, `portal/sheets.py`, `admin_dashboard/excel_service.py`**: Added per-IP rate limiting on leads & order APIs, input length caps, non-paid PDF receipt blocking (`403`), positive price & Razorpay URL validation on admin updates, in-memory/private report exports (`private_exports/`), and spreadsheet formula neutralization across CSV/XLSX/Sheets.
- **Templates & JS (`dashboard.html`, `leads_enrollments.html`, `exam_interface.html`, `home.html`, `send_payment_link.html`, `questions.html`, `settings.html`, `korlance_async_mail.js`, `.gitignore`)**: Switched to `json_script` / `escapejs`, `textContent` DOM nodes, `<iframe sandbox srcdoc>`, POST question delete form, masked password placeholder, and ignored `private_exports/`.
- **`test_security_hardening.py` *(Created)***: 10 automated security regression checks.

---

## 6. Verification & Test Execution Results

*(Executed after all code modifications; all database mutations used temporary isolated test records cleaned up automatically.)*

| Suite / Command | Result | Scope & Notes |
|---|---|---|
| `manage.py collectstatic --noinput` | **Passed** | Static asset collection clean (`0` errors) |
| `manage.py check` | **Passed** | `System check identified no issues (0 silenced)` |
| `manage.py makemigrations --check --dry-run` | **Passed** | `No changes detected` (schema & existing data preserved cleanly) |
| `test_all_pages.py` | **Passed** | All 11 public/student routes & 27 admin routes rendered cleanly without 500s |
| `test_platform_workflows.py` | **Passed (42/42)** | Existing assessment, passkey, proctoring, Excel exports, offer deck & Razorpay mocks passed (offline SMTP completion alerts logged expected `getaddrinfo failed`) |
| `test_security_hardening.py` | **Passed (10/10)** | Verified auth/RBAC denials, superuser isolation, secret masking, 405 GET blocks, 401/403 API IDOR, 429 rate limits, XSS escaping, upload/formula safety, payment underpayment rejection, CSP & Host checks |

---

## 7. Remaining Security Risks & Unverified Controls

1. **Dependency CVE Audit (`Unverified`)**: `pip-audit` and `safety` were not installed and no online vulnerability database check ran inside this offline sandbox. Current `requirements.txt` uses unpinned `>=` ranges across Django `6.1.3`, `requests 2.34.2`, `pillow 13.0.0`, `openpyxl 3.1.5`, `reportlab 5.1.0`, `whitenoise 6.12.0`, and `urllib3 2.8.0`.
2. **CSP `'unsafe-inline'` Directive (`Residual Risk`)**: Existing inline `<script>` blocks and inline `style=` attributes across templates require `'unsafe-inline'` in CSP until migrated to nonce-based CSP and external CSS/JS files.
3. **Third-Party CDN Subresource Integrity (`Residual Risk`)**: External scripts (`jsdelivr`, `cdnjs`, `checkout.razorpay.com`) currently lack `integrity="..."` hashes.
4. **Distributed Rate-Limiting / Multi-Worker Cache**: Current throttling uses Django's default `LocMemCache`. In multi-worker Gunicorn/WSGI deployments, rate-limit counters are per-worker unless backed by a shared cache (e.g., Redis).
5. **Runtime SMTP / Live Razorpay / Cloud Host Config (`Unverified Live`)**: Live SMTP credentials, production Razorpay keys (`RAZORPAY_WEBHOOK_SECRET`), and hosting WSGI HTTPS termination must be verified against production `.env` on the server.

---

## 8. Recommended Next Steps & Production Deployment Checklist

- [ ] **Rotate credentials if ever previously entered** while `DEBUG=True` or displayed in admin HTML (`EMAIL_HOST_PASSWORD`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`, admin passwords).
- [ ] **Generate a fresh 50+ char random `DJANGO_SECRET_KEY`** and ensure `.env` sets `DJANGO_DEBUG=False` (`DEBUG=False`).
- [ ] **Set `DJANGO_ALLOWED_HOSTS` and `SITE_BASE_URL`** in production `.env` (e.g., `SITE_BASE_URL=https://korlance.pythonanywhere.com`).
- [ ] **Run `pip-audit`** in your CI/build environment and pin exact tested versions in `requirements.txt`.
- [ ] **Confirm HTTPS & WSGI configuration** (`SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, HSTS) and delete any stale pre-hardening spreadsheets previously stored under `media/reports/` or `media/exports/`.
- [ ] **Remove or archive old `/admin-portal/` alias** once confirmed no admin bookmarks rely on it, and add Redis cache if deploying multiple Gunicorn workers.
