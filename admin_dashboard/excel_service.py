"""
Excel Processing Service for BLUE ORIGIN PRIVATE LIMITED
Handles:
1. Validating and previewing uploaded Excel files (.xlsx / .xls)
2. Importing validated students into the database
3. Generating the official Consolidated Results Report with corporate formatting
"""

import os
import re
import io
import csv
from datetime import datetime, date, timedelta
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from django.conf import settings
from django.utils import timezone
from core.security import (
    get_private_exports_dir,
    sanitize_spreadsheet_cell,
    validate_uploaded_spreadsheet,
)
from students.models import Student
from domains.models import Domain
from results.models import ExaminationResult
from examinations.models import ExaminationAttempt

EMAIL_REGEX = re.compile(r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$')

# Comprehensive synonym and alias dictionary for all 23 official KORLANCE domains
DOMAIN_ALIASES = {
    'ai-ml': [
        'ai', 'ml', 'ai & ml', 'ai / ml', 'ai/ml', 'artificial intelligence', 'machine learning',
        'ai and ml', 'ai & machine learning', 'aiml', 'deep learning', 'data science and ai'
    ],
    'ui-ux-design': [
        'ui', 'ux', 'ui/ux', 'ui / ux', 'uiux', 'ui-ux', 'ui ux design', 'ui/ux design',
        'user interface', 'user experience', 'graphic design', 'product design', 'figma design', 'web design'
    ],
    'full-stack-web-development': [
        'full stack', 'fullstack', 'full stack web', 'full stack developer', 'full stack development',
        'web development', 'web dev', 'mern', 'mean', 'mern stack', 'frontend', 'backend',
        'full stack web development', 'web development full stack', 'full stack web dev'
    ],
    'mobile-app-development': [
        'mobile app', 'mobile application', 'android', 'ios', 'app dev', 'app development',
        'flutter', 'react native', 'mobile app development (ios/android)', 'mobile app development', 'mobile'
    ],
    'cloud-computing': [
        'cloud', 'cloud computing', 'aws', 'azure', 'gcp', 'cloud architecture', 'devops', 'cloud engineer'
    ],
    'cyber-security': [
        'cyber', 'cyber security', 'cybersecurity', 'security', 'information security',
        'infosec', 'ethical hacking', 'network security'
    ],
    'data-science-analytics': [
        'data science', 'data analytics', 'data science & analytics', 'data science and analytics',
        'data analyst', 'business analytics', 'analytics', 'big data', 'bi', 'data science & data analytics'
    ],
    'finance-fintech': [
        'finance', 'fintech', 'finance & fintech', 'finance and fintech', 'banking', 'financial analysis', 'accounts', 'accounting'
    ],
    'project-management': [
        'project management', 'pm', 'project manager', 'pmp', 'agile', 'scrum'
    ],
    'business-management': [
        'business management', 'business', 'bba', 'mba', 'business administration', 'general management', 'operations'
    ],
    'autocad': [
        'autocad', 'cad', 'cad design', 'drafting', 'mechanical cad', 'civil cad', 'solidworks', '3d modeling'
    ],
    'agriculture-technology': [
        'agriculture technology', 'agriculture', 'agritech', 'agri tech', 'agri', 'smart farming', 'agricultural engineering'
    ],
    'medical-coding': [
        'medical coding', 'medical', 'clinical coding', 'healthcare coding', 'icd', 'cpt', 'medical transcription'
    ],
    'hybrid-vehicles': [
        'hybrid vehicles', 'hybrid', 'electric vehicles', 'ev', 'automotive', 'automobile engineering', 'electric vehicle technology', 'automobile'
    ],
    'embedded-systems': [
        'embedded systems', 'embedded', 'iot', 'internet of things', 'microcontrollers', 'robotics', 'arduino', 'raspberry pi'
    ],
    'vlsi-design': [
        'vlsi', 'vlsi design', 'chip design', 'semiconductor', 'verilog', 'vhdl', 'fpga'
    ],
    'digital-marketing': [
        'digital marketing', 'marketing', 'dm', 'seo', 'sem', 'social media marketing', 'smm', 'content marketing', 'digital market'
    ],
    'python-data-science': [
        'python with data science', 'python data science', 'python ds', 'python for data science'
    ],
    'python-machine-learning': [
        'python with machine learning', 'python machine learning', 'python ml', 'python for ml', 'python'
    ],
    'human-resources': [
        'human resources', 'hr', 'hr management', 'recruitment', 'talent acquisition', 'personnel management', 'human resource'
    ],
    'iot': [
        'iot', 'internet of things', 'internet of things (iot)', 'internet of thing', 'iot technology', 'iot engineering', 'embedded iot'
    ],
    'food-technology': [
        'food technology', 'food tech', 'food science', 'food engineering', 'food processing', 'food safety', 'food biotech', 'btech food technology'
    ],
    'robotics-and-automation': [
        'robotics and automation', 'robotics & automation', 'robotics', 'automation',
        'robotics engineering', 'mechatronics', 'industrial automation', 'robotics automation'
    ]
}

def clean_mobile_number(raw_mobile):
    """
    Cleans phone numbers across formats: floats, scientific notation, +91, 091, brackets, spaces.
    Returns 10 contiguous digits.
    """
    s = str(raw_mobile or '').strip()
    if not s:
        return ''
    try:
        if '.' in s or 'e' in s.lower():
            f = float(s)
            s = str(int(f))
    except Exception:
        pass
    s = re.sub(r'\D', '', s)
    if len(s) == 12 and s.startswith('91'):
        s = s[2:]
    elif len(s) == 11 and s.startswith('0'):
        s = s[1:]
    elif len(s) > 10:
        s = s[-10:]
    return s

def match_domain_intelligently(raw_domain, domains_map, domains_slug_map):
    """
    Matches any domain string against the 20 official KORLANCE domains using:
    1. Exact Name match
    2. Exact Slug match
    3. Alias / Acronym dictionary
    4. Substring / Token overlap match
    """
    if not raw_domain:
        return None
    d_clean = str(raw_domain).strip().lower()
    
    # 1. Exact match on official name
    if d_clean in domains_map:
        return domains_map[d_clean]
    # 2. Exact match on slug
    if d_clean in domains_slug_map:
        return domains_slug_map[d_clean]
    
    # 3. Check alias dictionary
    for slug, aliases in DOMAIN_ALIASES.items():
        if d_clean in aliases:
            if slug in domains_slug_map:
                return domains_slug_map[slug]
    
    # 4. Check if alias in d_clean or d_clean in alias
    for slug, aliases in DOMAIN_ALIASES.items():
        for alias in aliases:
            if len(alias) >= 3 and (alias in d_clean or d_clean in alias):
                if slug in domains_slug_map:
                    return domains_slug_map[slug]

    # 5. Token match
    d_words = set(re.findall(r'\b[a-zA-Z]{3,}\b', d_clean))
    best_match = None
    best_score = 0
    for name, d_obj in domains_map.items():
        name_words = set(re.findall(r'\b[a-zA-Z]{3,}\b', name))
        overlap = len(d_words & name_words)
        if overlap > best_score:
            best_score = overlap
            best_match = d_obj
    
    if best_score >= 1:
        return best_match
        
    return None

def detect_columns_in_row(row_cells):
    """
    Inspects a row of cells and maps candidate column positions:
    'name', 'first_name', 'last_name', 'mobile', 'email', 'domain', 'college'.
    Strips special characters and punctuation to match headers robustly.
    """
    col_map = {}
    for idx, cell in enumerate(row_cells):
        val = str(cell or '').strip().lower()
        if not val:
            continue
        val_clean = re.sub(r'[^a-z0-9\s]', ' ', val).strip()
        words = val_clean.split()
        if not words:
            continue
        
        # Check Name
        if 'name' not in col_map:
            if any(k in val_clean for k in [
                'student name', 'candidate name', 'applicant name', 'full name',
                'name of student', 'name of candidate', 'fullname', 'person name', 'participant name'
            ]) or any(w in ['name', 'candidate', 'student', 'applicant', 'names'] for w in words):
                if not any(w in ['college', 'university', 'institution', 'institute', 'domain', 'course', 'father', 'mother', 'company'] for w in words):
                    col_map['name'] = idx
        
        # First name / Last name
        if 'first' in words and 'name' in words:
            col_map['first_name'] = idx
        elif 'last' in words and 'name' in words:
            col_map['last_name'] = idx

        # Check Mobile / Phone
        if 'mobile' not in col_map:
            if any(k in val_clean for k in [
                'mobile number', 'phone number', 'contact number', 'whatsapp number',
                'mobile no', 'phone no', 'contact no', 'mobile', 'phone', 'contact',
                'whatsapp', 'cell', 'telephone', 'tel', 'ph no', 'ph_no', 'phno', 'mob no', 'mobno', 'mobile_number', 'phone_number'
            ]) or any(w in ['mobile', 'phone', 'contact', 'whatsapp', 'cell', 'telephone', 'ph', 'mob'] for w in words):
                col_map['mobile'] = idx

        # Check Email
        if 'email' not in col_map:
            if any(k in val_clean for k in [
                'email id', 'email address', 'e mail id', 'e mail address', 'student email',
                'candidate email', 'mail id', 'mail address', 'email', 'e mail', 'mail', 'email_id'
            ]) or any(w in ['email', 'mail', 'gmail'] for w in words):
                col_map['email'] = idx

        # Check Domain / Course
        if 'domain' not in col_map:
            if any(k in val_clean for k in [
                'chosen domain', 'selected domain', 'domain chosen', 'applied domain',
                'examination domain', 'domain name', 'domain', 'course chosen',
                'selected course', 'course name', 'course', 'specialization', 'specialisation',
                'technology', 'tech stack', 'stream', 'track', 'branch', 'department',
                'subject', 'program', 'role', 'position', 'area', 'topic', 'applied for'
            ]) or any(w in ['domain', 'course', 'stream', 'track', 'branch', 'technology', 'dept', 'role', 'specialization'] for w in words):
                col_map['domain'] = idx

        # Check College / University
        if 'college' not in col_map:
            if any(k in val_clean for k in [
                'college name', 'college university', 'university name', 'degree college',
                'institution name', 'institute name', 'engineering college', 'engg college',
                'college', 'university', 'institution', 'institute', 'campus', 'school', 'academy', 'clg', 'univ'
            ]) or any(w in ['college', 'university', 'institution', 'institute', 'campus', 'school', 'clg', 'univ'] for w in words):
                col_map['college'] = idx

    return col_map

def read_sheets_and_rows(uploaded_file):
    """
    Reads all sheets and rows from .xlsx, .xlsm, .csv, Google Sheets exports.
    Returns list of (sheet_name, [row1, row2, ...]).
    """
    content = uploaded_file.read()
    if hasattr(uploaded_file, 'seek'):
        uploaded_file.seek(0)
    
    # 1. Try reading as OpenPyXL Excel workbook
    try:
        wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True)
        sheets_data = []
        for s_name in wb.sheetnames:
            sheet = wb[s_name]
            rows = list(sheet.iter_rows(values_only=True))
            if rows and any(any(r) for r in rows):
                sheets_data.append((s_name, rows))
        if sheets_data:
            return sheets_data
    except Exception:
        pass

    # 2. Try reading as CSV / Google Sheets Export with encodings and delimiter sniffing
    for enc in ('utf-8-sig', 'utf-8', 'latin-1', 'cp1252'):
        try:
            text = content.decode(enc)
            lines = [ln for ln in text.splitlines() if ln.strip()]
            if not lines:
                continue
            delimiter = ','
            if '\t' in lines[0]:
                delimiter = '\t'
            elif ';' in lines[0]:
                delimiter = ';'
            elif '|' in lines[0]:
                delimiter = '|'
            
            reader = csv.reader(io.StringIO(text), delimiter=delimiter)
            rows = list(reader)
            if rows:
                return [("Google Sheets / CSV", rows)]
        except Exception:
            continue

    return []

