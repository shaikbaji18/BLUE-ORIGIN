"""
Enterprise Email Automation Service for BLUE ORIGIN PRIVATE LIMITED
Handles:
- Branded HTML Examination Invitation Emails
- Automatic Examination Completion Emails
- Consolidated Admin Results Report with Excel Attachment
- Full Delivery Logging, SMTP Diagnostics and Error Recovery
"""

import os
import re
import time
from datetime import datetime, date, timedelta
from email.mime.image import MIMEImage
from email.utils import make_msgid
from concurrent.futures import ThreadPoolExecutor, as_completed
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.core.mail import EmailMultiAlternatives
from django.core.mail.backends.smtp import EmailBackend
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.utils import timezone
from core.models import SystemSetting
from email_service.models import EmailDeliveryLog

_LOGO_CACHE = None  # Cached tuple: (bytes_data, filename)

COMMON_DOMAIN_TYPOS = {
    'gamil.com': 'gmail.com',
    'gmial.com': 'gmail.com',
    'gmal.com': 'gmail.com',
    'gmaill.com': 'gmail.com',
    'gnail.com': 'gmail.com',
    'gamil.co': 'gmail.com',
    'gmail.con': 'gmail.com',
    'gmail.co': 'gmail.com',
    'gmail.cm': 'gmail.com',
    'gmail.om': 'gmail.com',
    'gmai.com': 'gmail.com',
    'yaho.com': 'yahoo.com',
    'yahooo.com': 'yahoo.com',
    'yahoo.con': 'yahoo.com',
    'yhoo.com': 'yahoo.com',
    'outlok.com': 'outlook.com',
    'outllok.com': 'outlook.com',
    'outlook.con': 'outlook.com',
    'hotmal.com': 'hotmail.com',
    'hotmial.com': 'hotmail.com',
    'hotmail.con': 'hotmail.com',
    'icloud.con': 'icloud.com',
    'protonmal.com': 'protonmail.com',
}

_WRONG_EMAIL_PATTERNS = (
    '550', '551', '553', '554', '5.1.1', '5.1.2', '5.1.3', '5.1.0',
    'user unknown', 'no such user', 'does not exist', 'unknown user',
    'recipient address rejected', 'address rejected', 'invalid address',
    'invalid email', 'invalid recipient', 'mailbox unavailable', 'mailbox not found',
    'smtprecipientsrefused', 'wrong email', 'undeliverable', 'bounce',
)


def validate_recipient_email(email_addr):
    """
    Fast pre-flight validation of recipient email address syntax & common domain typos.
    Returns (is_valid, error_message).
    """
    email_str = (email_addr or '').strip()
    if not email_str:
        return False, "Wrong Email Address: Candidate email address is blank."
    if any(ch.isspace() for ch in email_str) or '..' in email_str:
        return False, f"Wrong Email Address: Invalid email format ('{email_str}')."
    try:
        validate_email(email_str)
    except ValidationError:
        return False, f"Wrong Email Address: Invalid email format ('{email_str}')."

    domain_part = email_str.split('@')[-1].lower()
    if '.' not in domain_part or len(domain_part.split('.')[-1]) < 2:
        return False, f"Wrong Email Address: Invalid domain in '{email_str}'."
    if domain_part in COMMON_DOMAIN_TYPOS:
        suggested = COMMON_DOMAIN_TYPOS[domain_part]
        return False, f"Wrong Email Address: Domain typo '@{domain_part}' (did you mean '@{suggested}'?)."
    return True, None


def classify_email_error(raw_msg):
    """
    Tags recipient/bounce/syntax errors consistently with 'Wrong Email Address: ...'
    so admin UI can surface a dedicated Wrong Email Address badge.
    """
    msg = str(raw_msg or '').strip()
    if not msg:
        return "Email delivery failed."
    if msg.startswith("Wrong Email Address:"):
        return msg
    lowered = msg.lower()
    if any(pat in lowered for pat in _WRONG_EMAIL_PATTERNS):
        return f"Wrong Email Address: {msg}"
    return msg


def format_email_error(e):
    msg = str(e)
    lowered = msg.lower()
    if any(k in lowered for k in ['535', '5.7.8', 'badcredentials', 'username and password not accepted', 'authentication failed']):
        return (
            "SMTP Authentication Failed (535): Google/SMTP rejected the password. "
            "If you recently changed your Gmail password, Google automatically revokes old App Passwords — "
            "generate a new 16-character App Password at myaccount.google.com/apppasswords and save it in System & SMTP Settings."
        )
    if 'connection unexpectedly closed' in lowered or 'smtpserverdisconnected' in lowered:
        return (
            "Connection unexpectedly closed by mail server during SMTP auth/send. "
            "On Gmail (blueoriginhr@gmail.com), verify your Google security alerts ('Critical security alert / Was this you?') "
            "and save a newly generated 16-character Google App Password in System & SMTP Settings."
        )
    if any(k in lowered for k in ['timed out', 'timeout', '110', '111', 'connection refused', 'getaddrinfo']):
        msg += " (Notice: Render Free tier blocks outbound SMTP ports 587/465. Upgrade Render instance or configure an HTTPS email API)."
    return classify_email_error(msg)


def _get_cached_logo():
    """Loads KORLANCE logo bytes once into memory to eliminate repeated disk reads during batch dispatches."""
    global _LOGO_CACHE
    if _LOGO_CACHE is not None:
        return _LOGO_CACHE
    for fname in ('korlance_logo.png', 'korlance_logo.jpg'):
        logo_path = os.path.join(settings.BASE_DIR, 'static', 'images', fname)
        if os.path.exists(logo_path):
            try:
                with open(logo_path, 'rb') as f:
                    _LOGO_CACHE = (f.read(), fname)
                return _LOGO_CACHE
            except Exception:
                pass
    return None


def _html_to_clean_text(raw_html):
    """Strip <style>, <script>, HTML comments, and tags cleanly so CSS never leaks into plain-text emails."""
    cleaned = re.sub(r'<(style|script)\b[^>]*>.*?</\1>', ' ', raw_html or '', flags=re.IGNORECASE | re.DOTALL)
    cleaned = re.sub(r'<!--.*?-->', ' ', cleaned, flags=re.DOTALL)
    text = strip_tags(cleaned)
    return re.sub(r'[ \t\r\f\v]+', ' ', re.sub(r'\n\s*\n+', '\n\n', text)).strip()


