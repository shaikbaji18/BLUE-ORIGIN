"""
SMS OTP Dispatcher for Admin Passcode Reset (+91 9494422654).
Supports:
1. Twilio Programmable SMS REST API (allowlisted on PythonAnywhere Free via HTTPS requests).
2. Fast2SMS Bulk V2 REST API (India +91 SMS OTPs).
"""

import logging
import os

import requests
from core.models import SystemSetting

logger = logging.getLogger(__name__)


def format_sms_e164(raw_mobile, default_country='91'):
    digits = ''.join(ch for ch in str(raw_mobile or '') if ch.isdigit())
    if not digits:
        return ''
    if len(digits) == 10:
        return f"+{default_country}{digits}"
    return f"+{digits}"


def get_sms_credentials():
    return {
        'twilio_sid': (
            SystemSetting.get_value('TWILIO_ACCOUNT_SID', '').strip()
            or os.environ.get('TWILIO_ACCOUNT_SID', '').strip()
        ),
        'twilio_token': (
            SystemSetting.get_value('TWILIO_AUTH_TOKEN', '').strip()
            or os.environ.get('TWILIO_AUTH_TOKEN', '').strip()
        ),
        'twilio_from': (
            SystemSetting.get_value('TWILIO_FROM_NUMBER', '').strip()
            or os.environ.get('TWILIO_FROM_NUMBER', '').strip()
        ),
        'fast2sms_key': (
            SystemSetting.get_value('FAST2SMS_API_KEY', '').strip()
            or os.environ.get('FAST2SMS_API_KEY', '').strip()
        ),
    }


def is_sms_gateway_configured():
    creds = get_sms_credentials()
    has_twilio = bool(creds['twilio_sid'] and creds['twilio_token'] and creds['twilio_from'])
    return has_twilio or bool(creds['fast2sms_key'])


def send_sms_message(mobile_number, message_body):
    """
    Send a real SMS via Twilio (preferred, PythonAnywhere Free compatible) or Fast2SMS.
    Returns `(sent: bool, detail: str)`.
    """
    creds = get_sms_credentials()
    to_e164 = format_sms_e164(mobile_number)
    if not to_e164:
        return False, "Invalid destination mobile number."

    # 1. Twilio SMS REST API (allowlisted on PythonAnywhere Free)
    if creds['twilio_sid'] and creds['twilio_token'] and creds['twilio_from']:
        url = f"https://api.twilio.com/2010-04-01/Accounts/{creds['twilio_sid']}/Messages.json"
        try:
            resp = requests.post(
                url,
                auth=(creds['twilio_sid'], creds['twilio_token']),
                data={
                    'To': to_e164,
                    'From': creds['twilio_from'],
                    'Body': message_body[:1600],
                },
                timeout=12,
            )
            if resp.status_code in (200, 201):
                return True, f"SMS delivered to {to_e164} via Twilio."
            try:
                err_detail = resp.json().get('message') or resp.text[:220]
            except Exception:
                err_detail = resp.text[:220]
            logger.warning("Twilio SMS error (%s): %s", resp.status_code, err_detail)
            return False, f"Twilio SMS error ({resp.status_code}): {err_detail}"
        except Exception as exc:
            logger.warning("Twilio SMS connection error: %s", exc)
            return False, f"Twilio SMS connection failed: {exc}"

    # 2. Fast2SMS (India +91 REST API)
    if creds['fast2sms_key']:
        ten_digit = ''.join(ch for ch in str(mobile_number or '') if ch.isdigit())[-10:]
        try:
            resp = requests.post(
                'https://www.fast2sms.com/dev/bulkV2',
                headers={
                    'authorization': creds['fast2sms_key'],
                    'Content-Type': 'application/json',
                },
                json={
                    'route': 'q',
                    'message': message_body[:400],
                    'language': 'english',
                    'flash': 0,
                    'numbers': ten_digit,
                },
                timeout=12,
            )
            if resp.status_code in (200, 201):
                try:
                    data = resp.json()
                    if data.get('return') is True:
                        return True, f"SMS delivered to +91{ten_digit} via Fast2SMS."
                    return False, f"Fast2SMS rejected: {data.get('message') or resp.text[:180]}"
                except Exception:
                    return True, f"SMS submitted to +91{ten_digit} via Fast2SMS."
            return False, f"Fast2SMS HTTP {resp.status_code}: {resp.text[:180]}"
        except Exception as exc:
            logger.warning("Fast2SMS error: %s", exc)
            return False, f"Fast2SMS failed: {exc}"

    return False, "SMS Gateway not configured (add Twilio SID/Token/From or Fast2SMS Key in Settings)."


def send_sms_otp(mobile_number, otp_code):
    """Send 6-digit Security Passcode Reset OTP via SMS."""
    body = (
        f"KORLANCE Security: Your Database & Settings Passcode Reset OTP is {otp_code}. "
        f"Valid for 10 minutes. Never share this code."
    )
    return send_sms_message(mobile_number, body)
