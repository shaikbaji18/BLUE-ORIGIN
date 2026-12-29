"""
Shared Enterprise Security Helpers for KORLANCE Platform.
Provides:
- Cache-backed rate limiting / brute-force protection
- Safe base URL & redirect validation (anti Host-poisoning & anti open-redirect)
- Spreadsheet / Google Sheets formula-injection neutralization
- File upload size, extension, and image verification
- Client IP extraction
"""

import ipaddress
import os
from io import BytesIO
from urllib.parse import urlparse

from django.conf import settings
from django.core.cache import cache
from django.utils.http import url_has_allowed_host_and_scheme

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None

DANGEROUS_FORMULA_PREFIXES = ('=', '+', '-', '@', '\t', '\r')
ALLOWED_IMAGE_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.webp'}
ALLOWED_SPREADSHEET_EXTENSIONS = {'.xlsx', '.xlsm', '.xls', '.csv', '.tsv'}


def get_private_exports_dir():
    """Return a non-public export directory outside MEDIA_ROOT for temporary report attachments."""
    export_dir = os.path.join(settings.BASE_DIR, 'private_exports')
    os.makedirs(export_dir, exist_ok=True)
    return export_dir


def sanitize_spreadsheet_cell(value):
    """
    Neutralize CSV / Excel / Google Sheets formula injection by prefixing cells
    whose trimmed string begins with =, +, -, @, tab, or carriage return.
    Numeric types are returned untouched so Excel calculations/formatting still work cleanly.
    """
    if value is None or isinstance(value, (int, float, bool)):
        return value
    text = str(value)
    if not text:
        return text
    stripped = text.lstrip(' ')
    if stripped and stripped[0] in DANGEROUS_FORMULA_PREFIXES:
        return "'" + text
    if text[0] in DANGEROUS_FORMULA_PREFIXES:
        return "'" + text
    return text


def build_safe_base_url(request=None):
    """
    Build canonical application base URL without trusting spoofed external Host headers.
    Prefers explicit SITE_BASE_URL when configured.
    """
    configured = (os.environ.get('SITE_BASE_URL') or '').strip().rstrip('/')
    if configured:
        return configured

    if request is None:
        return ''

    host = (request.get_host() or '').strip()
    hostname = host.split(':')[0].lower()
    allowed = {h.lower() for h in getattr(settings, 'ALLOWED_HOSTS', []) if h and h != '*'}
    if hostname in allowed or hostname in ('localhost', '127.0.0.1', 'testserver'):
        return request.build_absolute_uri('/').rstrip('/')

    return 'https://korlance.pythonanywhere.com'


