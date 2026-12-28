"""
WhatsApp Notification & Screenshot Forwarding Helpers (+91 9494422654 Default).
Supports:
1. Meta WhatsApp Cloud API (`WHATSAPP_CLOUD_TOKEN` + `WHATSAPP_PHONE_NUMBER_ID` -> `graph.facebook.com`):
   uploads local JPEG screenshot bytes via `/media` (most reliable!) or passes HTTPS `image.link`.
2. Twilio WhatsApp API (`TWILIO_ACCOUNT_SID` + `TWILIO_AUTH_TOKEN` + `TWILIO_WHATSAPP_FROM` -> `api.twilio.com`):
   free Twilio WhatsApp Sandbox works directly to `whatsapp:+919494422654` with `MediaUrl`.
3. Zero-config `https://wa.me/919494422654?text=...` 1-tap share deep links.
"""

import logging
import os
from urllib.parse import quote

import requests
from core.models import SystemSetting

logger = logging.getLogger(__name__)

DEFAULT_ADMIN_WHATSAPP = '919494422654'


def normalize_whatsapp_digits(raw_number, default_country='91'):
    """Return digits-only international WhatsApp number (e.g. 919494422654)."""
    digits = ''.join(ch for ch in str(raw_number or '') if ch.isdigit())
    if not digits:
        return DEFAULT_ADMIN_WHATSAPP
    if len(digits) == 10:
        return f"{default_country}{digits}"
    return digits


def get_admin_whatsapp_number():
    raw = (
        SystemSetting.get_value('ADMIN_WHATSAPP_NUMBER', '').strip()
        or os.environ.get('ADMIN_WHATSAPP_NUMBER', '').strip()
        or SystemSetting.get_value('DB_RECOVERY_MOBILE', '').strip()
        or DEFAULT_ADMIN_WHATSAPP
    )
    return normalize_whatsapp_digits(raw)


def format_whatsapp_display(digits=None):
    d = normalize_whatsapp_digits(digits or get_admin_whatsapp_number())
    if len(d) == 12 and d.startswith('91'):
        return f"+91 {d[2:]}"
    return f"+{d}"


def build_whatsapp_payment_share_url(payer_name, program, amount, utr, screenshot_abs_url='', target_number=None):
    """Build a 1-tap `https://wa.me/...` link pre-filled with payment & screenshot verification details."""
    wa_digits = normalize_whatsapp_digits(target_number or get_admin_whatsapp_number())
    lines = [
        "BLUE ORIGIN Payment Verification",
        f"Name: {payer_name}",
        f"Program: {program}",
        f"Amount Paid: Rs.{amount}",
        f"UPI Ref / UTR: {utr}",
    ]
    if screenshot_abs_url:
        lines.append(f"Screenshot Link: {screenshot_abs_url}")
    lines.append("Please attach your payment screenshot here if not already attached.")
    msg = "\n".join(lines)
    return f"https://wa.me/{wa_digits}?text={quote(msg)}"