def attach_inline_logo(msg):
    """
    Attaches KORLANCE corporate logo inline as cid:korlance_logo from memory cache.
    Guarantees 100% reliable rendering in all email clients without external network requests.
    """
    logo_data = _get_cached_logo()
    if logo_data:
        try:
            img_bytes, fname = logo_data
            img = MIMEImage(img_bytes)
            img.add_header('Content-ID', '<korlance_logo>')
            img.add_header('Content-Disposition', 'inline', filename=fname)
            msg.attach(img)
        except Exception:
            pass

def _get_primary_sender_email():
    """Return the active primary sending email configured in Admin SMTP Settings."""
    return (
        SystemSetting.get_value('SMTP_USER', '').strip().strip('"\'')
        or os.environ.get('EMAIL_HOST_USER', 'blueoriginhr@gmail.com').strip().strip('"\'')
        or 'blueoriginhr@gmail.com'
    )


def _get_primary_from_email():
    """
    Build a DMARC/Gmail-aligned recruitment sender header (`BLUE ORIGIN Recruitment <primary_email>`)
    ensuring the display email always matches the authenticated SMTP_USER.
    """
    sender_email = _get_primary_sender_email()
    raw_from = (
        SystemSetting.get_value('DEFAULT_FROM_EMAIL', '').strip()
        or os.environ.get('DEFAULT_FROM_EMAIL', f'BLUE ORIGIN Recruitment <{sender_email}>').strip()
    )
    display_name = 'BLUE ORIGIN Recruitment'
    if '<' in raw_from:
        cand = raw_from.split('<', 1)[0].strip().strip('"\'')
        if cand:
            display_name = cand
    return f"{display_name} <{sender_email}>"


def get_dynamic_email_backend(custom_host=None, custom_port=None, custom_user=None, custom_password=None, custom_use_tls=None):
    """
    Returns an SMTP EmailBackend configured from parameters, SystemSettings, or environment.
    Returns (backend, error_message).
    """
    host = (custom_host or SystemSetting.get_value('SMTP_HOST', os.environ.get('EMAIL_HOST', 'smtp.gmail.com'))).strip().strip('"\'')
    port_val = custom_port or SystemSetting.get_value('SMTP_PORT', os.environ.get('EMAIL_PORT', 587))
    try:
        port = int(str(port_val).strip().strip('"\''))
    except (ValueError, TypeError):
        port = 587

    user = (custom_user or SystemSetting.get_value('SMTP_USER', os.environ.get('EMAIL_HOST_USER', 'blueoriginhr@gmail.com'))).strip().strip('"\'')
    password = custom_password or SystemSetting.get_value('SMTP_PASSWORD', os.environ.get('EMAIL_HOST_PASSWORD', ''))
    if not password:
        password = os.environ.get('EMAIL_HOST_PASSWORD', '')
    if password:
        password = str(password).strip().strip('"\'')
    
    if custom_use_tls is not None:
        use_tls = custom_use_tls
    else:
        tls_val = str(SystemSetting.get_value('SMTP_USE_TLS', os.environ.get('EMAIL_USE_TLS', 'True'))).strip().strip('"\'')
        use_tls = tls_val.lower() == 'true'

    if not user:
        return None, "SMTP User account is not configured. Please specify your email address."

    if not password:
        return None, (
            f"SMTP Password / App Password is not configured for {user}."
        )

    use_ssl = (port == 465)
    try:
        backend = EmailBackend(
            host=host,
            port=port,
            username=user,
            password=password,
            use_tls=False if use_ssl else use_tls,
            use_ssl=use_ssl,
            fail_silently=False,
            timeout=12
        )
        return backend, None
    except Exception as e:
        return None, str(e)


def _is_permanent_recipient_error(err_text):
    return str(err_text or '').strip().startswith("Wrong Email Address:")


def _is_transient_smtp_error(err_text):
    lowered = str(err_text or '').lower()
    return any(
        k in lowered
        for k in (
            '421', '450', '451', '454',
            'timed out', 'timeout', 'disconnected',
            'connection unexpectedly closed',
            'connection reset', 'broken pipe', 'please run connect',
            'eof', 'ssl', 'temporary', 'try again', '10054', '10053',
        )
    )


def _post_with_retry(sess, url, headers, payload, timeout=(5, 10)):
    """HTTP POST with 1 quick transient retry for 429/5xx/timeouts."""
    last_exc = None
    for attempt in range(2):
        try:
            resp = sess.post(url, headers=headers, json=payload, timeout=timeout)
            if resp.status_code in (429, 500, 502, 503, 504) and attempt == 0:
                time.sleep(0.3)
                continue
            return resp, None
        except Exception as exc:
            last_exc = exc
            if attempt == 0:
                time.sleep(0.25)
                continue
            return None, exc
    return None, last_exc


