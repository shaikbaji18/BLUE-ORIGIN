"""
Google Sheets Lead Sync Service for BLUE ORIGIN Internship Leads.
Supports:
1. Google Apps Script Web App Webhook (GOOGLE_SHEETS_WEBHOOK_URL) - zero extra libraries
2. Google Service Account + Sheets API v4 (GOOGLE_SERVICE_ACCOUNT_JSON + GOOGLE_SHEETS_SPREADSHEET_ID)
All credentials remain strictly in server environment variables.
"""

import json
import os
import requests
from django.utils import timezone
from core.security import sanitize_spreadsheet_cell


def append_lead_to_google_sheet(lead):
    """
    Append [Timestamp, Lead Status, Name, Email, Phone, College, Branch, Year, USN, Domain, Duration, Message]
    to configured Google Sheet. Returns (synced: bool, note: str).
    """
    ts_str = timezone.localtime(lead.created_at).strftime('%Y-%m-%d %H:%M:%S IST')
    row_values = [
        ts_str,
        lead.get_lead_status_display(),
        sanitize_spreadsheet_cell(lead.name),
        sanitize_spreadsheet_cell(lead.email),
        sanitize_spreadsheet_cell(lead.phone),
        sanitize_spreadsheet_cell(lead.college),
        sanitize_spreadsheet_cell(lead.branch),
        sanitize_spreadsheet_cell(lead.year),
        sanitize_spreadsheet_cell(lead.usn),
        sanitize_spreadsheet_cell(lead.preferred_domain),
        sanitize_spreadsheet_cell(lead.duration),
        sanitize_spreadsheet_cell(lead.message),
    ]

    # 1. Preferred zero-dependency Apps Script Webhook
    webhook_url = os.environ.get('GOOGLE_SHEETS_WEBHOOK_URL', '').strip()
    if webhook_url:
        try:
            payload = {
                'timestamp': ts_str,
                'lead_status': lead.get_lead_status_display(),
                'name': sanitize_spreadsheet_cell(lead.name),
                'email': sanitize_spreadsheet_cell(lead.email),
                'phone': sanitize_spreadsheet_cell(lead.phone),
                'college': sanitize_spreadsheet_cell(lead.college),
                'branch': sanitize_spreadsheet_cell(lead.branch),
                'year': sanitize_spreadsheet_cell(lead.year),
                'usn': sanitize_spreadsheet_cell(lead.usn),
                'preferred_domain': sanitize_spreadsheet_cell(lead.preferred_domain),
                'duration': sanitize_spreadsheet_cell(lead.duration),
                'message': sanitize_spreadsheet_cell(lead.message),
                'row': row_values,
            }
            resp = requests.post(webhook_url, json=payload, timeout=8)
            if resp.status_code in (200, 201, 302):
                return True, "Synced via Google Apps Script Webhook."
            return False, f"Sheets webhook returned HTTP {resp.status_code}"
        except Exception as exc:
            return False, f"Sheets webhook error: {exc}"

    # 2. Google Service Account + Sheets API v4 (requires google-auth)
    spreadsheet_id = os.environ.get('GOOGLE_SHEETS_SPREADSHEET_ID', '').strip()
    sa_json_raw = os.environ.get('GOOGLE_SERVICE_ACCOUNT_JSON', '').strip()
    sheet_range = os.environ.get('GOOGLE_SHEETS_RANGE', 'Leads!A:L').strip()
    if spreadsheet_id and sa_json_raw:
        try:
            from google.oauth2 import service_account
            from google.auth.transport.requests import Request as GoogleAuthRequest

            if sa_json_raw.startswith('{'):
                info = json.loads(sa_json_raw)
                creds = service_account.Credentials.from_service_account_info(
                    info,
                    scopes=['https://www.googleapis.com/auth/spreadsheets'],
                )
            else:
                creds = service_account.Credentials.from_service_account_file(
                    sa_json_raw,
                    scopes=['https://www.googleapis.com/auth/spreadsheets'],
                )
            creds.refresh(GoogleAuthRequest())
            api_url = (
                f"https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}/values/"
                f"{sheet_range}:append?valueInputOption=USER_ENTERED"
            )
            resp = requests.post(
                api_url,
                headers={'Authorization': f'Bearer {creds.token}'},
                json={'values': [row_values]},
                timeout=8,
            )
            if resp.status_code in (200, 201):
                return True, "Synced via Google Sheets API v4."
            return False, f"Sheets API returned HTTP {resp.status_code}: {resp.text[:160]}"
        except ImportError:
            return False, "Install google-auth or configure GOOGLE_SHEETS_WEBHOOK_URL for Sheets sync."
        except Exception as exc:
            return False, f"Sheets API error: {exc}"

    return False, "Google Sheets credentials not configured (stored in DB cleanly)."