def safe_redirect_target(request, candidate_url, fallback):
    """Return candidate_url only if it resolves to the same origin; otherwise return fallback."""
    if candidate_url and url_has_allowed_host_and_scheme(
        candidate_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return candidate_url
    return fallback


def extract_client_ip(request):
    """Extract a validated client IP without blindly storing arbitrary header strings."""
    raw_candidates = []
    remote_addr = (request.META.get('REMOTE_ADDR') or '').strip()
    xff = (request.META.get('HTTP_X_FORWARDED_FOR') or '').strip()

    # Only inspect X-Forwarded-For when connecting through a local/loopback reverse proxy
    if xff and remote_addr in ('127.0.0.1', '::1', ''):
        raw_candidates.append(xff.split(',')[0].strip())
    if remote_addr:
        raw_candidates.append(remote_addr)

    for candidate in raw_candidates:
        try:
            ipaddress.ip_address(candidate)
            return candidate
        except ValueError:
            continue
    return None


def _rate_key(scope, identifier):
    clean_id = ''.join(ch if ch.isalnum() or ch in '._-:' else '_' for ch in str(identifier or 'anon'))[:80]
    return f"korlance_rl:{scope}:{clean_id}"


def is_rate_limited(scope, identifier, limit=5):
    """Check whether identifier has reached the maximum failure/request threshold."""
    count = cache.get(_rate_key(scope, identifier), 0)
    return int(count) >= int(limit)


def record_rate_hit(scope, identifier, window_seconds=300):
    """Increment hit counter inside cache window and return updated count."""
    key = _rate_key(scope, identifier)
    current = cache.get(key)
    if current is None:
        cache.set(key, 1, timeout=window_seconds)
        return 1
    try:
        return cache.incr(key)
    except Exception:
        new_val = int(current) + 1
        cache.set(key, new_val, timeout=window_seconds)
        return new_val


def reset_rate_limit(scope, identifier):
    """Reset counter after successful authentication / verification."""
    cache.delete(_rate_key(scope, identifier))


def validate_uploaded_spreadsheet(uploaded_file, max_bytes=5 * 1024 * 1024):
    """Validate uploaded Excel/CSV size and filename extension."""
    if not uploaded_file:
        return False, "No file uploaded."
    if getattr(uploaded_file, 'size', 0) > max_bytes:
        return False, f"File exceeds maximum allowed size ({max_bytes // (1024 * 1024)} MB)."

    name = (getattr(uploaded_file, 'name', '') or '').strip().lower()
    _, ext = os.path.splitext(name)
    if ext not in ALLOWED_SPREADSHEET_EXTENSIONS:
        return False, "Unsupported spreadsheet format. Allowed formats: .xlsx, .xls, .csv, .tsv."

    if ext in ('.xlsx', '.xlsm'):
        pos = uploaded_file.tell() if hasattr(uploaded_file, 'tell') else 0
        header = uploaded_file.read(4)
        if hasattr(uploaded_file, 'seek'):
            uploaded_file.seek(pos)
        if header != b'PK\x03\x04':
            return False, "Uploaded .xlsx file has an invalid binary signature."
    return True, ""


def validate_uploaded_partner_image(uploaded_file, max_bytes=2 * 1024 * 1024):
    """
    Strictly validate uploaded partner logos:
    - Raster image extensions only (.png, .jpg, .jpeg, .webp) — blocks SVG/HTML XSS payloads
    - <= 2 MB size cap
    - Pillow signature & decode verification
    """
    if not uploaded_file:
        return False, "No image file provided."
    if getattr(uploaded_file, 'size', 0) > max_bytes:
        return False, f"Logo image exceeds maximum size ({max_bytes // (1024 * 1024)} MB)."

    name = (getattr(uploaded_file, 'name', '') or '').strip().lower()
    _, ext = os.path.splitext(name)
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        return False, "Logo must be a valid PNG, JPG, JPEG, or WEBP image (SVG/HTML uploads are disabled)."

    if Image is not None:
        try:
            pos = uploaded_file.tell() if hasattr(uploaded_file, 'tell') else 0
            raw = uploaded_file.read()
            if hasattr(uploaded_file, 'seek'):
                uploaded_file.seek(pos)
            img = Image.open(BytesIO(raw))
            img.verify()
        except Exception:
            return False, "Uploaded file is not a valid image."
    return True, ""


def validate_and_optimize_payment_screenshot(uploaded_file, prefix='upi', max_bytes=5 * 1024 * 1024):
    """
    Strictly validate and re-encode an uploaded UPI payment screenshot:
    - Raster image extensions only (.png, .jpg, .jpeg, .webp)
    - <= 5 MB upload cap
    - Pillow verify + EXIF orientation fix + resize to <=1400px & save as clean JPEG (~120-250KB)
      with unguessable random filename (strips any embedded metadata/payloads).
    Returns `(ok: bool, content_file_or_none, error_message: str)`.
    """
    import secrets
    from django.core.files.base import ContentFile

    if not uploaded_file:
        return False, None, "Please select a payment screenshot image."
    if getattr(uploaded_file, 'size', 0) > max_bytes:
        return False, None, f"Screenshot exceeds maximum size ({max_bytes // (1024 * 1024)} MB)."

    name = (getattr(uploaded_file, 'name', '') or '').strip().lower()
    _, ext = os.path.splitext(name)
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        return False, None, "Screenshot must be PNG, JPG, JPEG, or WEBP image."

    if Image is None:
        raw = uploaded_file.read()
        clean_name = f"{prefix}_{secrets.token_urlsafe(12)}{ext}"
        return True, ContentFile(raw, name=clean_name), ""

    try:
        from PIL import ImageOps

        pos = uploaded_file.tell() if hasattr(uploaded_file, 'tell') else 0
        raw = uploaded_file.read()
        if hasattr(uploaded_file, 'seek'):
            uploaded_file.seek(pos)

        probe = Image.open(BytesIO(raw))
        probe.verify()

        img = Image.open(BytesIO(raw))
        img = ImageOps.exif_transpose(img)
        if img.mode not in ('RGB', 'L'):
            bg = Image.new('RGB', img.size, (255, 255, 255))
            if 'A' in img.getbands():
                bg.paste(img, mask=img.split()[-1])
                img = bg
            else:
                img = img.convert('RGB')
        elif img.mode == 'L':
            img = img.convert('RGB')

        img.thumbnail((1400, 1400), Image.Resampling.LANCZOS)
        out = BytesIO()
        img.save(out, format='JPEG', quality=82, optimize=True)
        clean_name = f"{prefix}_{secrets.token_urlsafe(12)}.jpg"
        return True, ContentFile(out.getvalue(), name=clean_name), ""
    except Exception:
        return False, None, "Uploaded screenshot is not a valid image file."


def is_sensitive_setting_key(key_name):
    """Identify setting keys storing passwords, API secrets, tokens, PIN hashes, or credentials."""
    upper = (key_name or '').upper()
    return any(
        tok in upper
        for tok in ('PASSWORD', 'SECRET', 'API_KEY', 'TOKEN', 'WEBHOOK', 'PRIVATE_KEY', 'CREDENTIALS', 'PIN_HASH')
    )


_REVIEW_PROFANITY_TERMS = (
    'fuck', 'fucking', 'fucker', 'shit', 'bullshit', 'bitch', 'asshole', 'bastard',
    'dick', 'pussy', 'slut', 'whore', 'cunt', 'idiot', 'moron', 'stupid', 'scammer',
    'madarchod', 'behenchod', 'bhenchod', 'chutiya', 'gaandu', 'harami', 'kutta',
    'saala', 'randi', 'bhosdike', 'lodu',
)

_REVIEW_FALSE_CLAIM_PATTERNS = (
    r'\b100%\s*free\s*money\b',
    r'\bearn\s*\$?\d{4,}\s*(a\s*day|daily|per\s*day)\b',
    r'\bguaranteed\s+crores?\b',
    r'\bfake\s+certificate\s+for\s+sale\b',
    r'\bbuy\s+reviews?\b',
    r'\bclick\s+here\s+to\s+win\b',
    r'\bcrypto\s+giveaway\b',
    r'\btelegram\.me|t\.me/|bit\.ly/|tinyurl\.com',
)


def moderate_student_review(name, quote):
    """
    Server-side automatic review moderation filter.
    Returns `(allowed: bool, severity: str, reason: str, flagged_terms: list[str])`.
    """
    import re

    clean_name = (name or '').strip()
    clean_quote = (quote or '').strip()
    combined = f"{clean_name} {clean_quote}".strip()
    normalized = (
        combined.lower()
        .replace('@', 'a')
        .replace('4', 'a')
        .replace('1', 'i')
        .replace('!', 'i')
        .replace('|', 'i')
        .replace('0', 'o')
        .replace('3', 'e')
        .replace('$', 's')
        .replace('5', 's')
    )
    normalized = re.sub(r'[*_\-.]+', '', normalized)

    matched = []
    for term in _REVIEW_PROFANITY_TERMS:
        pat = re.compile(rf'\b{re.escape(term)}\b', re.IGNORECASE)
        if pat.search(combined) or pat.search(normalized):
            matched.append(term)
    if matched:
        return False, 'profanity', 'Automatically removed: contains abusive or inappropriate language.', matched

    for raw_pat in _REVIEW_FALSE_CLAIM_PATTERNS:
        m = re.search(raw_pat, combined, re.IGNORECASE)
        if m:
            return False, 'false-claim', 'Automatically removed: contains suspicious links or misleading claims.', [m.group(0)]

    if re.search(r'https?://\S+', clean_quote, re.IGNORECASE):
        return False, 'spam', 'Automatically removed: external links are not allowed in reviews.', ['URL']

    if len(clean_name) < 2:
        return False, 'quality', 'Please enter a valid name (at least 2 characters).', []

    if len(clean_quote) < 10:
        return False, 'quality', 'Review is too short. Please share at least 10 characters of feedback.', []

    if len(clean_quote) > 1200:
        return False, 'quality', 'Review is too long (maximum 1200 characters).', []

    if re.search(r'(.)\1{5,}', clean_quote):
        return False, 'spam', 'Automatically removed: repeated-character gibberish detected.', ['repeated-chars']

    return True, '', '', []