def dispatch_email_message(
    subject,
    html_content,
    text_content,
    recipient_email,
    recipient_name='',
    from_email=None,
    attachment_path=None,
    attachment_bytes=None,
    attachment_filename=None,
    attachment_mime='application/pdf',
    inline_logo=True,
    smtp_connection=None,
    http_session=None,
):
    """
    Enterprise Multi-Channel Email Dispatcher with automatic channel fallback & retries:
    1. Pre-validates recipient email format & common domain typos in <0.1ms.
    2. Tries Resend HTTPS REST API (if RESEND_API_KEY configured) with transient retry.
    3. Automatically falls back to Brevo HTTPS REST API (if BREVO_API_KEY configured).
    4. Automatically falls back to keep-alive SMTP (with transient stale-connection recovery).
    """
    resend_key = (os.environ.get('RESEND_API_KEY', '').strip() or SystemSetting.get_value('RESEND_API_KEY', '').strip()).strip('"\'')
    brevo_key = (os.environ.get('BREVO_API_KEY', '').strip() or SystemSetting.get_value('BREVO_API_KEY', '').strip()).strip('"\'')
    sender_user = _get_primary_sender_email()
    sender_name = "BLUE ORIGIN Recruitment"
    recipients_list = [recipient_email] if isinstance(recipient_email, str) else list(recipient_email)

    if len(recipients_list) == 1:
        is_valid, val_err = validate_recipient_email(recipients_list[0])
        if not is_valid:
            return False, val_err

    channel_errors = []

    # 1. Resend HTTPS REST API (Port 443)
    if resend_key:
        try:
            import requests, base64
            sess = http_session or requests
            url = 'https://api.resend.com/emails'
            headers = {
                'Authorization': f'Bearer {resend_key}',
                'Content-Type': 'application/json'
            }
            resend_sender = os.environ.get('RESEND_FROM_EMAIL', 'BLUE ORIGIN Recruitment <onboarding@resend.dev>')
            payload = {
                'from': resend_sender,
                'to': recipients_list,
                'subject': subject,
                'html': html_content,
            }
            if text_content:
                payload['text'] = text_content
            if attachment_bytes and attachment_filename:
                b64 = base64.b64encode(attachment_bytes).decode('utf-8')
                payload['attachments'] = [{'filename': attachment_filename, 'content': b64}]
            elif attachment_path and os.path.exists(attachment_path):
                filename = os.path.basename(attachment_path)
                with open(attachment_path, 'rb') as f:
                    b64 = base64.b64encode(f.read()).decode('utf-8')
                payload['attachments'] = [{'filename': filename, 'content': b64}]

            resp, req_exc = _post_with_retry(sess, url, headers, payload, timeout=(5, 10))
            if resp is not None and resp.status_code in (200, 201):
                return True, "Email dispatched successfully via Resend HTTPS API."
            err_msg = (
                classify_email_error(f"Resend API request failed: {req_exc}")
                if req_exc is not None
                else classify_email_error(f"Resend API error ({resp.status_code}): {resp.text}")
            )
            if _is_permanent_recipient_error(err_msg):
                return False, err_msg
            channel_errors.append(err_msg)
        except Exception as e:
            err_msg = classify_email_error(f"Resend API request failed: {str(e)}")
            if _is_permanent_recipient_error(err_msg):
                return False, err_msg
            channel_errors.append(err_msg)

    # 2. Brevo HTTPS REST API (Port 443)
    if brevo_key:
        if brevo_key.startswith('xsmtpsib-'):
            channel_errors.append(
                "BREVO_API_KEY starts with 'xsmtpsib-' (SMTP key, not REST 'xkeysib-' API key); falling back to SMTP."
            )
        else:
            if not brevo_key.startswith('xkeysib-'):
                brevo_key = f"xkeysib-{brevo_key}"

            try:
                import requests, base64
                sess = http_session or requests
                url = 'https://api.brevo.com/v3/smtp/email'
                headers = {
                    'accept': 'application/json',
                    'api-key': brevo_key,
                    'content-type': 'application/json'
                }
                clean_from_email = sender_user
                if from_email and '<' in from_email:
                    clean_from_email = from_email.split('<')[-1].replace('>', '').strip()
                elif from_email:
                    clean_from_email = from_email.strip()
                clean_from_email = clean_from_email.strip('"\'')

                brevo_sender = (os.environ.get('BREVO_SENDER_EMAIL', '').strip() or clean_from_email).strip('"\'')

                payload = {
                    'sender': {'name': sender_name, 'email': brevo_sender},
                    'to': [{'email': r, 'name': recipient_name or r} for r in recipients_list],
                    'subject': subject,
                    'htmlContent': html_content,
                }
                if text_content:
                    payload['textContent'] = text_content

                if attachment_bytes and attachment_filename:
                    b64 = base64.b64encode(attachment_bytes).decode('utf-8')
                    payload['attachment'] = [{'content': b64, 'name': attachment_filename}]
                elif attachment_path and os.path.exists(attachment_path):
                    with open(attachment_path, 'rb') as f:
                        b64 = base64.b64encode(f.read()).decode('utf-8')
                    payload['attachment'] = [{'content': b64, 'name': os.path.basename(attachment_path)}]

                resp, req_exc = _post_with_retry(sess, url, headers, payload, timeout=(5, 10))
                if resp is not None and resp.status_code in (200, 201):
                    return True, "Email dispatched successfully via Brevo HTTPS API."
                err_msg = (
                    classify_email_error(f"Brevo API request failed: {req_exc}")
                    if req_exc is not None
                    else classify_email_error(f"Brevo API error ({resp.status_code}): {resp.text}")
                )
                if _is_permanent_recipient_error(err_msg):
                    return False, err_msg
                channel_errors.append(err_msg)
            except Exception as e:
                err_msg = classify_email_error(f"Brevo API request failed: {str(e)}")
                if _is_permanent_recipient_error(err_msg):
                    return False, err_msg
                channel_errors.append(err_msg)

    # 3. Standard SMTP Dispatch (fallback or primary, reusing open smtp_connection when provided)
    owns_connection = smtp_connection is None
    backend = smtp_connection
    if backend is None:
        backend, err = get_dynamic_email_backend()
        if err:
            if channel_errors:
                return False, " | ".join(channel_errors + [err])
            return False, err

    try:
        # Ensure From address matches the authenticated SMTP user to avoid Gmail/DMARC spam flags
        clean_from = _get_primary_from_email() if not from_email else from_email
        if sender_user and '@' in sender_user and sender_user.lower() not in clean_from.lower():
            display_part = clean_from.split('<')[0].strip() if '<' in clean_from else sender_name
            clean_from = f"{display_part or sender_name} <{sender_user}>"

        # Clean plain-text part (strip leaked <style> CSS from strip_tags callers)
        if text_content and '{' in text_content and ('font-family' in text_content or 'margin:' in text_content or 'padding:' in text_content):
            clean_text = _html_to_clean_text(html_content)
        else:
            clean_text = text_content or _html_to_clean_text(html_content)

        sender_domain = sender_user.split('@', 1)[-1].strip().lower() if '@' in sender_user else ''
        msg_headers = {'Message-ID': make_msgid(domain=sender_domain)} if sender_domain else {}

        has_file_attachment = bool((attachment_bytes and attachment_filename) or (attachment_path and os.path.exists(attachment_path)))
        msg = EmailMultiAlternatives(
            subject=subject,
            body=clean_text,
            from_email=clean_from,
            to=recipients_list,
            reply_to=[clean_from],
            headers=msg_headers,
            connection=backend
        )
        msg.attach_alternative(html_content, "text/html")
        if inline_logo:
            if not has_file_attachment:
                msg.mixed_subtype = 'related'
            attach_inline_logo(msg)

        if attachment_bytes and attachment_filename:
            msg.attach(attachment_filename, attachment_bytes, attachment_mime)
        elif attachment_path and os.path.exists(attachment_path):
            filename = os.path.basename(attachment_path)
            with open(attachment_path, 'rb') as f:
                msg.attach(filename, f.read(), 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

        try:
            msg.send(fail_silently=False)
        except Exception as send_err:
            formatted = format_email_error(send_err)
            if _is_permanent_recipient_error(formatted):
                return False, formatted
            if _is_transient_smtp_error(str(send_err)):
                time.sleep(0.25)
                try:
                    if owns_connection:
                        try:
                            backend.close()
                        except Exception:
                            pass
                        fresh_backend, fresh_err = get_dynamic_email_backend()
                        if fresh_backend is not None:
                            backend = fresh_backend
                            msg.connection = backend
                        elif fresh_err:
                            return False, formatted
                    else:
                        try:
                            backend.close()
                        except Exception:
                            pass
                        backend.open()
                    msg.send(fail_silently=False)
                except Exception as retry_err:
                    return False, format_email_error(retry_err)
            else:
                return False, formatted
        return True, "Email dispatched successfully via SMTP."
    except Exception as e:
        return False, format_email_error(e)
    finally:
        if owns_connection and backend is not None:
            try:
                backend.close()
            except Exception:
                pass


def run_email_batch(items, worker_fn, max_workers=4):
    """
    High-speed batch email runner.
    Uses up to 6 pooled workers for HTTPS email APIs (Resend/Brevo), or caps SMTP workers at 2
    so Gmail/SMTP never throttles concurrent TLS+AUTH logins while reusing one keep-alive connection per worker.
    `worker_fn(item, smtp_connection=..., http_session=...)` -> returns `(obj, (success, msg))`.
    """
    items_list = list(items)
    if not items_list:
        return []

    resend_key = (os.environ.get('RESEND_API_KEY', '').strip() or SystemSetting.get_value('RESEND_API_KEY', '').strip()).strip('"\'')
    brevo_key = (os.environ.get('BREVO_API_KEY', '').strip() or SystemSetting.get_value('BREVO_API_KEY', '').strip()).strip('"\'')
    use_http_api = bool(resend_key or (brevo_key and not brevo_key.startswith('xsmtpsib-')))

    target_workers = min(max(max_workers, 6), 6) if use_http_api else min(max_workers, 2)
    n_workers = max(1, min(target_workers, len(items_list)))
    chunks = [items_list[i::n_workers] for i in range(n_workers)]

    def _run_chunk(chunk):
        smtp_conn = None
        http_sess = None
        results = []
        try:
            if use_http_api:
                import requests
                from requests.adapters import HTTPAdapter
                http_sess = requests.Session()
                adapter = HTTPAdapter(pool_connections=8, pool_maxsize=8)
                http_sess.mount('https://', adapter)
            else:
                backend, _ = get_dynamic_email_backend()
                if backend is not None:
                    try:
                        backend.open()
                        smtp_conn = backend
                    except Exception:
                        smtp_conn = backend

            for item in chunk:
                results.append(worker_fn(item, smtp_connection=smtp_conn, http_session=http_sess))
        finally:
            if smtp_conn is not None:
                try:
                    smtp_conn.close()
                except Exception:
                    pass
            if http_sess is not None:
                try:
                    http_sess.close()
                except Exception:
                    pass
        return results

    all_results = []
    if n_workers == 1:
        return _run_chunk(chunks[0])

    with ThreadPoolExecutor(max_workers=n_workers) as executor:
        futures = [executor.submit(_run_chunk, ch) for ch in chunks]
        for fut in as_completed(futures):
            all_results.extend(fut.result())
    return all_results


def test_smtp_connection(recipient_email, host=None, port=None, user=None, password=None, use_tls=None):
    """
    Sends an immediate verification email to verify SMTP gateway connectivity.
    """
    backend, err = get_dynamic_email_backend(
        custom_host=host,
        custom_port=port,
        custom_user=user,
        custom_password=password,
        custom_use_tls=use_tls
    )
    if err:
        return False, err

    sender_email = user or SystemSetting.get_value('SMTP_USER', os.environ.get('EMAIL_HOST_USER', 'blueoriginhr@gmail.com'))
    from_email = f"BLUE ORIGIN Recruitment <{sender_email}>"
    subject = "KORLANCE – SMTP Configuration Verification Test"
    content = (
        f"BLUE ORIGIN PRIVATE LIMITED – SMTP TEST\n\n"
        f"Congratulations!\n"
        f"Your Google SMTP Mail Gateway is successfully configured and active.\n\n"
        f"Configured SMTP Host: {host or 'smtp.gmail.com'}\n"
        f"Configured Sender: {sender_email}\n"
        f"Test Recipient: {recipient_email}\n"
        f"Timestamp: {timezone.now().strftime('%d %B %Y, %H:%M:%S UTC')}\n\n"
        f"Tagline: BUILD TODAY, LEAD TOMORROW."
    )

    try:
        return dispatch_email_message(
            subject=subject,
            html_content=f"<pre style='font-family: monospace; font-size: 13.5px;'>{content}</pre>",
            text_content=content,
            recipient_email=recipient_email,
            from_email=from_email,
            inline_logo=False,
            smtp_connection=backend
        )
    finally:
        try:
            backend.close()
        except Exception:
            pass

def _record_student_email_failure(student, email_type, subject, err_msg):
    """Logs failed dispatch in EmailDeliveryLog and updates student.email_failure_reason consistently."""
    tagged_err = classify_email_error(err_msg)
    EmailDeliveryLog.objects.create(
        student=student,
        recipient_email=student.email,
        recipient_name=student.full_name,
        email_type=email_type,
        subject=subject,
        status='failed',
        error_message=tagged_err[:500]
    )
    student.email_failure_reason = tagged_err[:500]
    student.save(update_fields=['email_failure_reason'])
    return tagged_err


def send_invitation_email(student, base_url="", smtp_connection=None, http_session=None, is_retest=False, regenerate_passkey=True):
    """
    Sends personalized corporate examination invitation email (or Re-Test approval email)
    with secure token link and unique 6-digit examination passkey.
    When `regenerate_passkey=True` (default), rotates to a brand-new unique passkey and token on every send/resend.
    """
    if is_retest:
        subject = f"Re-Test Approved & New Passkey: {student.domain.name} – BLUE ORIGIN"
    else:
        subject = f"Examination Invitation: {student.domain.name} – BLUE ORIGIN"

    is_valid, val_err = validate_recipient_email(student.email)
    if not is_valid:
        tagged = _record_student_email_failure(student, 'invitation', subject, val_err)
        return False, tagged

    if regenerate_passkey:
        student.rotate_passkey(require_passkey=True)
        student.save(update_fields=['exam_passkey', 'invitation_token', 'passkey_required'])
    else:
        update_passkey_fields = []
        if not student.exam_passkey or len(str(student.exam_passkey).strip()) != 6:
            student.exam_passkey = student.generate_passkey()
            update_passkey_fields.append('exam_passkey')
        if not student.passkey_required:
            student.passkey_required = True
            update_passkey_fields.append('passkey_required')
        if update_passkey_fields:
            student.save(update_fields=update_passkey_fields)

    exam_link = f"{base_url}/exam/invite/{student.invitation_token}/"
    from_email = _get_primary_from_email()

    context = {
        'student': student,
        'domain': student.domain,
        'exam_link': exam_link,
        'exam_passkey': student.exam_passkey,
        'is_retest': is_retest,
        'duration_minutes': 30,
        'total_questions': 30,
        'max_marks': 60,
        'support_email': _get_primary_sender_email(),
        'year': timezone.now().year,
        'COMPANY_NAME': 'BLUE ORIGIN PRIVATE LIMITED',
        'COMPANY_TAGLINE': 'BUILD TODAY, LEAD TOMORROW.',
        'LOGO_URL': f"{base_url}/static/images/korlance_logo.png",
    }

    html_content = render_to_string('emails/invitation_email.html', context)
    text_content = strip_tags(html_content)

    try:
        sent_dir = os.path.join(settings.BASE_DIR, 'media', 'sent_emails')
        os.makedirs(sent_dir, exist_ok=True)
        safe_name = "".join(c for c in (student.full_name or 'candidate') if c.isalnum() or c in (' ', '_')).rstrip()
        prefix = "retest" if is_retest else "invite"
        filename = f"{prefix}_{student.id}_{safe_name}.html"
        with open(os.path.join(sent_dir, filename), 'w', encoding='utf-8') as f:
            f.write(html_content)
    except Exception:
        pass

    log = EmailDeliveryLog.objects.create(
        student=student,
        recipient_email=student.email,
        recipient_name=student.full_name,
        email_type='invitation',
        subject=subject,
        status='pending'
    )

    success, msg = dispatch_email_message(
        subject=subject,
        html_content=html_content,
        text_content=text_content,
        recipient_email=student.email,
        recipient_name=student.full_name,
        from_email=from_email,
        inline_logo=False,
        smtp_connection=smtp_connection,
        http_session=http_session,
    )
    if success:
        log.status = 'sent'
        log.sent_at = timezone.now()
        log.save()
        student.invitation_sent = True
        student.invitation_sent_at = timezone.now()
        student.email_failure_reason = ""
        student.save(update_fields=['invitation_sent', 'invitation_sent_at', 'email_failure_reason'])
        return True, "Invitation sent successfully."
    else:
        tagged = classify_email_error(msg)
        log.status = 'failed'
        log.error_message = tagged[:500]
        log.save()
        student.email_failure_reason = tagged[:500]
        student.save(update_fields=['email_failure_reason'])
        return False, tagged

def send_completion_email(result, base_url=""):
    """
    Sends automatic assessment completion confirmation email upon exam submission.
    """
    student = result.student
    subject = "Examination Successfully Completed – BLUE ORIGIN"
    from_email = _get_primary_from_email()

    context = {
        'student': student,
        'domain': result.domain,
        'result': result,
        'submitted_at': result.created_at,
        'support_email': _get_primary_sender_email(),
        'year': timezone.now().year,
        'COMPANY_NAME': 'BLUE ORIGIN PRIVATE LIMITED',
        'COMPANY_TAGLINE': 'BUILD TODAY, LEAD TOMORROW.',
        'LOGO_URL': f"{base_url}/static/images/korlance_logo.png",
    }

    html_content = render_to_string('emails/completion_email.html', context)
    text_content = strip_tags(html_content)

    # Save an offline HTML archive copy for verification and audit
    try:
        from django.conf import settings
        sent_dir = os.path.join(settings.BASE_DIR, 'media', 'sent_emails')
        os.makedirs(sent_dir, exist_ok=True)
        safe_name = "".join(c for c in (student.full_name or 'candidate') if c.isalnum() or c in (' ', '_')).rstrip()
        filename = f"completion_{student.id}_{safe_name}.html"
        with open(os.path.join(sent_dir, filename), 'w', encoding='utf-8') as f:
            f.write(html_content)
    except Exception:
        pass

    log = EmailDeliveryLog.objects.create(
        student=student,
        recipient_email=student.email,
        recipient_name=student.full_name,
        email_type='completion',
        subject=subject,
        status='pending'
    )

    success, msg = dispatch_email_message(
        subject=subject,
        html_content=html_content,
        text_content=text_content,
        recipient_email=student.email,
        recipient_name=student.full_name,
        from_email=from_email,
        inline_logo=False
    )
    if success:
        log.status = 'sent'
        log.sent_at = timezone.now()
        log.save()
        return True, "Completion confirmation sent."
    else:
        log.status = 'failed'
        log.error_message = msg
        log.save()
        return False, msg

def send_admin_report_email(excel_file_path, recipient_email=None, base_url=""):
    """
    Sends the consolidated Excel examination report to the Administrator.
    Default Admin: blueoriginhr@gmail.com
    """
    admin_email = recipient_email or SystemSetting.get_value('ADMIN_NOTIFICATION_EMAIL', _get_primary_sender_email())
    subject = "KORLANCE – Consolidated Online Examination Results Report"
    from_email = _get_primary_from_email()

    context = {
        'admin_email': admin_email,
        'generated_at': timezone.now(),
        'year': timezone.now().year,
        'COMPANY_NAME': 'BLUE ORIGIN PRIVATE LIMITED',
        'COMPANY_TAGLINE': 'BUILD TODAY, LEAD TOMORROW.',
        'LOGO_URL': f"{base_url}/static/images/korlance_logo.png",
    }

    html_content = render_to_string('emails/admin_report_email.html', context)
    text_content = strip_tags(html_content)

    log = EmailDeliveryLog.objects.create(
        recipient_email=admin_email,
        recipient_name="Administrator",
        email_type='admin_report',
        subject=subject,
        status='pending'
    )

    success, msg = dispatch_email_message(
        subject=subject,
        html_content=html_content,
        text_content=text_content,
        recipient_email=admin_email,
        recipient_name="Administrator",
        from_email=from_email,
        attachment_path=excel_file_path if os.path.exists(excel_file_path) else None,
        inline_logo=False
    )
    if success:
        log.status = 'sent'
        log.sent_at = timezone.now()
        log.save()
        return True, f"Consolidated report emailed to {admin_email} successfully."
    else:
        log.status = 'failed'
        log.error_message = msg
        log.save()
        return False, msg

def send_candidate_result_notification_email(result, recipient_email='blueoriginhr@gmail.com', base_url=""):
    """
    Sends a candidate assessment summary notification copy to Admin/Team mail via multi-channel dispatcher.
    """
    student = result.student
    total_q = result.total_questions or 30
    max_marks = total_q * 2
    subject = f"Candidate Assessment Completed: {student.full_name} ({result.domain.name}) – Score: {result.total_marks_obtained}/{max_marks}"
    default_from = os.environ.get('DEFAULT_FROM_EMAIL', 'BLUE ORIGIN Recruitment <blueoriginhr@gmail.com>')
    from_email = SystemSetting.get_value('DEFAULT_FROM_EMAIL', default_from)
    completed_str = timezone.now().strftime('%d %B %Y, %H:%M:%S UTC')

    content = f"""BLUE ORIGIN PRIVATE LIMITED – EXAMINATION COMPLETION NOTIFICATION

Candidate Profile:
- Full Name: {student.full_name}
- Phone Number: {student.mobile_number}
- Email ID: {student.email}
- Chosen Domain: {result.domain.name}

Assessment Performance:
- Marks Obtained: {result.total_marks_obtained} / {max_marks}
- Percentage: {result.percentage}%
- Category: {result.performance_category}
- Correct Answers: {result.correct_answers} / {total_q}
- Incorrect Answers: {result.incorrect_answers}
- Unanswered Questions: {result.unanswered_questions}
- Completed At: {completed_str}

BLUE ORIGIN PRIVATE LIMITED
BUILD TODAY, LEAD TOMORROW.
"""
    html_body = (
        f"<div style='font-family:Arial,sans-serif;max-width:600px;margin:0 auto;padding:20px;border:1px solid #e5e7eb;border-radius:10px;'>"
        f"<h2 style='color:#002080;margin-top:0;'>Examination Completion Notification</h2>"
        f"<p><strong>Candidate:</strong> {student.full_name} ({student.email} | {student.mobile_number})<br>"
        f"<strong>Domain:</strong> {result.domain.name}</p>"
        f"<p><strong>Score:</strong> {result.total_marks_obtained} / {max_marks} ({result.percentage}%)<br>"
        f"<strong>Category:</strong> {result.performance_category}<br>"
        f"<strong>Breakdown:</strong> {result.correct_answers} Correct / {result.incorrect_answers} Incorrect / {result.unanswered_questions} Unanswered<br>"
        f"<strong>Completed At:</strong> {completed_str}</p>"
        f"<hr style='border:none;border-top:1px solid #eee;'>"
        f"<small style='color:#6b7280;'>BLUE ORIGIN PRIVATE LIMITED &mdash; BUILD TODAY, LEAD TOMORROW.</small></div>"
    )
    return dispatch_email_message(
        subject=subject,
        html_content=html_body,
        text_content=content,
        recipient_email=recipient_email,
        recipient_name='BLUE ORIGIN Admin',
        from_email=from_email,
        inline_logo=False,
    )

def resend_email_log(log_id, base_url=""):
    """
    Retries sending an email that previously failed.
    """
    try:
        log = EmailDeliveryLog.objects.get(id=log_id)
    except EmailDeliveryLog.DoesNotExist:
        return False, "Email log record not found."

    from results.models import ExaminationResult
    if log.email_type == 'completion' and log.student:
        result = ExaminationResult.objects.filter(student=log.student).first()
        if result:
            return send_completion_email(result, base_url=base_url)
    elif log.email_type == 'invitation' and log.student:
        return send_invitation_email(log.student, base_url=base_url)
    elif log.email_type == 'round2_interview' and log.student:
        return send_round2_interview_email(log.student, base_url=base_url)
    elif log.email_type == 'round3_telephonic' and log.student:
        return send_round3_telephonic_email(log.student, base_url=base_url)

    return False, "Unable to replay this email type automatically."

def send_day_sheet_team_email(excel_file_path, target_date=None, attempt_count=0, team_email=None, base_url=""):
    """
    Sends the Day Sheet Excel report for a specific date with attachment to the corporate team email.
    Recipients: team_email (default: blueoriginhr@gmail.com) and admin email.
    """
    if target_date is None:
        target_date = timezone.localdate()
    elif isinstance(target_date, str):
        try:
            target_date = datetime.strptime(target_date, '%Y-%m-%d').date()
        except ValueError:
            target_date = timezone.localdate()

    date_str = target_date.strftime('%d-%b-%Y')
    primary_team_email = team_email or SystemSetting.get_value('TEAM_EMAIL', _get_primary_sender_email())

    recipients = [primary_team_email]
    admin_backup = SystemSetting.get_value('ADMIN_NOTIFICATION_EMAIL', _get_primary_sender_email())
    if admin_backup and admin_backup not in recipients:
        recipients.append(admin_backup)

    subject = f"KORLANCE - Day Sheet Examination Candidates List ({date_str}) [{attempt_count} Candidates]"
    from_email = _get_primary_from_email()

    context = {
        'report_title': "Day Sheet Examination Candidates List",
        'period_label': date_str,
        'today_str': date_str,
        'attempt_count': attempt_count,
        'recipients': ", ".join(recipients),
        'generated_at': timezone.now(),
        'year': timezone.now().year,
        'COMPANY_NAME': 'BLUE ORIGIN PRIVATE LIMITED',
        'COMPANY_TAGLINE': 'BUILD TODAY, LEAD TOMORROW.',
        'LOGO_URL': f"{base_url}/static/images/korlance_logo.png",
    }

    html_content = render_to_string('emails/today_attempts_team_email.html', context)
    text_content = strip_tags(html_content)

    log = EmailDeliveryLog.objects.create(
        recipient_email=", ".join(recipients),
        recipient_name="Team / Management",
        email_type='admin_report',
        subject=subject,
        status='pending'
    )

    backend, err = get_dynamic_email_backend()
    if err:
        log.status = 'failed'
        log.error_message = err
        log.save()
        return False, err

    try:
        msg = EmailMultiAlternatives(
            subject=subject,
            body=text_content,
            from_email=from_email,
            to=recipients,
            connection=backend
        )
        msg.attach_alternative(html_content, "text/html")

        if os.path.exists(excel_file_path):
            filename = os.path.basename(excel_file_path)
            with open(excel_file_path, 'rb') as f:
                msg.attach(filename, f.read(), 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

        msg.send(fail_silently=False)

        log.status = 'sent'
        log.sent_at = timezone.now()
        log.save()
        return True, f"Successfully emailed Day Sheet for {date_str} ({attempt_count} candidates) to {', '.join(recipients)}!"
    except Exception as e:
        error_msg = format_email_error(e)
        log.status = 'failed'
        log.error_message = error_msg
        log.save()
        return False, error_msg

def send_month_report_team_email(excel_file_path, year=None, month=None, candidate_count=0, team_email=None, base_url=""):
    """
    Sends the Full Monthly Excel report to the corporate team email.
    Recipients: team_email (default: blueoriginhr@gmail.com) and admin email.
    """
    today = timezone.localdate()
    y = int(year) if year else today.year
    m = int(month) if month else today.month
    month_label = datetime(y, m, 1).strftime('%B %Y')

    primary_team_email = team_email or SystemSetting.get_value('TEAM_EMAIL', _get_primary_sender_email())

    recipients = [primary_team_email]
    admin_backup = SystemSetting.get_value('ADMIN_NOTIFICATION_EMAIL', _get_primary_sender_email())
    if admin_backup and admin_backup not in recipients:
        recipients.append(admin_backup)

    subject = f"KORLANCE - Full Monthly Assessment Report ({month_label}) [{candidate_count} Candidates]"
    from_email = _get_primary_from_email()

    context = {
        'report_title': f"Monthly Examination Assessment Report ({month_label})",
        'period_label': month_label,
        'today_str': month_label,
        'attempt_count': candidate_count,
        'recipients': ", ".join(recipients),
        'generated_at': timezone.now(),
        'year': timezone.now().year,
        'COMPANY_NAME': 'BLUE ORIGIN PRIVATE LIMITED',
        'COMPANY_TAGLINE': 'BUILD TODAY, LEAD TOMORROW.',
        'LOGO_URL': f"{base_url}/static/images/korlance_logo.png",
    }

    html_content = render_to_string('emails/today_attempts_team_email.html', context)
    text_content = strip_tags(html_content)

    log = EmailDeliveryLog.objects.create(
        recipient_email=", ".join(recipients),
        recipient_name="Team / Management",
        email_type='admin_report',
        subject=subject,
        status='pending'
    )

    backend, err = get_dynamic_email_backend()
    if err:
        log.status = 'failed'
        log.error_message = err
        log.save()
        return False, err

    try:
        msg = EmailMultiAlternatives(
            subject=subject,
            body=text_content,
            from_email=from_email,
            to=recipients,
            connection=backend
        )
        msg.attach_alternative(html_content, "text/html")

        if os.path.exists(excel_file_path):
            filename = os.path.basename(excel_file_path)
            with open(excel_file_path, 'rb') as f:
                msg.attach(filename, f.read(), 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

        msg.send(fail_silently=False)

        log.status = 'sent'
        log.sent_at = timezone.now()
        log.save()
        return True, f"Successfully emailed Monthly Assessment Report ({month_label}, {candidate_count} candidates) to {', '.join(recipients)}!"
    except Exception as e:
        error_msg = format_email_error(e)
        log.status = 'failed'
        log.error_message = error_msg
        log.save()
        return False, error_msg

def send_today_attempts_team_email(excel_file_path, attempt_count=0, team_email=None, base_url=""):
    """
    Backwards-compatible wrapper that dispatches today's Day Sheet to the team email.
    """
    return send_day_sheet_team_email(excel_file_path, target_date=timezone.localdate(), attempt_count=attempt_count, team_email=team_email, base_url=base_url)

def send_round2_interview_email(
    student,
    base_url="",
    meeting_link="",
    interview_date=None,
    time_slot="",
    interviewer_name="",
    smtp_connection=None,
    http_session=None,
):
    """
    Sends Round 2 Interview Invitation email to candidate:
    - Technical Interview if candidate chosen domain is technical
    - Personal Interview (PI) if candidate chosen domain is non-technical
    Includes Google Meet link, scheduled 15-minute slot, interviewer name, complete 3-round progress status table and candidate performance category.
    """
    interview_type = student.domain.interview_type
    subject = f"KORLANCE - Invitation for Round 2: {interview_type} | {student.domain.name} (Qualified for Next Round)"

    is_valid, val_err = validate_recipient_email(student.email)
    if not is_valid:
        tagged = _record_student_email_failure(student, 'round2_interview', subject, val_err)
        return False, tagged

    res = student.results.first()
    if res:
        marks_obtained = res.total_marks_obtained
        percentage = f"{res.percentage:.1f}%"
        category_label = res.performance_category
        category_code = res.category_code
    else:
        marks_obtained = "-"
        percentage = "-"
        category_label = "Stage 1 Cleared"
        category_code = 2

    if not interviewer_name:
        interviewer_name = student.round2_interviewer or student.assigned_interviewer or ""

    # Default meeting schedule parameters if not explicitly provided
    if not meeting_link:
        meeting_link = student.interview_meeting_link or "https://meet.google.com/kor-lance-tech"
    if not time_slot:
        time_slot = student.interview_time_slot or "10:00 AM - 10:15 AM IST"
    if not interview_date:
        interview_date = student.interview_date or (timezone.localdate() + timedelta(days=2))

    from_email = _get_primary_from_email()

    context = {
        'student': student,
        'domain': student.domain,
        'interview_type': interview_type,
        'marks_obtained': marks_obtained,
        'percentage': percentage,
        'category_label': category_label,
        'category_code': category_code,
        'meeting_link': meeting_link,
        'interview_date': interview_date,
        'time_slot': time_slot,
        'interviewer_name': interviewer_name,
        'support_email': _get_primary_sender_email(),
        'year': timezone.now().year,
        'base_url': base_url,
    }

    html_content = render_to_string('emails/round2_interview_email.html', context)
    text_content = strip_tags(html_content)

    try:
        sent_dir = os.path.join(settings.BASE_DIR, 'media', 'sent_emails')
        os.makedirs(sent_dir, exist_ok=True)
        safe_name = "".join(c for c in (student.full_name or 'candidate') if c.isalnum() or c in (' ', '_')).rstrip()
        filename = f"round2_{student.id}_{safe_name}.html"
        with open(os.path.join(sent_dir, filename), 'w', encoding='utf-8') as f:
            f.write(html_content)
    except Exception:
        pass

    log = EmailDeliveryLog.objects.create(
        student=student,
        recipient_email=student.email,
        recipient_name=student.full_name,
        email_type='round2_interview',
        subject=subject,
        status='pending'
    )

    success, msg = dispatch_email_message(
        subject=subject,
        html_content=html_content,
        text_content=text_content,
        recipient_email=student.email,
        recipient_name=student.full_name,
        from_email=from_email,
        inline_logo=False,
        smtp_connection=smtp_connection,
        http_session=http_session,
    )

    if success:
        log.status = 'sent'
        log.sent_at = timezone.now()
        log.save()

        # Update candidate interview dispatch state
        student.round2_sent = True
        student.round2_sent_at = timezone.now()
        student.interview_meeting_link = meeting_link
        student.interview_time_slot = time_slot
        if interviewer_name:
            student.round2_interviewer = interviewer_name
            student.assigned_interviewer = interviewer_name
        student.email_failure_reason = ""
        if interview_date:
            try:
                student.interview_date = interview_date
            except Exception:
                pass
        student.save()

        return True, f"Round 2 ({interview_type}) invitation sent successfully to {student.email}."
    else:
        tagged = classify_email_error(msg)
        log.status = 'failed'
        log.error_message = tagged[:500]
        log.save()
        student.email_failure_reason = tagged[:500]
        student.save(update_fields=['email_failure_reason'])
        return False, tagged

def send_round3_telephonic_email(
    student,
    base_url="",
    meeting_link="",
    interview_date=None,
    time_slot="",
    interviewer_name="",
    smtp_connection=None,
    http_session=None,
):
    """
    Sends Round 3 Telephonic Interview (Final Discussion) notification email to candidate.
    Informs candidate they have successfully completed their rounds, and the team will reach them directly through a telephonic call on their registered mobile number.
    Includes scheduled 15-minute slot, interviewer name, complete 3-round progress status table and candidate performance category.
    """
    interview_type = student.domain.interview_type
    subject = f"KORLANCE - Round 3: Telephonic Interview Schedule | {student.domain.name} (Qualified for Final Round)"

    is_valid, val_err = validate_recipient_email(student.email)
    if not is_valid:
        tagged = _record_student_email_failure(student, 'round3_telephonic', subject, val_err)
        return False, tagged

    res = student.results.first()
    if res:
        marks_obtained = res.total_marks_obtained
        percentage = f"{res.percentage:.1f}%"
        category_label = res.performance_category
        category_code = res.category_code
    else:
        marks_obtained = "-"
        percentage = "-"
        category_label = "Recommended"
        category_code = 1

    if not interviewer_name:
        interviewer_name = student.round3_interviewer or student.assigned_interviewer or ""

    # Default call schedule parameters if not explicitly provided
    if not time_slot:
        time_slot = student.interview_time_slot or "02:00 PM - 02:15 PM IST"
    if not interview_date:
        interview_date = student.interview_date or (timezone.localdate() + timedelta(days=3))

    from_email = _get_primary_from_email()

    context = {
        'student': student,
        'domain': student.domain,
        'interview_type': interview_type,
        'marks_obtained': marks_obtained,
        'percentage': percentage,
        'category_label': category_label,
        'category_code': category_code,
        'meeting_link': meeting_link,
        'interview_date': interview_date,
        'time_slot': time_slot,
        'interviewer_name': interviewer_name,
        'support_email': _get_primary_sender_email(),
        'year': timezone.now().year,
        'base_url': base_url,
    }

    html_content = render_to_string('emails/round3_telephonic_email.html', context)
    text_content = strip_tags(html_content)

    try:
        sent_dir = os.path.join(settings.BASE_DIR, 'media', 'sent_emails')
        os.makedirs(sent_dir, exist_ok=True)
        safe_name = "".join(c for c in (student.full_name or 'candidate') if c.isalnum() or c in (' ', '_')).rstrip()
        filename = f"round3_{student.id}_{safe_name}.html"
        with open(os.path.join(sent_dir, filename), 'w', encoding='utf-8') as f:
            f.write(html_content)
    except Exception:
        pass

    log = EmailDeliveryLog.objects.create(
        student=student,
        recipient_email=student.email,
        recipient_name=student.full_name,
        email_type='round3_telephonic',
        subject=subject,
        status='pending'
    )

    success, msg = dispatch_email_message(
        subject=subject,
        html_content=html_content,
        text_content=text_content,
        recipient_email=student.email,
        recipient_name=student.full_name,
        from_email=from_email,
        inline_logo=False,
        smtp_connection=smtp_connection,
        http_session=http_session,
    )

    if success:
        log.status = 'sent'
        log.sent_at = timezone.now()
        log.save()

        # Update candidate interview dispatch state
        student.round3_sent = True
        student.round3_sent_at = timezone.now()
        if meeting_link:
            student.interview_meeting_link = meeting_link
        student.interview_time_slot = time_slot
        if interviewer_name:
            student.round3_interviewer = interviewer_name
            student.assigned_interviewer = interviewer_name
        student.email_failure_reason = ""
        if interview_date:
            try:
                student.interview_date = interview_date
            except Exception:
                pass
        student.save()

        return True, f"Round 3 (Telephonic Interview) invitation sent successfully to {student.email}."
    else:
        tagged = classify_email_error(msg)
        log.status = 'failed'
        log.error_message = tagged[:500]
        log.save()
        student.email_failure_reason = tagged[:500]
        student.save(update_fields=['email_failure_reason'])
        return False, tagged