def validate_and_preview_excel_upload(uploaded_file):
    """
    Intelligent batch validation for Excel (.xlsx, .xls) and Google Sheets (.csv):
    1. Automatically detects candidate columns across any sheet and layout (Name, Mobile, Email, Domain).
    2. Scans multiple sheets in a workbook.
    3. Handles header rows situated on any row (rows 1-15).
    4. Fuzzy matches all 20 official domains using aliases, acronyms, and keywords.
    5. Cleans and normalizes phone numbers (handles scientific notation, +91, floats).
    6. Identifies duplicate candidates in-file and against existing database records.
    """
    valid_rows = []
    error_rows = []
    seen_in_file = set()

    ok_file, file_err = validate_uploaded_spreadsheet(uploaded_file)
    if not ok_file:
        return {
            'success': False,
            'error': file_err,
            'valid_rows': [],
            'error_rows': []
        }

    # Pre-cache active domains for fast lookup
    domains_map = {d.name.strip().lower(): d for d in Domain.objects.filter(is_active=True)}
    domains_slug_map = {d.slug.lower(): d for d in Domain.objects.filter(is_active=True)}

    sheets_data = read_sheets_and_rows(uploaded_file)
    if not sheets_data:
        return {
            'success': False,
            'error': "Unable to read spreadsheet. Please ensure the file is a valid Excel (.xlsx, .xls) or Google Sheets / CSV file.",
            'valid_rows': [],
            'error_rows': []
        }

    total_sheets_with_data = 0

    for sheet_name, rows in sheets_data:
        if not rows:
            continue

        # Locate the header row within the first 15 rows of this sheet
        best_col_map = None
        header_idx = None
        best_score = 0

        for r_i in range(min(len(rows), 15)):
            row_cells = rows[r_i]
            if not any(row_cells):
                continue
            col_map = detect_columns_in_row(row_cells)
            has_name = ('name' in col_map) or ('first_name' in col_map)
            score = (1 if has_name else 0) + (1 if 'mobile' in col_map else 0) + (1 if 'email' in col_map else 0) + (1 if 'domain' in col_map else 0) + (1 if 'college' in col_map else 0)
            if score > best_score:
                best_score = score
                best_col_map = col_map
                header_idx = r_i
                if score >= 4:
                    break

        # Check sheet name or file name for domain fallback
        sheet_domain = match_domain_intelligently(sheet_name, domains_map, domains_slug_map)
        file_domain = None
        if hasattr(uploaded_file, 'name') and uploaded_file.name:
            file_domain = match_domain_intelligently(uploaded_file.name, domains_map, domains_slug_map)

        # Fallback: if headers weren't named with 2+ matching keywords, inspect first few data rows
        if best_score < 2 or header_idx is None:
            heuristic_map = {}
            for test_row in rows[:min(5, len(rows))]:
                for c_idx, cell_val in enumerate(test_row):
                    cv = str(cell_val or '').strip()
                    if '@' in cv and '.' in cv and 'email' not in heuristic_map:
                        heuristic_map['email'] = c_idx
                    cleaned_m = clean_mobile_number(cv)
                    if len(cleaned_m) == 10 and 'mobile' not in heuristic_map:
                        heuristic_map['mobile'] = c_idx
                    if match_domain_intelligently(cv, domains_map, domains_slug_map) and 'domain' not in heuristic_map:
                        heuristic_map['domain'] = c_idx
            
            if 'email' in heuristic_map or 'mobile' in heuristic_map:
                for c_idx in range(len(rows[0])):
                    if c_idx not in heuristic_map.values():
                        heuristic_map['name'] = c_idx
                        break
                best_col_map = heuristic_map
                header_idx = -1  # Start parsing from row 0
                best_score = len(heuristic_map)

        if best_score < 2 or header_idx is None:
            continue

        total_sheets_with_data += 1
        name_idx = best_col_map.get('name')
        first_name_idx = best_col_map.get('first_name')
        last_name_idx = best_col_map.get('last_name')
        mobile_idx = best_col_map.get('mobile')
        email_idx = best_col_map.get('email')
        domain_idx = best_col_map.get('domain')
        college_idx = best_col_map.get('college')

        # Iterate data rows following the header
        row_number = header_idx + 1
        for row in rows[header_idx + 1:]:
            row_number += 1
            if not any(row):
                continue

            # 1. Extract Name
            if name_idx is not None and name_idx < len(row):
                raw_name = str(row[name_idx] or '').strip()
            elif first_name_idx is not None and first_name_idx < len(row):
                fn = str(row[first_name_idx] or '').strip()
                ln = str(row[last_name_idx] or '').strip() if (last_name_idx is not None and last_name_idx < len(row)) else ''
                raw_name = f"{fn} {ln}".strip()
            else:
                raw_name = ''

            # 2. Extract Mobile
            if mobile_idx is not None and mobile_idx < len(row):
                raw_mobile = str(row[mobile_idx] or '').strip()
            else:
                raw_mobile = ''
            cleaned_mobile = clean_mobile_number(raw_mobile)

            # 3. Extract Email
            if email_idx is not None and email_idx < len(row):
                raw_email = str(row[email_idx] or '').strip().lower()
            else:
                raw_email = ''

            # 4. Extract Domain
            if domain_idx is not None and domain_idx < len(row):
                raw_domain = str(row[domain_idx] or '').strip()
            else:
                raw_domain = ''

            # 5. Extract College / University
            if college_idx is not None and college_idx < len(row):
                raw_college = str(row[college_idx] or '').strip()
            else:
                raw_college = ''

            row_errors = []

            # Validation 1: Student Name
            if not raw_name or len(raw_name) < 2:
                row_errors.append("Student Name is required.")

            # Validation 2: Email Address
            if not raw_email or not EMAIL_REGEX.match(raw_email):
                row_errors.append(f"Invalid email address: '{raw_email}'.")

            # Validation 3: Mobile Number
            if len(cleaned_mobile) != 10:
                row_errors.append(f"Mobile number must contain exactly 10 digits: '{raw_mobile}'.")

            # Validation 4: Domain Matching
            matched_domain = match_domain_intelligently(raw_domain, domains_map, domains_slug_map)
            if not matched_domain:
                matched_domain = sheet_domain or file_domain
            if not matched_domain:
                if not raw_domain:
                    row_errors.append("Domain / Course is missing.")
                else:
                    row_errors.append(f"Unrecognized domain: '{raw_domain}'. Must match one of 20 official KORLANCE domains.")

            # Validation 5: In-file duplicate check
            file_key = (raw_email, cleaned_mobile)
            if file_key in seen_in_file:
                row_errors.append("Duplicate candidate record within this spreadsheet.")
            seen_in_file.add(file_key)

            # Check if candidate already registered in system (safe update/re-invite)
            is_existing = bool(raw_email and Student.objects.filter(email=raw_email).exists())

            row_data = {
                'row_num': f"{sheet_name}: Row {row_number}" if len(sheets_data) > 1 else f"Row {row_number}",
                'name': raw_name,
                'college': raw_college,
                'mobile': cleaned_mobile if len(cleaned_mobile) == 10 else raw_mobile,
                'email': raw_email,
                'domain_name': matched_domain.name if matched_domain else (raw_domain or "Not Specified"),
                'domain_id': matched_domain.id if matched_domain else None,
                'is_existing': is_existing,
                'errors': row_errors
            }

            if row_errors:
                error_rows.append(row_data)
            else:
                valid_rows.append(row_data)

    if total_sheets_with_data == 0:
        return {
            'success': False,
            'error': (
                "Could not detect required candidate columns in your spreadsheet. "
                "Please ensure your file has headers for Student Name, Mobile Number, Email ID, and Domain / Specialization."
            ),
            'valid_rows': [],
            'error_rows': []
        }

    return {
        'success': True,
        'valid_rows': valid_rows,
        'error_rows': error_rows,
        'total_count': len(valid_rows) + len(error_rows),
        'valid_count': len(valid_rows),
        'error_count': len(error_rows)
    }


def import_validated_students(valid_rows):
    """
    Saves validated student records into database and populates invitation queue log.
    """
    from email_service.models import EmailDeliveryLog
    created_count = 0
    for r in valid_rows:
        domain = Domain.objects.get(id=r['domain_id'])
        student, created = Student.objects.update_or_create(
            email=r['email'],
            defaults={
                'full_name': r['name'],
                'college_name': r.get('college', ''),
                'mobile_number': r['mobile'],
                'domain': domain,
                'source': 'excel_import'
            }
        )
        # Create pending invitation log record so they appear in email invitation log
        if not student.invitation_sent:
            EmailDeliveryLog.objects.get_or_create(
                student=student,
                recipient_email=student.email,
                email_type='invitation',
                defaults={
                    'recipient_name': student.full_name,
                    'subject': f"BLUE ORIGIN Online Assessment Invitation - {domain.name}",
                    'status': 'pending',
                }
            )
        created_count += 1
    return created_count

def clean_excel_text(val):
    """
    Sanitizes text to avoid Excel encoding mojibake and neutralizes spreadsheet formula injection.
    """
    if val is None:
        return ""
    s = str(val)
    cleaned = s.replace("–", "-").replace("—", "-").replace("â€“", "-").replace("â€”", "-").strip()
    return sanitize_spreadsheet_cell(cleaned)

