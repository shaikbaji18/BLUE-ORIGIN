"""
Official Transaction Receipt Context & ReportLab PDF Generator
Supports BOTH Course Enrollments and Candidate Payment Offers.
"""

import io
import os
from django.conf import settings
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet

from core.models import SystemSetting


def build_receipt_context(tx_type, obj):
    """Build normalized dictionary for either CourseEnrollment ('course') or PaymentOffer ('offer')."""
    support_email = SystemSetting.get_value(
        'PAYMENT_SUPPORT_EMAIL',
        os.environ.get('ADMIN_DEFAULT_EMAIL', 'blueoriginhr@gmail.com'),
    )
    if tx_type == 'course':
        paid_ts = obj.paid_at or obj.updated_at or obj.created_at
        return {
            'tx_type': 'course',
            'receipt_no': f"KRL-CRS-{obj.id:05d}",
            'token': obj.enrollment_token,
            'payer_name': obj.name,
            'payer_email': obj.email,
            'payer_phone': obj.phone,
            'college': obj.college or '-',
            'usn': obj.usn or '-',
            'program_name': obj.course.title,
            'category_label': 'Course & Internship Enrollment',
            'amount_inr': f"{obj.amount:.2f}",
            'currency': obj.currency or 'INR',
            'order_id': obj.razorpay_order_id or 'Verified Order',
            'payment_id': obj.razorpay_payment_id or 'Verified Payment',
            'status_display': obj.get_status_display(),
            'is_paid': obj.status == 'paid',
            'paid_at': timezone.localtime(paid_ts) if paid_ts else timezone.localtime(timezone.now()),
            'company_name': 'BLUE ORIGIN PRIVATE LIMITED',
            'tagline': 'BUILD TODAY. LEAD TOMORROW.',
            'support_email': support_email,
        }

    paid_ts = obj.paid_at or obj.updated_at or obj.created_at
    return {
        'tx_type': 'offer',
        'receipt_no': f"KRL-OFR-{obj.id:05d}",
        'token': obj.offer_token,
        'payer_name': obj.student.full_name,
        'payer_email': obj.student.email,
        'payer_phone': obj.student.mobile_number,
        'college': getattr(obj.student, 'college_name', '') or '-',
        'usn': '-',
        'program_name': f"{obj.student.domain.name} (Performance Offer)",
        'category_label': 'Candidate Program Offer',
        'amount_inr': f"{obj.discounted_price:.2f}",
        'currency': 'INR',
        'order_id': obj.razorpay_payment_link_id or 'Verified Link',
        'payment_id': obj.razorpay_payment_id or 'Verified Payment',
        'status_display': obj.get_status_display(),
        'is_paid': obj.status == 'paid',
        'paid_at': timezone.localtime(paid_ts) if paid_ts else timezone.localtime(timezone.now()),
        'company_name': 'BLUE ORIGIN PRIVATE LIMITED',
        'tagline': 'BUILD TODAY. LEAD TOMORROW.',
        'support_email': support_email,
    }


def generate_transaction_receipt_pdf(ctx):
    """Render clean corporate PDF payment receipt in bytes."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'KorlanceTitle',
        parent=styles['Heading1'],
        fontSize=18,
        textColor=colors.HexColor('#002080'),
        spaceAfter=4,
    )
    sub_style = ParagraphStyle(
        'KorlanceSub',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.HexColor('#0070F8'),
        spaceAfter=10,
    )
    normal_style = ParagraphStyle(
        'KorlanceBody',
        parent=styles['Normal'],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#172B4D'),
    )

    elements = []
    logo_path = os.path.join(settings.BASE_DIR, 'static', 'images', 'korlance_logo.png')
    if os.path.exists(logo_path):
        elements.append(Image(logo_path, width=42 * mm, height=13 * mm, hAlign='LEFT'))
        elements.append(Spacer(1, 4))

    elements.append(Paragraph('OFFICIAL PAYMENT RECEIPT', title_style))
    elements.append(Paragraph(f"{ctx['company_name']} &bull; {ctx['tagline']}", sub_style))

    if ctx['is_paid']:
        status_label = 'VERIFIED PAID (UPI)' if str(ctx.get('payment_id', '')).startswith('UPI:') else 'VERIFIED PAID (RAZORPAY)'
    else:
        status_label = ctx['status_display'].upper()
    rows = [
        ['Receipt Number', ctx['receipt_no'], 'Transaction Date', ctx['paid_at'].strftime('%d %b %Y, %I:%M %p IST')],
        ['Payer Name', ctx['payer_name'], 'Payment Status', status_label],
        ['Email ID', ctx['payer_email'], 'Mobile Number', ctx['payer_phone']],
        ['College / Institution', ctx['college'], 'Roll No / USN', ctx['usn']],
        ['Program / Track', ctx['program_name'], 'Category', ctx['category_label']],
        ['Razorpay Order / Link ID', ctx['order_id'], 'Razorpay Payment ID', ctx['payment_id']],
        ['Total Amount Paid', f"INR {ctx['amount_inr']}", 'Currency', ctx['currency']],
    ]

    table = Table(rows, colWidths=[42 * mm, 48 * mm, 40 * mm, 44 * mm])
    table.setStyle(
        TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#F4F8FF')),
            ('BACKGROUND', (2, 0), (2, -1), colors.HexColor('#F4F8FF')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#172B4D')),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (2, 0), (2, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 0.6, colors.HexColor('#DCE7F5')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 7),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
            ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ])
    )
    elements.append(Spacer(1, 6))
    elements.append(table)
    elements.append(Spacer(1, 14))
    elements.append(
        Paragraph(
            f"<b>Verification Note:</b> Payment status is strictly verified server-side via Razorpay signatures/webhooks. "
            f"Card or netbanking credentials are never stored on Blue Origin servers.<br/>"
            f"Support: {ctx['support_email']}",
            normal_style,
        )
    )
    doc.build(elements)
    return buf.getvalue()
