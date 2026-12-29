# BLUE ORIGIN — Recruitment, Internship & Assessment Platform

Full-stack platform combining a **Django 5 backend** (repository root) with a **modern Vite 6 + React 19 + TypeScript frontend** (`launchpad/`).

---

## Architecture

| Layer | Location | Tech Stack | Local URL |
| --- | --- | --- | --- |
| **Frontend** | `launchpad/` | Vite 6, React 19, TypeScript, Tailwind CSS v4, Motion (`motion/react`), GSAP ScrollTrigger, Lucide React | `http://127.0.0.1:5173/` |
| **Backend** | Repository root | Django 5, SQLite (local) / PostgreSQL (production via env vars), WhiteNoise, ReportLab, OpenPyXL, `python-dotenv` | `http://127.0.0.1:8000/` |
| **Admin Portal** | `/thuu/` | Protected by staff auth, 30-min sliding session timeout, and 6-digit PIN gate on `/thuu/database/` & `/thuu/settings/` | `http://127.0.0.1:8000/thuu/` |

---

## Folder Structure

```text
BLUE-ORIGIN/
├── .env.example                 # Safe template for backend environment variables
├── .gitignore                   # Excludes .env, db.sqlite3, venv/, media/, staticfiles/
├── manage.py                    # Django CLI entrypoint
├── requirements.txt             # Python backend dependencies
├── run_blue_origin.bat          # One-click Windows backend launcher
├── seed_full_database.py        # Seeds 23 domains & question bank (reads ADMIN_INITIAL_PASSWORD from .env)
├── test_all_pages.py            # Public, disabled-route (404), and admin route checks
├── test_security_hardening.py   # 10-point security regression suite
├── korlance_portal/             # Django settings, root URLs, WSGI
├── core/                        # Shared security helpers (rate limiting, formula sanitization, review moderation)
├── portal/                      # Courses, leads, enrollments, receipts, domains & moderated reviews APIs
├── payments/                    # Payment offers, Razorpay/UPI checkout & webhooks, offer letters
├── admin_dashboard/             # Admin Executive Portal (/thuu/) + session security middleware
├── domains/, students/, ...     # Core platform Django apps
└── launchpad/                   # Standalone Vite 6 + React 19 + TypeScript frontend
    ├── .gitignore               # Excludes node_modules/, dist/, .env
    ├── public/
    │   └── hero-story.mp4       # Upscaled 1080p looping hero video (celebration/portal trimmed)
    └── src/
        ├── index.css            # Tailwind v4 tokens & dark studio theme (#050608)
        ├── data/content.ts      # All 23 domains, FAQ, How It Works, placeholders
        ├── utils/
        │   └── reviewModeration.ts  # Client-side profanity/spam/false-claim filter
        └── components/
            ├── Navbar.tsx           # Transparent floating navbar over hero video
            ├── ParticleLogo.tsx     # 3-diamond mark + crisp BLUE ORIGIN wordmark
            ├── HeroStory.tsx        # Full-screen (100vw x 100dvh) auto-looping 1080p video hero
            ├── ParticleQuote.tsx    # Interactive hover/touch particle dust quote (sr-only accessible)
            ├── FeatureCards.tsx     # Project-first, 23 Domains, and Auto-Moderated Reviews cards
            ├── ReviewSection.tsx    # Dynamic review feed + Write a Review form + Moderation Log
            ├── LowerPage.tsx        # How It Works, searchable 23 domains, FAQ, CTA, Footer
            └── Modals.tsx           # Accessible Apply, Get Started, Learn More, Stories modals
```

---

## Prerequisites

- **Python 3.11+** (tested locally on Python `3.14.2`)
- **Node.js 20+** and **npm 10+** (tested locally on Node `v24.18.0`)
- **Git**

---

## 1. Run the Backend (Django)

### Step 1 — Create `.env` (never commit this file)
Copy `.env.example` to `.env` in the repository root and set a strong secret key:

```powershell
Copy-Item .env.example .env
```

Generate a random `DJANGO_SECRET_KEY`:
```powershell
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

For local development inside `.env`:
```env
DJANGO_SECRET_KEY=<paste-generated-key>
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
SITE_BASE_URL=http://127.0.0.1:8000
CSRF_TRUSTED_ORIGINS=http://127.0.0.1:8000,http://localhost:8000
ADMIN_INITIAL_PASSWORD=<choose-a-strong-local-password>
```

### Step 2 — Run (Option A: One-Click on Windows)
Double-click **`run_blue_origin.bat`**. It automatically creates/activates `venv`, runs `manage.py check`, applies migrations, collects static files, and starts the server at `http://127.0.0.1:8000/`.

### Step 2 — Run (Option B: Manual PowerShell)
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py check
python manage.py migrate --noinput
python seed_full_database.py    # First-time setup only (requires ADMIN_INITIAL_PASSWORD in .env)
python manage.py collectstatic --noinput
python manage.py runserver 127.0.0.1:8000
```

### macOS / Linux
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate --noinput
python seed_full_database.py
python manage.py runserver 127.0.0.1:8000
```

---