def generate_team_inevitable_report(domain_filter=None, status_filter=None):
    """
    Generates the official master TeamInevitable.xlsx Excel report.
    Contains entire data of all time, month-wise, with all candidate and evaluation attributes:
    - Sheet 1: All Candidates (Master) - Complete all-time records month-wise with Round 1, Round 2, Round 3, Paid, Not Attempted
    - Sheet 2: Month-Wise Summary - Month-by-month performance and registration breakdown
    - Sheet 3: Paid Candidates - Full roster of paid candidates with payment and exam timestamps
    - Sheet 4: Not Attempted - Candidates who registered but have not taken the exam
    - Sheet 5: Round 1 Assessment Roster - Evaluated scores, percentages, and categories
    - Sheet 6: Round 2 Technical & Personal - Interview candidates with Google Meet links & 15-min slots
    - Sheet 7: Round 3 Telephonic Interviews - Final telephonic calling sheet with target phone numbers
    """
    wb = openpyxl.Workbook()

    # Styling Palettes
    purple_fill = PatternFill(start_color="5213B3", end_color="5213B3", fill_type="solid")
    dark_purple_fill = PatternFill(start_color="400C92", end_color="400C92", fill_type="solid")
    emerald_fill = PatternFill(start_color="059669", end_color="059669", fill_type="solid")
    amber_fill = PatternFill(start_color="D97706", end_color="D97706", fill_type="solid")
    navy_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    alt_row_fill = PatternFill(start_color="F8F7FC", end_color="F8F7FC", fill_type="solid")
    white_fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")

    font_banner_title = Font(name="Arial", size=15, bold=True, color="5213B3")
    font_banner_sub = Font(name="Arial", size=10, bold=True, color="400C92")
    font_meta = Font(name="Arial", size=9, italic=True, color="6B7280")
    font_header = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    font_body = Font(name="Arial", size=9, color="1F2937")
    font_body_bold = Font(name="Arial", size=9, bold=True, color="1F2937")

    border_thin = Border(
        left=Side(style='thin', color='E5E7EB'),
        right=Side(style='thin', color='E5E7EB'),
        top=Side(style='thin', color='E5E7EB'),
        bottom=Side(style='thin', color='E5E7EB')
    )

    # Query all students of all time with relations
    students_qs = Student.objects.select_related('domain').prefetch_related('results', 'exam_attempts', 'proctoring_logs').all()

    if domain_filter:
        students_qs = students_qs.filter(domain__slug=domain_filter)

    all_students = list(students_qs.order_by('-created_at'))

    # Group month-wise
    month_data = {}
    for s in all_students:
        m_key = s.created_at.strftime('%b %Y')
        if m_key not in month_data:
            month_data[m_key] = []
        month_data[m_key].append(s)

    now_str = timezone.now().strftime('%d-%b-%Y %I:%M:%S %p')

    # ==================== SHEET 1: All Candidates (Master) ====================
    ws_master = wb.active
    ws_master.title = "All Candidates (Master)"
    ws_master.views.sheetView[0].showGridLines = True

    ws_master.merge_cells("A1:AF1")
    ws_master["A1"] = "BLUE ORIGIN PRIVATE LIMITED"
    ws_master["A1"].font = font_banner_title
    ws_master["A1"].alignment = Alignment(horizontal="center", vertical="center")

    ws_master.merge_cells("A2:AF2")
    ws_master["A2"] = "TEAM INEVITABLE - MASTER CANDIDATE & ASSESSMENT LIFECYCLE RECRUITMENT DATABASE"
    ws_master["A2"].font = font_banner_sub
    ws_master["A2"].alignment = Alignment(horizontal="center", vertical="center")

    ws_master.merge_cells("A3:AF3")
    ws_master["A3"] = f"Tagline: BUILD TODAY, LEAD TOMORROW. | Report Name: TeamInevitable.xlsx | Scope: Entire Data (All Time, Month-Wise) | Generated: {now_str}"
    ws_master["A3"].font = font_meta
    ws_master["A3"].alignment = Alignment(horizontal="center", vertical="center")

    ws_master.row_dimensions[1].height = 24
    ws_master.row_dimensions[2].height = 20
    ws_master.row_dimensions[3].height = 18

    master_headers = [
        "#",
        "Month",
        "Student Name",
        "College / University",
        "Mobile Number",
        "Email ID",
        "Selected Domain",
        "Registration Date & Time",
        "Fee Payment Status",
        "Payment Date & Time",
        "Examination Status",
        "Exam Submission Date & Time",
        "R1 Total MCQs",
        "R1 Correct Answers",
        "R1 Incorrect Answers",
        "R1 Unanswered Questions",
        "R1 Score (Marks / 60)",
        "R1 Percentage",
        "R1 Performance Category",
        "R1 Status",
        "R2 Interview Type",
        "R2 Invitation Status",
        "R2 Scheduled Date",
        "R2 Time Slot",
        "R2 Google Meet Link",
        "R3 Stage Status",
        "R3 Scheduled Call Date",
        "R3 Scheduled Call Window",
        "R3 Calling Target Number",
        "R3 Mode",
        "Proctoring Warnings",
        "Interviewer Remarks & Notes"
    ]

    header_row = 5
    ws_master.row_dimensions[header_row].height = 26
    for col_num, h_text in enumerate(master_headers, 1):
        cell = ws_master.cell(row=header_row, column=col_num)
        cell.value = h_text
        cell.font = font_header
        cell.fill = purple_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border_thin

    cur_row = 6
    for idx, s in enumerate(all_students, 1):
        res = s.results.first()
        attempt = s.exam_attempts.first()
        m_str = s.created_at.strftime('%b %Y')

        clean_mob = s.mobile_number.strip() if s.mobile_number else ""
        mob_formatted = f"+91 {clean_mob}" if clean_mob and not clean_mob.startswith('+') else (clean_mob or "-")

        fee_status = "Paid Already" if s.is_paid else "Free Candidate"
        pay_date = s.paid_at.strftime('%d-%b-%Y %I:%M %p') if (hasattr(s, 'paid_at') and s.paid_at) else (s.created_at.strftime('%d-%b-%Y %I:%M %p') if s.is_paid else "-")

        if res:
            exam_status = "Completed"
            sub_date = res.created_at.strftime('%d-%b-%Y %I:%M %p')
            t_mcq = res.total_questions
            c_ans = res.correct_answers
            i_ans = res.incorrect_answers
            u_ans = res.unanswered_questions
            score_val = f"{res.total_marks_obtained} / 60"
            pct_val = f"{res.percentage}%"
            cat_val = res.performance_category or f"Category {res.category_code}"
            r1_status = "Cleared" if res.total_marks_obtained >= 24 else "Failed"
        elif attempt:
            exam_status = "In Progress" if attempt.status == 'in_progress' else attempt.get_status_display()
            sub_date = attempt.started_at.strftime('%d-%b-%Y %I:%M %p')
            t_mcq = 30
            c_ans = i_ans = u_ans = score_val = pct_val = "-"
            cat_val = "Under Assessment"
            r1_status = "In Progress"
        else:
            exam_status = "Not Attempted"
            sub_date = "-"
            t_mcq = 30
            c_ans = i_ans = u_ans = score_val = pct_val = "-"
            cat_val = "Not Attempted"
            r1_status = "Not Attempted"

        if status_filter:
            if status_filter == 'completed' and exam_status != 'Completed':
                continue
            elif status_filter == 'pending' and exam_status == 'Completed':
                continue

        r2_type = s.domain.interview_type
        r2_status = "Invited" if s.round2_sent else ("Shortlisted" if res else "Pending")
        r2_date = s.interview_date.strftime('%d-%b-%Y') if (s.interview_date and s.round2_sent) else "-"
        r2_slot = s.interview_time_slot if (s.interview_time_slot and s.round2_sent) else "-"
        r2_meet = s.interview_meeting_link or "-"

        r3_status = "Invited" if s.round3_sent else ("Shortlisted / Ready for Call" if res else "Pending")
        r3_date = s.interview_date.strftime('%d-%b-%Y') if s.interview_date else "-"
        r3_slot = s.interview_time_slot if s.interview_time_slot else "-"

        proct_count = s.proctoring_logs.count() if hasattr(s, 'proctoring_logs') else 0

        row_vals = [
            idx,
            m_str,
            clean_excel_text(s.full_name),
            clean_excel_text(s.college_name or "-"),
            mob_formatted,
            clean_excel_text(s.email),
            clean_excel_text(s.domain.name),
            s.created_at.strftime('%d-%b-%Y %I:%M %p'),
            fee_status,
            pay_date,
            exam_status,
            sub_date,
            t_mcq,
            c_ans,
            i_ans,
            u_ans,
            score_val,
            pct_val,
            cat_val,
            r1_status,
            clean_excel_text(r2_type),
            r2_status,
            r2_date,
            r2_slot,
            clean_excel_text(r2_meet),
            r3_status,
            r3_date,
            r3_slot,
            mob_formatted,
            "Direct Telephonic Voice Call",
            proct_count,
            ""
        ]

        r_fill = alt_row_fill if (idx % 2 == 0) else white_fill
        ws_master.row_dimensions[cur_row].height = 20
        for c_idx, val in enumerate(row_vals, 1):
            c = ws_master.cell(row=cur_row, column=c_idx, value=val)
            c.font = font_body
            c.fill = r_fill
            c.border = border_thin
            if c_idx in (1, 2, 9, 11, 13, 14, 15, 16, 17, 18, 20, 22, 23, 24, 26, 27, 28, 30, 31):
                c.alignment = Alignment(horizontal="center", vertical="center")
            else:
                c.alignment = Alignment(horizontal="left", vertical="center")

            if c_idx == 9 and val == "Paid Already":
                c.font = Font(name="Arial", size=9, bold=True, color="059669")
            elif c_idx == 11 and val == "Completed":
                c.font = Font(name="Arial", size=9, bold=True, color="059669")
            elif c_idx == 11 and val == "Not Attempted":
                c.font = Font(name="Arial", size=9, bold=True, color="D97706")
            elif c_idx == 19:
                if "Category 1" in str(val):
                    c.font = Font(name="Arial", size=9, bold=True, color="059669")
                elif "Category 2" in str(val):
                    c.font = Font(name="Arial", size=9, bold=True, color="2563EB")
                elif "Category 3" in str(val):
                    c.font = Font(name="Arial", size=9, bold=True, color="D97706")

        cur_row += 1

    for col in ws_master.columns:
        max_l = 0
        col_letter = get_column_letter(col[0].column)
        for c in col:
            if c.row > 4 and c.value:
                max_l = max(max_l, len(str(c.value)))
        ws_master.column_dimensions[col_letter].width = max(max_l + 3, 12)

    # ==================== SHEET 2: Month-Wise Summary ====================
    ws_month = wb.create_sheet(title="Month-Wise Summary")
    ws_month.views.sheetView[0].showGridLines = True

    ws_month.merge_cells("A1:N1")
    ws_month["A1"] = "BLUE ORIGIN PRIVATE LIMITED"
    ws_month["A1"].font = font_banner_title
    ws_month["A1"].alignment = Alignment(horizontal="center", vertical="center")

    ws_month.merge_cells("A2:N2")
    ws_month["A2"] = "MONTH-WISE CANDIDATE ENROLLMENT, FEE STATUS & ASSESSMENT EVALUATION BREAKDOWN"
    ws_month["A2"].font = font_banner_sub
    ws_month["A2"].alignment = Alignment(horizontal="center", vertical="center")

    ws_month.row_dimensions[1].height = 24
    ws_month.row_dimensions[2].height = 20

    m_headers = [
        "#",
        "Month & Year",
        "Total Registered",
        "Paid Candidates",
        "Free Candidates",
        "Exam Completed",
        "In Progress",
        "Not Attempted",
        "Category 1 (Excellent)",
        "Category 2 (Good)",
        "Category 3 (Needs Imp.)",
        "Round 2 Shortlisted",
        "Round 3 Shortlisted",
        "Completion Rate (%)"
    ]

    m_header_row = 4
    ws_month.row_dimensions[m_header_row].height = 26
    for col_num, h_text in enumerate(m_headers, 1):
        cell = ws_month.cell(row=m_header_row, column=col_num, value=h_text)
        cell.font = font_header
        cell.fill = emerald_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border_thin

    m_row = 5
    for idx, (m_key, m_students) in enumerate(month_data.items(), 1):
        total_m = len(m_students)
        paid_m = sum(1 for s in m_students if s.is_paid)
        free_m = total_m - paid_m
        comp_m = sum(1 for s in m_students if s.results.exists())
        prog_m = sum(1 for s in m_students if not s.results.exists() and s.exam_attempts.filter(status='in_progress').exists())
        not_att_m = total_m - comp_m - prog_m
        cat1_m = sum(1 for s in m_students if s.results.filter(category_code=1).exists())
        cat2_m = sum(1 for s in m_students if s.results.filter(category_code=2).exists())
        cat3_m = sum(1 for s in m_students if s.results.filter(category_code=3).exists())
        r2_m = comp_m
        r3_m = comp_m
        rate_m = f"{round((comp_m / total_m) * 100, 1)}%" if total_m else "0%"

        vals = [
            idx, m_key, total_m, paid_m, free_m, comp_m, prog_m, not_att_m,
            cat1_m, cat2_m, cat3_m, r2_m, r3_m, rate_m
        ]
        r_fill = alt_row_fill if (idx % 2 == 0) else white_fill
        ws_month.row_dimensions[m_row].height = 20
        for c_idx, val in enumerate(vals, 1):
            c = ws_month.cell(row=m_row, column=c_idx, value=val)
            c.font = font_body
            c.fill = r_fill
            c.border = border_thin
            c.alignment = Alignment(horizontal="center", vertical="center")
            if c_idx in (3, 4, 6):
                c.font = font_body_bold
        m_row += 1

    for col in ws_month.columns:
        max_l = 0
        col_letter = get_column_letter(col[0].column)
        for c in col:
            if c.row > 3 and c.value:
                max_l = max(max_l, len(str(c.value)))
        ws_month.column_dimensions[col_letter].width = max(max_l + 3, 14)

    # ==================== SHEET 3: Paid Candidates ====================
    ws_paid = wb.create_sheet(title="Paid Candidates")
    ws_paid.views.sheetView[0].showGridLines = True
    ws_paid.merge_cells("A1:L1")
    ws_paid["A1"] = "BLUE ORIGIN PRIVATE LIMITED - VERIFIED PAID CANDIDATES ROSTER"
    ws_paid["A1"].font = font_banner_title
    ws_paid["A1"].alignment = Alignment(horizontal="center", vertical="center")

    paid_headers = [
        "#", "Month", "Candidate Name", "College / University", "Mobile Number", "Email ID",
        "Domain", "Payment Date & Time", "Registration Date & Time", "Exam Status", "R1 Score", "Category"
    ]
    ws_paid.row_dimensions[4].height = 24
    for col_num, h_text in enumerate(paid_headers, 1):
        cell = ws_paid.cell(row=4, column=col_num, value=h_text)
        cell.font = font_header
        cell.fill = emerald_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border_thin

    p_row = 5
    paid_candidates = [s for s in all_students if s.is_paid]
    for idx, s in enumerate(paid_candidates, 1):
        res = s.results.first()
        clean_mob = s.mobile_number.strip() if s.mobile_number else ""
        mob_formatted = f"+91 {clean_mob}" if clean_mob and not clean_mob.startswith('+') else (clean_mob or "-")
        pay_dt = s.payment_date.strftime('%d-%b-%Y %I:%M %p') if (hasattr(s, 'payment_date') and s.payment_date) else s.created_at.strftime('%d-%b-%Y %I:%M %p')
        score_val = f"{res.total_marks_obtained}/60" if res else "-"
        cat_val = res.performance_category if res else "Pending Exam"
        ex_st = "Auto-Submitted" if (s.exam_status == 'auto_submitted') else ("Completed" if res else ("In Progress" if s.exam_status == 'in_progress' else "Not Attempted"))
        vals = [
            idx, s.created_at.strftime('%b %Y'), s.full_name, s.college_name or "-",
            mob_formatted, s.email, s.domain.name, pay_dt,
            s.created_at.strftime('%d-%b-%Y %I:%M %p'), ex_st, score_val, cat_val
        ]
        r_fill = alt_row_fill if (idx % 2 == 0) else white_fill
        ws_paid.row_dimensions[p_row].height = 20
        for c_idx, val in enumerate(vals, 1):
            c = ws_paid.cell(row=p_row, column=c_idx, value=val)
            c.font = font_body
            c.fill = r_fill
            c.border = border_thin
            c.alignment = Alignment(horizontal="center" if c_idx in (1, 2, 8, 9, 10, 11) else "left", vertical="center")
        p_row += 1

    for col in ws_paid.columns:
        max_l = max(len(str(c.value or '')) for c in col if c.row > 3)
        ws_paid.column_dimensions[get_column_letter(col[0].column)].width = max(max_l + 3, 13)

    # ==================== SHEET 4: Not Attempted Candidates ====================
    ws_not = wb.create_sheet(title="Not Attempted")
    ws_not.views.sheetView[0].showGridLines = True
    ws_not.merge_cells("A1:J1")
    ws_not["A1"] = "BLUE ORIGIN PRIVATE LIMITED - NOT ATTEMPTED CANDIDATES ROSTER"
    ws_not["A1"].font = font_banner_title
    ws_not["A1"].alignment = Alignment(horizontal="center", vertical="center")

    not_headers = [
        "#", "Month", "Candidate Name", "College / University", "Mobile Number", "Email ID",
        "Domain", "Registration Date & Time", "Fee Status", "Invitation Sent"
    ]
    ws_not.row_dimensions[4].height = 24
    for col_num, h_text in enumerate(not_headers, 1):
        cell = ws_not.cell(row=4, column=col_num, value=h_text)
        cell.font = font_header
        cell.fill = amber_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border_thin

    n_row = 5
    not_attempted_candidates = [s for s in all_students if not s.results.exists()]
    for idx, s in enumerate(not_attempted_candidates, 1):
        clean_mob = s.mobile_number.strip() if s.mobile_number else ""
        mob_formatted = f"+91 {clean_mob}" if clean_mob and not clean_mob.startswith('+') else (clean_mob or "-")
        vals = [
            idx, s.created_at.strftime('%b %Y'), s.full_name, s.college_name or "-",
            mob_formatted, s.email, s.domain.name, s.created_at.strftime('%d-%b-%Y %I:%M %p'),
            "Paid" if s.is_paid else "Free", "Yes" if s.invitation_sent else "No"
        ]
        r_fill = alt_row_fill if (idx % 2 == 0) else white_fill
        ws_not.row_dimensions[n_row].height = 20
        for c_idx, val in enumerate(vals, 1):
            c = ws_not.cell(row=n_row, column=c_idx, value=val)
            c.font = font_body
            c.fill = r_fill
            c.border = border_thin
            c.alignment = Alignment(horizontal="center" if c_idx in (1, 2, 8, 9, 10) else "left", vertical="center")
        n_row += 1

    for col in ws_not.columns:
        max_l = max(len(str(c.value or '')) for c in col if c.row > 3)
        ws_not.column_dimensions[get_column_letter(col[0].column)].width = max(max_l + 3, 13)

    # ==================== SHEET 5: Round 1 Assessment Roster ====================
    ws_r1 = wb.create_sheet(title="Round 1 Assessment")
    ws_r1.views.sheetView[0].showGridLines = True
    ws_r1.merge_cells("A1:L1")
    ws_r1["A1"] = "BLUE ORIGIN PRIVATE LIMITED - ROUND 1 ONLINE ASSESSMENT RESULTS"
    ws_r1["A1"].font = font_banner_title
    ws_r1["A1"].alignment = Alignment(horizontal="center", vertical="center")

    r1_headers = [
        "#", "Candidate Name", "College / University", "Mobile Number", "Domain",
        "Assessment Date", "Correct", "Incorrect", "Unanswered", "Score (/60)", "Percentage", "Category"
    ]
    ws_r1.row_dimensions[4].height = 24
    for col_num, h_text in enumerate(r1_headers, 1):
        cell = ws_r1.cell(row=4, column=col_num, value=h_text)
        cell.font = font_header
        cell.fill = purple_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border_thin

    r1_row = 5
    evaluated_candidates = [s for s in all_students if s.results.exists()]
    for idx, s in enumerate(evaluated_candidates, 1):
        res = s.results.first()
        clean_mob = s.mobile_number.strip() if s.mobile_number else ""
        mob_formatted = f"+91 {clean_mob}" if clean_mob and not clean_mob.startswith('+') else (clean_mob or "-")
        vals = [
            idx, s.full_name, s.college_name or "-", mob_formatted, s.domain.name,
            res.created_at.strftime('%d-%b-%Y %I:%M %p'), res.correct_answers,
            res.incorrect_answers, res.unanswered_questions, res.total_marks_obtained,
            f"{res.percentage}%", res.performance_category
        ]
        r_fill = alt_row_fill if (idx % 2 == 0) else white_fill
        ws_r1.row_dimensions[r1_row].height = 20
        for c_idx, val in enumerate(vals, 1):
            c = ws_r1.cell(row=r1_row, column=c_idx, value=val)
            c.font = font_body
            c.fill = r_fill
            c.border = border_thin
            c.alignment = Alignment(horizontal="center" if c_idx in (1, 6, 7, 8, 9, 10, 11) else "left", vertical="center")
        r1_row += 1

    for col in ws_r1.columns:
        max_l = max(len(str(c.value or '')) for c in col if c.row > 3)
        ws_r1.column_dimensions[get_column_letter(col[0].column)].width = max(max_l + 3, 13)

    # ==================== SHEET 6: Round 2 Technical & Personal ====================
    ws_r2 = wb.create_sheet(title="Round 2 Interviews")
    ws_r2.views.sheetView[0].showGridLines = True
    ws_r2.merge_cells("A1:K1")
    ws_r2["A1"] = "BLUE ORIGIN PRIVATE LIMITED - ROUND 2 TECHNICAL & PERSONAL INTERVIEWS"
    ws_r2["A1"].font = font_banner_title
    ws_r2["A1"].alignment = Alignment(horizontal="center", vertical="center")

    r2_headers = [
        "#", "Candidate Name", "College / University", "Mobile Number", "Domain",
        "Interview Type", "Google Meet Link", "Scheduled Date", "Time Slot (15 Mins)", "R1 Score", "Status"
    ]
    ws_r2.row_dimensions[4].height = 24
    for col_num, h_text in enumerate(r2_headers, 1):
        cell = ws_r2.cell(row=4, column=col_num, value=h_text)
        cell.font = font_header
        cell.fill = dark_purple_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border_thin

    r2_row = 5
    for idx, s in enumerate(evaluated_candidates, 1):
        res = s.results.first()
        clean_mob = s.mobile_number.strip() if s.mobile_number else ""
        mob_formatted = f"+91 {clean_mob}" if clean_mob and not clean_mob.startswith('+') else (clean_mob or "-")
        r2_date = s.interview_date.strftime('%d-%b-%Y') if (s.interview_date and s.round2_sent) else "-"
        r2_slot = s.interview_time_slot if (s.interview_time_slot and s.round2_sent) else "-"
        vals = [
            idx, s.full_name, s.college_name or "-", mob_formatted, s.domain.name,
            s.domain.interview_type, s.interview_meeting_link or "-", r2_date, r2_slot,
            f"{res.total_marks_obtained}/60", "Invited" if s.round2_sent else "Shortlisted"
        ]
        r_fill = alt_row_fill if (idx % 2 == 0) else white_fill
        ws_r2.row_dimensions[r2_row].height = 20
        for c_idx, val in enumerate(vals, 1):
            c = ws_r2.cell(row=r2_row, column=c_idx, value=val)
            c.font = font_body
            c.fill = r_fill
            c.border = border_thin
            c.alignment = Alignment(horizontal="center" if c_idx in (1, 8, 9, 10, 11) else "left", vertical="center")
        r2_row += 1

    for col in ws_r2.columns:
        max_l = max(len(str(c.value or '')) for c in col if c.row > 3)
        ws_r2.column_dimensions[get_column_letter(col[0].column)].width = max(max_l + 3, 13)

    # ==================== SHEET 7: Round 3 Telephonic Interviews ====================
    ws_r3 = wb.create_sheet(title="Round 3 Telephonic")
    ws_r3.views.sheetView[0].showGridLines = True
    ws_r3.merge_cells("A1:K1")
    ws_r3["A1"] = "BLUE ORIGIN PRIVATE LIMITED - ROUND 3 TELEPHONIC FINAL DISCUSSIONS"
    ws_r3["A1"].font = font_banner_title
    ws_r3["A1"].alignment = Alignment(horizontal="center", vertical="center")

    r3_headers = [
        "#", "Candidate Name", "College / University", "Target Mobile (+91)", "Domain",
        "Mode of Discussion", "Scheduled Call Date", "Scheduled Call Window", "R1 Score", "Status", "Interviewer Remarks"
    ]
    ws_r3.row_dimensions[4].height = 24
    for col_num, h_text in enumerate(r3_headers, 1):
        cell = ws_r3.cell(row=4, column=col_num, value=h_text)
        cell.font = font_header
        cell.fill = amber_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border_thin

    r3_row = 5
    for idx, s in enumerate(evaluated_candidates, 1):
        res = s.results.first()
        clean_mob = s.mobile_number.strip() if s.mobile_number else ""
        mob_formatted = f"+91 {clean_mob}" if clean_mob and not clean_mob.startswith('+') else (clean_mob or "-")
        r3_date = s.interview_date.strftime('%d-%b-%Y') if s.interview_date else "-"
        r3_slot = s.interview_time_slot if s.interview_time_slot else "-"
        vals = [
            idx, s.full_name, s.college_name or "-", mob_formatted, s.domain.name,
            "Direct Telephonic Voice Call", r3_date, r3_slot,
            f"{res.total_marks_obtained}/60", "Invited" if s.round3_sent else "Ready for Call", ""
        ]
        r_fill = alt_row_fill if (idx % 2 == 0) else white_fill
        ws_r3.row_dimensions[r3_row].height = 20
        for c_idx, val in enumerate(vals, 1):
            c = ws_r3.cell(row=r3_row, column=c_idx, value=val)
            c.font = font_body
            c.fill = r_fill
            c.border = border_thin
            c.alignment = Alignment(horizontal="center" if c_idx in (1, 6, 7, 8, 9, 10) else "left", vertical="center")
        r3_row += 1

    for col in ws_r3.columns:
        max_l = max(len(str(c.value or '')) for c in col if c.row > 3)
        ws_r3.column_dimensions[get_column_letter(col[0].column)].width = max(max_l + 3, 13)

    # Ensure export directory exists & save as TeamInevitable.xlsx
    report_dir = get_private_exports_dir()
    filename = "TeamInevitable.xlsx"
    filepath = os.path.join(report_dir, filename)

    wb.save(filepath)
    return filepath