def _send_via_meta_cloud(to_digits, message_text, image_url='', image_path=''):
    wa_token = (
        SystemSetting.get_value('WHATSAPP_CLOUD_TOKEN', '').strip()
        or os.environ.get('WHATSAPP_CLOUD_TOKEN', '').strip()
    )
    phone_id = (
        SystemSetting.get_value('WHATSAPP_PHONE_NUMBER_ID', '').strip()
        or os.environ.get('WHATSAPP_PHONE_NUMBER_ID', '').strip()
    )
    if not wa_token or not phone_id:
        return None

    headers = {'Authorization': f'Bearer {wa_token}'}
    base_api = f"https://graph.facebook.com/v19.0/{phone_id}"

    # Upload raw image bytes directly to Meta Media API when local JPEG exists (works even without external image fetch)
    media_id = ''
    if image_path and os.path.exists(image_path):
        try:
            with open(image_path, 'rb') as fp:
                m_resp = requests.post(
                    f"{base_api}/media",
                    headers=headers,
                    data={'messaging_product': 'whatsapp'},
                    files={'file': (os.path.basename(image_path), fp, 'image/jpeg')},
                    timeout=12,
                )
            if m_resp.status_code in (200, 201):
                media_id = (m_resp.json() or {}).get('id', '')
        except Exception as exc:
            logger.warning("Meta WhatsApp media upload error: %s", exc)

    if media_id:
        payload = {
            'messaging_product': 'whatsapp',
            'to': to_digits,
            'type': 'image',
            'image': {'id': media_id, 'caption': message_text[:1000]},
        }
    elif image_url and str(image_url).startswith('https://'):
        payload = {
            'messaging_product': 'whatsapp',
            'to': to_digits,
            'type': 'image',
            'image': {'link': image_url, 'caption': message_text[:1000]},
        }
    else:
        payload = {
            'messaging_product': 'whatsapp',
            'to': to_digits,
            'type': 'text',
            'text': {'body': message_text[:4000]},
        }

    resp = requests.post(
        f"{base_api}/messages",
        headers={**headers, 'Content-Type': 'application/json'},
        json=payload,
        timeout=10,
    )
    if resp.status_code in (200, 201):
        return True, f"Sent WhatsApp alert via Meta Cloud API to +{to_digits}."
    logger.warning("Meta WhatsApp error (%s): %s", resp.status_code, resp.text[:250])
    return False, f"Meta WhatsApp HTTP {resp.status_code}: {resp.text[:160]}"


def _send_via_twilio_whatsapp(to_digits, message_text, image_url=''):
    sid = (
        SystemSetting.get_value('TWILIO_ACCOUNT_SID', '').strip()
        or os.environ.get('TWILIO_ACCOUNT_SID', '').strip()
    )
    token = (
        SystemSetting.get_value('TWILIO_AUTH_TOKEN', '').strip()
        or os.environ.get('TWILIO_AUTH_TOKEN', '').strip()
    )
    wa_from = (
        SystemSetting.get_value('TWILIO_WHATSAPP_FROM', '').strip()
        or os.environ.get('TWILIO_WHATSAPP_FROM', '').strip()
    )
    if not (sid and token and wa_from):
        return None

    from_addr = wa_from if wa_from.startswith('whatsapp:') else f"whatsapp:{wa_from}"
    data = {
        'To': f"whatsapp:+{to_digits}",
        'From': from_addr,
        'Body': message_text[:1500],
    }
    if image_url and str(image_url).startswith('https://'):
        data['MediaUrl'] = image_url

    resp = requests.post(
        f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
        auth=(sid, token),
        data=data,
        timeout=12,
    )
    if resp.status_code in (200, 201):
        return True, f"Sent WhatsApp alert via Twilio to +{to_digits}."
    try:
        err = resp.json().get('message') or resp.text[:200]
    except Exception:
        err = resp.text[:200]
    logger.warning("Twilio WhatsApp error (%s): %s", resp.status_code, err)
    return False, f"Twilio WhatsApp error ({resp.status_code}): {err}"


def send_whatsapp_auto_notification(message_text, image_url='', image_path='', to_number=None):
    """
    Send automatic WhatsApp message + optional screenshot image to Admin WhatsApp (+91 9494422654)
    using Meta WhatsApp Cloud API OR Twilio WhatsApp API (both allowlisted on PythonAnywhere Free).
    Returns `(sent: bool, detail: str)`.
    """
    to_digits = normalize_whatsapp_digits(to_number or get_admin_whatsapp_number())
    try:
        meta_res = _send_via_meta_cloud(to_digits, message_text, image_url=image_url, image_path=image_path)
        if meta_res is not None:
            return meta_res

        twilio_res = _send_via_twilio_whatsapp(to_digits, message_text, image_url=image_url)
        if twilio_res is not None:
            return twilio_res

        return False, (
            "WhatsApp auto-push credentials not configured (set Meta Cloud Token/Phone ID "
            "or Twilio WhatsApp Sandbox SID/Token/From in Settings)."
        )
    except Exception as exc:
        logger.warning("WhatsApp auto-send exception: %s", exc)
        return False, str(exc)