## 2. Run the Frontend (`launchpad/`)

Open a second terminal:

```powershell
cd launchpad
npm install
npm run dev          # Starts Vite at http://127.0.0.1:5173/
```

To type-check and create a production build:
```powershell
cd launchpad
npm run build        # Runs tsc -b && vite build -> dist/
npm run preview      # Preview production bundle locally
```

---

## Backend API Endpoints (Added & Active)

| Method | Endpoint | Access | Description |
| --- | --- | --- | --- |
| `GET` | `/api/domains/` | Public | Returns all **23 active domains** (`id`, `name`, `slug`, `description`). |
| `GET` | `/api/reviews/` | Public | Returns approved student reviews, count, and average rating (no IPs exposed). |
| `POST` | `/api/reviews/submit/` | Public (rate-limited: `5 / 10 min` per IP) | Runs server-side auto-moderation (`moderate_student_review`). Blocks profanity, spam URLs, misleading claims, and gibberish (`400`) and logs them; publishes clean reviews (`201`). |
| `GET` | `/api/reviews/moderation-log/` | **Admin only** (`403` otherwise) | Returns the latest 50 automatically blocked/flagged review attempts. |
| `POST` | `/api/leads/apply/` | Public | Internship application lead submission endpoint. |

---

## Testing & Verification Commands

Run inside the activated Python `venv`:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python test_all_pages.py            # Verifies all public, disabled-exam (404), and /thuu/ admin routes
python test_security_hardening.py   # Runs all 10 security regression checks
```

> During `test_security_hardening.py`, the `DisallowedHost: Invalid HTTP_HOST header: 'evil-phisher.com'` error log is **expected** — it verifies forged `Host` headers are rejected with HTTP `400`.

---

## Security Built In

- **Secrets isolated in `.env`:** Verified excluded by `.gitignore`. `settings.py` refuses to start with `DEBUG=False` if `DJANGO_SECRET_KEY` is missing or weak.
- **No hardcoded admin password:** `seed_full_database.py` reads strictly from `ADMIN_INITIAL_PASSWORD` in `.env` and will not overwrite an existing admin password when unset.
- **IDOR protection:** Public checkout, offer, and receipt URLs use unguessable tokens (`enrollment_token`, `offer_token`, `token`) rather than sequential numeric IDs.
- **Admin access control:** `/thuu/` requires staff auth; `/thuu/database/`, `/thuu/settings/`, and `/django-admin/` require superuser access plus a **6-digit PIN gate** with brute-force lockouts (`429`) and auto-lock on navigation.
- **Injection & upload safety:** Parameterized Django ORM queries, `json_script` XSS escaping, CSV/Sheets formula sanitization, raster-only image uploads (blocks SVG/HTML XSS), Razorpay amount/signature verification, CSP, `X-Frame-Options: DENY`, and `nosniff`.

---

## Make This Repo Private & Collaborate With Your Team

GitHub repository settings cannot be changed from local Git commands — do these 2 quick steps in your browser:

### 1. Make the Repo Private
1. Open **`https://github.com/shaikbaji18/BLUE-ORIGIN`**
2. Click **Settings** (top tab) → scroll to **Danger Zone** at the bottom.
3. Click **Change repository visibility** → select **Change to private**.
4. Type `shaikbaji18/BLUE-ORIGIN` to confirm.

### 2. Invite Your Teammates
1. Still in **Settings**, click **Collaborators** (left sidebar under *Access*).
2. Click **Add people** and enter each teammate's GitHub username or email.
3. Once they accept the email invite, they can clone the private repo:
   ```bash
   git clone https://github.com/shaikbaji18/BLUE-ORIGIN.git
   ```

### 3. Safe Team Workflow Rules
- **Never commit** `.env`, `db.sqlite3`, `venv/`, `media/`, `launchpad/node_modules/`, or `launchpad/dist/`. Share dev credentials privately (not via Git).
- **Use feature branches** so teammates don't overwrite each other's work:
  ```bash
  git checkout -b feat/your-feature-name
  # edit & test
  git add .
  git commit -m "feat: clear description"
  git push -u origin feat/your-feature-name
  ```
  Then open a **Pull Request** on GitHub to review and merge into `main`.

---

## Production Deployment Checklist

Before sharing a live URL for day-to-day verification:
- Set `DJANGO_DEBUG=False` in server environment variables.
- Set a strong unique `DJANGO_SECRET_KEY`, exact `DJANGO_ALLOWED_HOSTS`, `SITE_BASE_URL`, and `CSRF_TRUSTED_ORIGINS`.
- Configure PostgreSQL (`PG_DB_HOST`, `PG_DB_NAME`, `PG_DB_USER`, `PG_DB_PASSWORD`, `PG_DB_PORT`) for multi-user production traffic.
- Fill in real SMTP / Resend / Brevo, Razorpay, and Google Sheets keys **only** in the hosting platform's environment variables.
- Run `python manage.py check --deploy` on the server (with `DEBUG=False`, all 5 SSL/cookie/HSTS warnings resolve automatically).
- Verify your live admin dashboard at `https://<your-domain>/thuu/`.