def generate_consolidated_report(domain_filter=None, status_filter=None):
    """
    Backwards-compatible consolidated report generator.
    Produces the comprehensive TeamInevitable.xlsx report.
    """
    return generate_team_inevitable_report(domain_filter=domain_filter, status_filter=status_filter)

def generate_google_sheets_csv(domain_filter="", status_filter=""):
    """
    Generates a CSV string formatted for immediate 1-click import into Google Sheets.
    Contains the exact required attributes:
    Name, Phone Number, Email ID, Domain Chosen, Marks Obtained, Category.
    """
    import io
    import csv

    output = io.StringIO()
    writer = csv.writer(output)
    
    # 7 attributes including College / University
    writer.writerow([
        "Full Name",
        "College / University",
        "Phone Number",
        "Email ID",
        "Domain Chosen",
        "Marks Obtained (/60)",
        "Category"
    ])

    students_qs = Student.objects.select_related('domain').prefetch_related('results').all()
    if domain_filter:
        students_qs = students_qs.filter(domain__slug=domain_filter)

    students_list = list(students_qs)
    students_list.sort(key=lambda s: 0 if s.results.exists() else 1)

    for s in students_list:
        res = s.results.first()
        if status_filter == 'completed' and not res:
            continue
        if status_filter == 'pending' and res:
            continue

        marks_text = f"{res.total_marks_obtained}/60 ({res.percentage}%)" if res else "Pending"
        cat_text = clean_excel_text(res.performance_category) if res else "Not Evaluated"

        writer.writerow([
            sanitize_spreadsheet_cell(s.full_name),
            sanitize_spreadsheet_cell(s.college_name or "-"),
            sanitize_spreadsheet_cell(s.mobile_number),
            sanitize_spreadsheet_cell(s.email),
            sanitize_spreadsheet_cell(s.domain.name),
            sanitize_spreadsheet_cell(marks_text),
            sanitize_spreadsheet_cell(cat_text),
        ])

    return '\ufeff' + output.getvalue()

def generate_day_sheet_report(target_date=None):
    """
    Generates a specialized Excel spreadsheet of candidates who attempted or completed the examination
    for a specific day (default: today).
    Returns (filepath, count).
    """
    from django.db.models import Q
    from datetime import date as dt_date

    if target_date is None:
        day = timezone.localdate()
    elif isinstance(target_date, str):
        try:
            day = datetime.strptime(str(target_date)[:10], '%Y-%m-%d').date()
        except ValueError:
            day = timezone.localdate()
    elif isinstance(target_date, dt_date):
        day = target_date
    else:
        day = timezone.localdate()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Day Report {day.strftime('%d-%b')}"

    # Corporate Styling Palette
    purple_fill = PatternFill(start_color="5213B3", end_color="5213B3", fill_type="solid")
    alt_row_fill = PatternFill(start_color="F8F7FC", end_color="F8F7FC", fill_type="solid")
    white_fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")

    font_title = Font(name="Arial", size=15, bold=True, color="5213B3")
    font_tagline = Font(name="Arial", size=10, bold=True, color="400C92")
    font_meta = Font(name="Arial", size=9, italic=True, color="777184")
    font_header = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    font_body = Font(name="Arial", size=9, color="211A2E")

    border_thin = Border(
        left=Side(style='thin', color='E6E1F2'),
        right=Side(style='thin', color='E6E1F2'),
        top=Side(style='thin', color='E6E1F2'),
        bottom=Side(style='thin', color='E6E1F2')
    )

    # 1. Company Banner Header
    ws.merge_cells("A1:L1")
    ws["A1"] = "BLUE ORIGIN PRIVATE LIMITED"
    ws["A1"].font = font_title
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")

    ws.merge_cells("A2:L2")
    ws["A2"] = f"EXAMINATION DAY SHEET REPORT | DATE: {day.strftime('%d-%b-%Y')}"
    ws["A2"].font = font_tagline
    ws["A2"].alignment = Alignment(horizontal="center", vertical="center")

    ws.merge_cells("A3:L3")
    ws["A3"] = f"Tagline: BUILD TODAY, LEAD TOMORROW. | Report Generated: {timezone.now().strftime('%d-%b-%Y %H:%M:%S')}"
    ws["A3"].font = font_meta
    ws["A3"].alignment = Alignment(horizontal="center", vertical="center")

    ws.row_dimensions[1].height = 24
    ws.row_dimensions[2].height = 20
    ws.row_dimensions[3].height = 18

    # 2. Table Headers
    headers = [
        "Candidate Name",
        "College / University",
        "Mobile Number",
        "Email ID",
        "Domain Chosen",
        "Examination Status",
        "Attempt Time",
        "Marks Obtained (/60)",
        "Percentage",
        "Performance Category",
        "Correct Answers",
        "Proctoring Alerts"
    ]

    header_row = 5
    ws.row_dimensions[header_row].height = 26

    for col_num, h_text in enumerate(headers, 1):
        cell = ws.cell(row=header_row, column=col_num)
        cell.value = h_text
        cell.font = font_header
        cell.fill = purple_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border_thin

    # 3. Query all candidates who attempted or completed on this day
    students_day = Student.objects.filter(
        Q(exam_attempts__started_at__date=day) |
        Q(exam_attempts__submitted_at__date=day) |
        Q(results__created_at__date=day)
    ).select_related('domain').prefetch_related('results', 'exam_attempts', 'proctoring_logs').distinct().order_by('-id')

    current_row = 6
    count = 0

    for s in students_day:
        res = s.results.first()
        attempt = s.exam_attempts.first()
        incidents_count = s.proctoring_logs.count()

        if res:
            status = "Completed"
            attempt_time = res.created_at.strftime("%I:%M %p")
            marks = res.total_marks_obtained
            percentage = f"{res.percentage}%"
            category = clean_excel_text(res.performance_category)
            correct = f"{res.correct_answers}/{res.total_questions}"
        elif attempt:
            status = "In Progress" if attempt.status == 'in_progress' else attempt.get_status_display()
            attempt_time = attempt.started_at.strftime("%I:%M %p")
            marks = "In Progress"
            percentage = "-"
            category = "Under Assessment"
            correct = "-"
        else:
            continue

        count += 1
        row_values = [
            clean_excel_text(s.full_name),
            clean_excel_text(s.college_name or "-"),
            clean_excel_text(s.mobile_number),
            clean_excel_text(s.email),
            clean_excel_text(s.domain.name),
            status,
            attempt_time,
            marks,
            percentage,
            category,
            correct,
            incidents_count
        ]

        row_fill = alt_row_fill if (current_row % 2 == 0) else white_fill
        ws.row_dimensions[current_row].height = 20

        for col_num, val in enumerate(row_values, 1):
            cell = ws.cell(row=current_row, column=col_num)
            cell.value = val
            cell.font = font_body
            cell.fill = row_fill
            cell.border = border_thin

            if col_num in (6, 7, 8, 9, 10, 11, 12):
                cell.alignment = Alignment(horizontal="center", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")

            if "Category 1" in str(val):
                cell.font = Font(name="Arial", size=9, bold=True, color="059669")
            elif "Category 2" in str(val):
                cell.font = Font(name="Arial", size=9, bold=True, color="2563EB")
            elif "Category 3" in str(val):
                cell.font = Font(name="Arial", size=9, bold=True, color="D97706")

        current_row += 1

    # 4. Auto-fit column widths
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.row > 4 and cell.value:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

    # 5. Save report file
    report_dir = get_private_exports_dir()
    day_code = day.strftime('%d-%m-%Y')
    filename = f"Round1_Day_Sheet_{day_code}.xlsx"
    filepath = os.path.join(report_dir, filename)
    wb.save(filepath)

    return filepath, count

def generate_month_report(target_year=None, target_month=None):
    """
    Generates a comprehensive monthly Excel report containing:
    All candidates who attempted or completed the examination in a specific month.
    Returns (filepath, count).
    """
    from django.db.models import Q
    today = timezone.localdate()

    year = int(target_year) if target_year else today.year
    month = int(target_month) if target_month else today.month
    month_label = datetime(year, month, 1).strftime('%B %Y')

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"{month_label[:8]} Candidates"

    # Corporate Styling Palette
    purple_fill = PatternFill(start_color="5213B3", end_color="5213B3", fill_type="solid")
    alt_row_fill = PatternFill(start_color="F8F7FC", end_color="F8F7FC", fill_type="solid")
    white_fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")

    font_title = Font(name="Arial", size=15, bold=True, color="5213B3")
    font_tagline = Font(name="Arial", size=10, bold=True, color="400C92")
    font_meta = Font(name="Arial", size=9, italic=True, color="777184")
    font_header = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    font_body = Font(name="Arial", size=9, color="211A2E")

    border_thin = Border(
        left=Side(style='thin', color='E6E1F2'),
        right=Side(style='thin', color='E6E1F2'),
        top=Side(style='thin', color='E6E1F2'),
        bottom=Side(style='thin', color='E6E1F2')
    )

    # 1. Company Banner Header
    ws.merge_cells("A1:L1")
    ws["A1"] = "BLUE ORIGIN PRIVATE LIMITED"
    ws["A1"].font = font_title
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")

    ws.merge_cells("A2:L2")
    ws["A2"] = f"MONTHLY ASSESSMENT REPORT | MONTH: {month_label.upper()}"
    ws["A2"].font = font_tagline
    ws["A2"].alignment = Alignment(horizontal="center", vertical="center")

    ws.merge_cells("A3:L3")
    ws["A3"] = f"Tagline: BUILD TODAY, LEAD TOMORROW. | Report Generated: {timezone.now().strftime('%d-%b-%Y %H:%M:%S')}"
    ws["A3"].font = font_meta
    ws["A3"].alignment = Alignment(horizontal="center", vertical="center")

    ws.row_dimensions[1].height = 24
    ws.row_dimensions[2].height = 20
    ws.row_dimensions[3].height = 18

    # 2. Table Headers
    headers = [
        "Candidate Name",
        "College / University",
        "Mobile Number",
        "Email ID",
        "Domain Chosen",
        "Examination Status",
        "Date & Time",
        "Marks Obtained (/60)",
        "Percentage",
        "Performance Category",
        "Correct Answers",
        "Proctoring Alerts"
    ]

    header_row = 5
    ws.row_dimensions[header_row].height = 26

    for col_num, h_text in enumerate(headers, 1):
        cell = ws.cell(row=header_row, column=col_num)
        cell.value = h_text
        cell.font = font_header
        cell.fill = purple_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border_thin

    # 3. Query all candidates in this month
    students_month = Student.objects.filter(
        Q(exam_attempts__started_at__year=year, exam_attempts__started_at__month=month) |
        Q(exam_attempts__submitted_at__year=year, exam_attempts__submitted_at__month=month) |
        Q(results__created_at__year=year, results__created_at__month=month)
    ).select_related('domain').prefetch_related('results', 'exam_attempts', 'proctoring_logs').distinct().order_by('-id')

    current_row = 6
    count = 0

    for s in students_month:
        res = s.results.first()
        attempt = s.exam_attempts.first()
        incidents_count = s.proctoring_logs.count()

        if res:
            status = "Completed"
            attempt_time = res.created_at.strftime("%d-%b %I:%M %p")
            marks = res.total_marks_obtained
            percentage = f"{res.percentage}%"
            category = clean_excel_text(res.performance_category)
            correct = f"{res.correct_answers}/{res.total_questions}"
        elif attempt:
            status = "In Progress" if attempt.status == 'in_progress' else attempt.get_status_display()
            attempt_time = attempt.started_at.strftime("%d-%b %I:%M %p")
            marks = "In Progress"
            percentage = "-"
            category = "Under Assessment"
            correct = "-"
        else:
            continue

        count += 1
        row_values = [
            clean_excel_text(s.full_name),
            clean_excel_text(s.college_name or "-"),
            clean_excel_text(s.mobile_number),
            clean_excel_text(s.email),
            clean_excel_text(s.domain.name),
            status,
            attempt_time,
            marks,
            percentage,
            category,
            correct,
            incidents_count
        ]

        row_fill = alt_row_fill if (current_row % 2 == 0) else white_fill
        ws.row_dimensions[current_row].height = 20

        for col_num, val in enumerate(row_values, 1):
            cell = ws.cell(row=current_row, column=col_num)
            cell.value = val
            cell.font = font_body
            cell.fill = row_fill
            cell.border = border_thin

            if col_num in (6, 7, 8, 9, 10, 11, 12):
                cell.alignment = Alignment(horizontal="center", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")

            if "Category 1" in str(val):
                cell.font = Font(name="Arial", size=9, bold=True, color="059669")
            elif "Category 2" in str(val):
                cell.font = Font(name="Arial", size=9, bold=True, color="2563EB")
            elif "Category 3" in str(val):
                cell.font = Font(name="Arial", size=9, bold=True, color="D97706")

        current_row += 1

    # 4. Auto-fit column widths
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.row > 4 and cell.value:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

    # 5. Save report file
    report_dir = get_private_exports_dir()
    month_code = datetime(year, month, 1).strftime('%b-%Y')
    filename = f"Round1_Month_Report_{month_code}.xlsx"
    filepath = os.path.join(report_dir, filename)
    wb.save(filepath)

    return filepath, count

def generate_today_attempts_report():
    """
    Backwards-compatible wrapper that generates today's day sheet report.
    """
    return generate_day_sheet_report(timezone.localdate())

def generate_not_attempted_candidates_report(domain_filter=None):
    """
    Generates an official corporate Excel workbook of all candidates who have NOT attempted the exam yet.
    Includes candidate name, college, mobile, email, assigned domain, payment status, registration date, and invitation status.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Not Attempted Candidates"
    ws.views.sheetView[0].showGridLines = True

    # Styling palette
    purple_fill = PatternFill(start_color="5213B3", end_color="5213B3", fill_type="solid")
    alt_row_fill = PatternFill(start_color="FAF8FE", end_color="FAF8FE", fill_type="solid")
    white_fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")

    font_title = Font(name="Arial", size=13, bold=True, color="1E0C38")
    font_tagline = Font(name="Arial", size=10, bold=True, color="400C92")
    font_meta = Font(name="Arial", size=9, italic=True, color="777184")
    font_header = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    font_body = Font(name="Arial", size=9, color="211A2E")

    border_thin = Border(
        left=Side(style='thin', color='E6E1F2'),
        right=Side(style='thin', color='E6E1F2'),
        top=Side(style='thin', color='E6E1F2'),
        bottom=Side(style='thin', color='E6E1F2')
    )

    # 1. Company Banner Header
    ws.merge_cells("A1:I1")
    ws["A1"] = "BLUE ORIGIN PRIVATE LIMITED"
    ws["A1"].font = font_title
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")

    ws.merge_cells("A2:I2")
    ws["A2"] = "UNATTEMPTED CANDIDATES ROSTER | PENDING ONLINE ASSESSMENT"
    ws["A2"].font = font_tagline
    ws["A2"].alignment = Alignment(horizontal="center", vertical="center")

    ws.merge_cells("A3:I3")
    ws["A3"] = f"Tagline: BUILD TODAY, LEAD TOMORROW. | Report Generated: {timezone.now().strftime('%d-%b-%Y %H:%M:%S')}"
    ws["A3"].font = font_meta
    ws["A3"].alignment = Alignment(horizontal="center", vertical="center")

    ws.row_dimensions[1].height = 24
    ws.row_dimensions[2].height = 20
    ws.row_dimensions[3].height = 18

    # 2. Table Headers
    headers = [
        "#",
        "Candidate Name",
        "College / University",
        "Mobile Number",
        "Email ID",
        "Assigned Domain",
        "Fee Status",
        "Registration Date",
        "Exam Invitation Status"
    ]

    header_row = 5
    ws.row_dimensions[header_row].height = 26

    for col_num, h_text in enumerate(headers, 1):
        cell = ws.cell(row=header_row, column=col_num)
        cell.value = h_text
        cell.font = font_header
        cell.fill = purple_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border_thin

    # 3. Query all candidates who have NOT attempted the exam
    unattempted_qs = Student.objects.filter(results__isnull=True).select_related('domain').order_by('-created_at')
    if domain_filter:
        unattempted_qs = unattempted_qs.filter(domain__slug=domain_filter)

    current_row = 6
    count = 0

    for idx, s in enumerate(unattempted_qs, 1):
        count += 1
        inv_status = f"Sent on {s.invitation_sent_at.strftime('%d-%b-%Y')}" if (s.invitation_sent and s.invitation_sent_at) else ("Sent" if s.invitation_sent else "Pending")
        fee_status = "Paid Already" if s.is_paid else "Unpaid"

        row_values = [
            idx,
            clean_excel_text(s.full_name),
            clean_excel_text(s.college_name or "-"),
            clean_excel_text(s.mobile_number),
            clean_excel_text(s.email),
            clean_excel_text(s.domain.name),
            fee_status,
            s.created_at.strftime("%d-%b-%Y %H:%M") if s.created_at else "-",
            inv_status
        ]

        row_fill = alt_row_fill if (current_row % 2 == 0) else white_fill
        ws.row_dimensions[current_row].height = 20

        for col_num, val in enumerate(row_values, 1):
            cell = ws.cell(row=current_row, column=col_num)
            cell.value = val
            cell.font = font_body
            cell.fill = row_fill
            cell.border = border_thin

            if col_num in (1, 4, 7, 8, 9):
                cell.alignment = Alignment(horizontal="center", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")

            if val == "Paid Already":
                cell.font = Font(name="Arial", size=9, bold=True, color="059669")
            elif val == "Unpaid":
                cell.font = Font(name="Arial", size=9, bold=True, color="D97706")

        current_row += 1

    # 4. Auto-fit column widths
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.row > 4 and cell.value:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

    # 5. Save report file
    report_dir = get_private_exports_dir()
    today_code = timezone.localdate().strftime('%d-%m-%Y')
    filename = f"Round1_Not_Attempted_Candidates_{today_code}.xlsx"
    filepath = os.path.join(report_dir, filename)
    wb.save(filepath)

    return filepath, count


def generate_paid_candidates_report(domain_filter=None):
    """
    Generates official Corporate Excel report for all PAID candidates,
    prominently featuring Date and Time attributes:
    1. Payment Date & Time (paid_at)
    2. Registration Date & Time (created_at)
    3. Exam Submission Date & Time (submitted_at or result created_at)
    plus Student Name, College/University, Mobile, Email, Domain, Score, and Category.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Paid Candidates"
    ws.views.sheetView[0].showGridLines = True

    green_fill = PatternFill(start_color="059669", end_color="059669", fill_type="solid")
    alt_row_fill = PatternFill(start_color="F0FDF4", end_color="F0FDF4", fill_type="solid")
    white_fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")

    font_title = Font(name="Arial", size=13, bold=True, color="064E3B")
    font_tagline = Font(name="Arial", size=10, bold=True, color="047857")
    font_meta = Font(name="Arial", size=9, italic=True, color="4B5563")
    font_header = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    font_body = Font(name="Arial", size=9, color="1F2937")

    border_thin = Border(
        left=Side(style='thin', color='D1FAE5'),
        right=Side(style='thin', color='D1FAE5'),
        top=Side(style='thin', color='D1FAE5'),
        bottom=Side(style='thin', color='D1FAE5')
    )

    # 1. Company Banner Header
    ws.merge_cells("A1:M1")
    ws["A1"] = "BLUE ORIGIN PRIVATE LIMITED"
    ws["A1"].font = font_title
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")

    ws.merge_cells("A2:M2")
    ws["A2"] = "PAID CANDIDATES VERIFIED ROSTER | FEE SETTLEMENT & EXAMINATION AUDIT"
    ws["A2"].font = font_tagline
    ws["A2"].alignment = Alignment(horizontal="center", vertical="center")

    ws.merge_cells("A3:M3")
    ws["A3"] = f"Tagline: BUILD TODAY, LEAD TOMORROW. | Report Generated: {timezone.now().strftime('%d-%b-%Y %I:%M:%S %p')}"
    ws["A3"].font = font_meta
    ws["A3"].alignment = Alignment(horizontal="center", vertical="center")

    ws.row_dimensions[1].height = 24
    ws.row_dimensions[2].height = 20
    ws.row_dimensions[3].height = 18

    # 2. Table Headers with explicit Date & Time attributes
    headers = [
        "#",
        "Candidate Name",
        "College / University",
        "Mobile Number",
        "Email ID",
        "Assigned Domain",
        "Fee Status",
        "Payment Date & Time",
        "Registration Date & Time",
        "Exam Status",
        "Exam Submission Date & Time",
        "Score Obtained",
        "Performance Category"
    ]

    header_row = 5
    ws.row_dimensions[header_row].height = 26

    for col_num, h_text in enumerate(headers, 1):
        cell = ws.cell(row=header_row, column=col_num)
        cell.value = h_text
        cell.font = font_header
        cell.fill = green_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border_thin

    # 3. Query all candidates who are PAID
    paid_qs = Student.objects.filter(is_paid=True).select_related('domain').prefetch_related('results', 'exam_attempts').order_by('-paid_at', '-created_at')
    if domain_filter:
        paid_qs = paid_qs.filter(domain__slug=domain_filter)

    current_row = 6
    count = 0

    for idx, s in enumerate(paid_qs, 1):
        count += 1
        res = s.results.first()
        attempt = s.exam_attempts.first()

        # Determine Date & Time Attributes
        # 1. Payment Date & Time
        payment_dt = s.paid_at or s.created_at or timezone.now()
        payment_dt_str = payment_dt.strftime("%d-%b-%Y, %I:%M %p")

        # 2. Registration Date & Time
        reg_dt_str = s.created_at.strftime("%d-%b-%Y, %I:%M %p") if s.created_at else "-"

        # 3. Exam Status and Exam Submission Date & Time
        if res:
            exam_status = "Completed"
            sub_dt = res.created_at or (attempt.submitted_at if attempt else None)
            exam_dt_str = sub_dt.strftime("%d-%b-%Y, %I:%M %p") if sub_dt else "Completed"
            score_str = f"{res.total_marks_obtained} / 60 ({res.percentage}%)"
            cat_str = res.performance_category or f"Category {res.category_code}"
        elif attempt:
            exam_status = "In Progress"
            exam_dt_str = attempt.started_at.strftime("%d-%b-%Y, %I:%M %p") if attempt.started_at else "In Progress"
            score_str = "In Progress"
            cat_str = "Pending Evaluation"
        else:
            exam_status = "Not Attempted"
            exam_dt_str = "Not Attempted"
            score_str = "-"
            cat_str = "Not Attempted"

        row_values = [
            idx,
            clean_excel_text(s.full_name),
            clean_excel_text(s.college_name or "-"),
            clean_excel_text(s.mobile_number),
            clean_excel_text(s.email),
            clean_excel_text(s.domain.name),
            "Paid Already",
            payment_dt_str,
            reg_dt_str,
            exam_status,
            exam_dt_str,
            score_str,
            cat_str
        ]

        row_fill = alt_row_fill if (current_row % 2 == 0) else white_fill
        ws.row_dimensions[current_row].height = 20

        for col_num, val in enumerate(row_values, 1):
            cell = ws.cell(row=current_row, column=col_num)
            cell.value = val
            cell.font = font_body
            cell.fill = row_fill
            cell.border = border_thin

            if col_num in (1, 4, 7, 8, 9, 10, 11, 12, 13):
                cell.alignment = Alignment(horizontal="center", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")

            if col_num == 7:  # Fee Status
                cell.font = Font(name="Arial", size=9, bold=True, color="059669")
            elif col_num == 10:  # Exam Status
                if val == "Completed":
                    cell.font = Font(name="Arial", size=9, bold=True, color="059669")
                elif val == "In Progress":
                    cell.font = Font(name="Arial", size=9, bold=True, color="0284C7")
                else:
                    cell.font = Font(name="Arial", size=9, italic=True, color="9CA3AF")

        current_row += 1

    # 4. Auto-fit column widths
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.row > 4 and cell.value:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

    # 5. Save report file
    report_dir = get_private_exports_dir()
    today_date_str = timezone.localdate().strftime('%d-%m-%Y')
    filename = f"paidlist{today_date_str}.xlsx"
    filepath = os.path.join(report_dir, filename)
    wb.save(filepath)

    return filepath, count


def generate_telephonic_interview_report(target_date=None, student_ids=None):
    """
    Generates official Corporate Excel report for candidates selected for Round 3: Telephonic Interview.
    Tailored specifically for corporate talent acquisition / interviewers to evaluate candidates day-wise via direct phone calls.
    Features:
    1. # (S.No)
    2. Candidate Name
    3. Mobile / Contact Number (bold & formatted for calling: +91 XXXXXXXXXX)
    4. Scheduled Call Date
    5. Scheduled 15-Minute Call Time Slot (e.g. 02:00 PM - 02:15 PM IST)
    6. Assigned Domain
    7. Round 1 Score (Marks / 60)
    8. Candidate Category (Category 1 - Excellent, Category 2 - Good, Category 3 - Needs Improvement)
    9. College / University
    10. Email ID
    11. Fee Status (Paid / Free)
    12. Telephonic Call Status (Ready / Completed / Selected / Rejected / Not Reachable / Call Back)
    13. Interviewer Calling Remarks & Notes
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Telephonic Interviews"
    ws.views.sheetView[0].showGridLines = True

    # Styling palettes - Amber/Gold theme matching Round 3
    header_fill = PatternFill(start_color="D97706", end_color="D97706", fill_type="solid")
    alt_row_fill = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")
    white_fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")

    font_title = Font(name="Arial", size=13, bold=True, color="78350F")
    font_tagline = Font(name="Arial", size=10, bold=True, color="92400E")
    font_meta = Font(name="Arial", size=9, italic=True, color="4B5563")
    font_header = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    font_body = Font(name="Arial", size=9, color="1F2937")

    border_thin = Border(
        left=Side(style='thin', color='FDE68A'),
        right=Side(style='thin', color='FDE68A'),
        top=Side(style='thin', color='FDE68A'),
        bottom=Side(style='thin', color='FDE68A')
    )

    if target_date is None:
        target_date = timezone.localdate()
    elif isinstance(target_date, str):
        try:
            target_date = datetime.strptime(target_date, '%Y-%m-%d').date()
        except ValueError:
            target_date = timezone.localdate()

    target_date_str = target_date.strftime('%d-%b-%Y')

    # 1. Company Banner Header
    ws.merge_cells("A1:M1")
    ws["A1"] = "BLUE ORIGIN PRIVATE LIMITED"
    ws["A1"].font = font_title
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")

    ws.merge_cells("A2:M2")
    ws["A2"] = f"ROUND 3: TELEPHONIC INTERVIEW CANDIDATE ROSTER (DAY-WISE: {target_date_str.upper()})"
    ws["A2"].font = font_tagline
    ws["A2"].alignment = Alignment(horizontal="center", vertical="center")

    ws.merge_cells("A3:M3")
    ws["A3"] = f"Tagline: BUILD TODAY, LEAD TOMORROW. | Calling Date: {target_date_str} | Generated: {timezone.now().strftime('%d-%b-%Y %I:%M:%S %p')}"
    ws["A3"].font = font_meta
    ws["A3"].alignment = Alignment(horizontal="center", vertical="center")

    ws.row_dimensions[1].height = 24
    ws.row_dimensions[2].height = 20
    ws.row_dimensions[3].height = 18

    # 2. Table Headers
    headers = [
        "#",
        "Candidate Name",
        "Assigned Interviewer",
        "Mobile Number (Call Target)",
        "Scheduled Call Date",
        "Scheduled Time Slot",
        "Assigned Domain",
        "R1 Score",
        "Performance Category",
        "College / University",
        "Email ID",
        "Fee Status",
        "Telephonic Call Status",
        "Interviewer Notes / Remarks"
    ]

    header_row = 5
    ws.row_dimensions[header_row].height = 26
    for col_num, h_text in enumerate(headers, 1):
        cell = ws.cell(row=header_row, column=col_num)
        cell.value = h_text
        cell.font = font_header
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border_thin

    # 3. Query Candidates
    if student_ids:
        students_qs = Student.objects.filter(id__in=student_ids).select_related('domain').prefetch_related('results').order_by('id')
    else:
        # Check candidates scheduled for target_date
        students_qs = Student.objects.filter(interview_date=target_date, results__isnull=False).select_related('domain').prefetch_related('results').order_by('id')
        if not students_qs.exists():
            # If no students explicitly marked for target_date, pull all completed candidates ready for Round 3
            students_qs = Student.objects.filter(results__isnull=False).select_related('domain').prefetch_related('results').order_by('-results__created_at')

    current_row = 6
    count = 0
    base_time = datetime.combine(target_date, datetime.min.time().replace(hour=14, minute=0))

    for idx, s in enumerate(students_qs, 1):
        count += 1
        res = s.results.first()

        # Slot time calculation (15 min per candidate starting at 14:00 or candidate's stored slot)
        if s.interview_time_slot:
            slot_str = s.interview_time_slot
        else:
            s_start = base_time + timedelta(minutes=15 * (idx - 1))
            s_end = s_start + timedelta(minutes=15)
            slot_str = f"{s_start.strftime('%I:%M %p')} - {s_end.strftime('%I:%M %p')} IST"

        call_date_str = s.interview_date.strftime('%d-%b-%Y') if s.interview_date else target_date_str

        # Format mobile number cleanly
        clean_mob = s.mobile_number.strip() if s.mobile_number else ""
        if clean_mob and not clean_mob.startswith('+'):
            formatted_mobile = f"+91 {clean_mob}"
        else:
            formatted_mobile = clean_mob or "-"

        # R1 Score & Category
        if res:
            score_str = f"{res.total_marks_obtained} / 60"
            cat_str = res.performance_category or f"Category {res.category_code}"
        else:
            score_str = "-"
            cat_str = "Eligible"

        fee_str = "Paid Already" if s.is_paid else "Free Candidate"

        row_values = [
            idx,
            clean_excel_text(s.full_name),
            clean_excel_text(s.assigned_interviewer or s.round3_interviewer or "Not Assigned"),
            formatted_mobile,
            call_date_str,
            slot_str,
            clean_excel_text(s.domain.name),
            score_str,
            cat_str,
            clean_excel_text(s.college_name or "-"),
            clean_excel_text(s.email),
            fee_str,
            "Ready for Call",
            "" # Empty column for interviewer handwritten/typed remarks
        ]

        row_fill = alt_row_fill if (current_row % 2 == 0) else white_fill
        ws.row_dimensions[current_row].height = 22

        for col_num, val in enumerate(row_values, 1):
            cell = ws.cell(row=current_row, column=col_num)
            cell.value = val
            cell.font = font_body
            cell.fill = row_fill
            cell.border = border_thin

            if col_num in (1, 3, 4, 5, 7, 8, 11, 12):
                cell.alignment = Alignment(horizontal="center", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")

            if col_num == 3:  # Mobile Number: bold and prominent for caller
                cell.font = Font(name="Arial", size=9, bold=True, color="1E3A8A")
            elif col_num == 7:  # R1 Score
                cell.font = Font(name="Arial", size=9, bold=True, color="7C3AED")
            elif col_num == 12:  # Call status
                cell.font = Font(name="Arial", size=9, bold=True, color="D97706")

        current_row += 1

    # 4. Auto-fit column widths
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.row > 4 and cell.value:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = max(max_len + 4, 14)

    # Allow extra width for Notes / Remarks column
    ws.column_dimensions['M'].width = 35

    # 5. Save report file
    report_dir = get_private_exports_dir()
    date_code = target_date.strftime('%d-%m-%Y')
    if student_ids:
        filename = f"Round3_telephonic_interview_selected_{date_code}.xlsx"
    else:
        filename = f"Round3_telephonic_interview_{date_code}.xlsx"
    filepath = os.path.join(report_dir, filename)
    wb.save(filepath)

    return filepath, count, filename


def generate_round2_interview_report(target_date=None, student_ids=None):
    """
    Generates official Corporate Excel report for candidates shortlisted for Round 2: Technical / Personal Interview.
    Includes Google Meet links, 15-minute time slots, candidate category, domains, and evaluation columns.
    Returns (filepath, count, filename).
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Round 2 Interviews"
    ws.views.sheetView[0].showGridLines = True

    # Styling palettes - Purple theme matching Round 2
    header_fill = PatternFill(start_color="5213B3", end_color="5213B3", fill_type="solid")
    alt_row_fill = PatternFill(start_color="F5EEFA", end_color="F5EEFA", fill_type="solid")
    white_fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")

    font_title = Font(name="Arial", size=13, bold=True, color="1E0C38")
    font_tagline = Font(name="Arial", size=10, bold=True, color="5213B3")
    font_meta = Font(name="Arial", size=9, italic=True, color="4B5563")
    font_header = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    font_body = Font(name="Arial", size=9, color="1F2937")

    border_thin = Border(
        left=Side(style='thin', color='E6E1F2'),
        right=Side(style='thin', color='E6E1F2'),
        top=Side(style='thin', color='E6E1F2'),
        bottom=Side(style='thin', color='E6E1F2')
    )

    if target_date is None:
        target_date = timezone.localdate()
    elif isinstance(target_date, str):
        try:
            target_date = datetime.strptime(target_date, '%Y-%m-%d').date()
        except ValueError:
            target_date = timezone.localdate()

    target_date_str = target_date.strftime('%d-%b-%Y')

    # 1. Company Banner Header
    ws.merge_cells("A1:N1")
    ws["A1"] = "BLUE ORIGIN PRIVATE LIMITED"
    ws["A1"].font = font_title
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")

    ws.merge_cells("A2:N2")
    ws["A2"] = f"ROUND 2: TECHNICAL / PERSONAL INTERVIEW CANDIDATE ROSTER (DAY-WISE: {target_date_str.upper()})"
    ws["A2"].font = font_tagline
    ws["A2"].alignment = Alignment(horizontal="center", vertical="center")

    ws.merge_cells("A3:N3")
    ws["A3"] = f"Tagline: BUILD TODAY, LEAD TOMORROW. | Interview Date: {target_date_str} | Generated: {timezone.now().strftime('%d-%b-%Y %I:%M:%S %p')}"
    ws["A3"].font = font_meta
    ws["A3"].alignment = Alignment(horizontal="center", vertical="center")

    ws.row_dimensions[1].height = 24
    ws.row_dimensions[2].height = 20
    ws.row_dimensions[3].height = 18

    # 2. Table Headers
    headers = [
        "#",
        "Candidate Name",
        "Assigned Interviewer",
        "Mobile Number",
        "Scheduled Date",
        "Scheduled Slot (15 Mins)",
        "Assigned Domain",
        "Interview Type",
        "Google Meet / Video Link",
        "R1 Score",
        "Category",
        "College / University",
        "Email ID",
        "Round 2 Status",
        "Interviewer Remarks & Notes"
    ]

    header_row = 5
    ws.row_dimensions[header_row].height = 26
    for col_num, h_text in enumerate(headers, 1):
        cell = ws.cell(row=header_row, column=col_num)
        cell.value = h_text
        cell.font = font_header
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border_thin

    # 3. Query Candidates
    if student_ids:
        students_qs = Student.objects.filter(id__in=student_ids).select_related('domain').prefetch_related('results').order_by('id')
    else:
        students_qs = Student.objects.filter(interview_date=target_date, results__isnull=False).select_related('domain').prefetch_related('results').order_by('id')
        if not students_qs.exists():
            students_qs = Student.objects.filter(results__isnull=False).select_related('domain').prefetch_related('results').order_by('-results__created_at')

    current_row = 6
    count = 0
    base_time = datetime.combine(target_date, datetime.min.time().replace(hour=10, minute=0))

    for idx, s in enumerate(students_qs, 1):
        count += 1
        res = s.results.first()

        if s.interview_time_slot:
            slot_str = s.interview_time_slot
        else:
            s_start = base_time + timedelta(minutes=15 * (idx - 1))
            s_end = s_start + timedelta(minutes=15)
            slot_str = f"{s_start.strftime('%I:%M %p')} - {s_end.strftime('%I:%M %p')} IST"

        call_date_str = s.interview_date.strftime('%d-%b-%Y') if s.interview_date else target_date_str

        clean_mob = s.mobile_number.strip() if s.mobile_number else ""
        if clean_mob and not clean_mob.startswith('+'):
            formatted_mobile = f"+91 {clean_mob}"
        else:
            formatted_mobile = clean_mob or "-"

        if res:
            score_str = f"{res.total_marks_obtained} / 60"
            cat_str = res.performance_category or f"Category {res.category_code}"
        else:
            score_str = "-"
            cat_str = "Eligible"

        row_values = [
            idx,
            clean_excel_text(s.full_name),
            clean_excel_text(s.assigned_interviewer or s.round2_interviewer or "Not Assigned"),
            formatted_mobile,
            call_date_str,
            slot_str,
            clean_excel_text(s.domain.name),
            clean_excel_text(s.domain.interview_type),
            clean_excel_text(s.interview_meeting_link or "https://meet.google.com/kor-lance-tech"),
            score_str,
            cat_str,
            clean_excel_text(s.college_name or "-"),
            clean_excel_text(s.email),
            "Scheduled" if s.round2_sent else "Ready for Interview",
            ""
        ]

        row_fill = alt_row_fill if (idx % 2 == 0) else white_fill
        ws.row_dimensions[current_row].height = 20

        for col_num, val in enumerate(row_values, 1):
            cell = ws.cell(row=current_row, column=col_num)
            cell.value = val
            cell.font = font_body
            cell.fill = row_fill
            cell.border = border_thin

            if col_num in (1, 4, 5, 9, 10, 13):
                cell.alignment = Alignment(horizontal="center", vertical="center")
            elif col_num in (3, 8):
                cell.alignment = Alignment(horizontal="left", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")

            if col_num == 3:
                cell.font = Font(name="Arial", size=9, bold=True, color="1E3A8A")
            elif col_num == 9:
                cell.font = Font(name="Arial", size=9, bold=True, color="5213B3")

        current_row += 1

    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.row > 4 and cell.value:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = max(max_len + 4, 14)

    ws.column_dimensions['N'].width = 35

    report_dir = get_private_exports_dir()
    date_code = target_date.strftime('%d-%m-%Y')
    if student_ids:
        filename = f"Round2_interview_selected_{date_code}.xlsx"
    else:
        filename = f"Round2_Interview_Day_Sheet_{date_code}.xlsx"
    filepath = os.path.join(report_dir, filename)
    wb.save(filepath)

    return filepath, count, filename

