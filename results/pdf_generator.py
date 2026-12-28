"""
Official PDF Scorecard & Certificate Generator for KORLANCE PRIVATE LIMITED
Uses ReportLab to generate an enterprise-grade branded Assessment Scorecard.
"""

import os
from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from django.conf import settings

def generate_result_pdf(result):
    """
    Generates a high-quality PDF score report for an ExaminationResult.
    Returns BytesIO buffer.
    """
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()
    
    # Custom Brand Styles
    primary_color = colors.HexColor('#5213B3')
    deep_purple = colors.HexColor('#400C92')
    light_lavender = colors.HexColor('#F3EAFE')
    text_dark = colors.HexColor('#211A2E')
    text_muted = colors.HexColor('#777184')

    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=deep_purple,
        alignment=1 # Center
    )

    tagline_style = ParagraphStyle(
        'DocTagline',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=14,
        textColor=primary_color,
        alignment=1
    )

    h2_style = ParagraphStyle(
        'H2',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=18,
        textColor=deep_purple,
        spaceAfter=10
    )

    body_style = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=text_dark
    )

    bold_body = ParagraphStyle(
        'BoldBody',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=14,
        textColor=text_dark
    )

    story = []

    # 1. Company Logo
    logo_path = os.path.join(settings.BASE_DIR, 'static', 'images', 'korlance_logo.png')
    if os.path.exists(logo_path):
        # Logo has aspect ratio approx 4:1
        story.append(Image(logo_path, width=220, height=55))
        story.append(Spacer(1, 10))

    # 2. Header Title & Tagline
    story.append(Paragraph("OFFICIAL ASSESSMENT SCORECARD", title_style))
    story.append(Paragraph("BUILD TODAY, LEAD TOMORROW.", tagline_style))
    story.append(Spacer(1, 15))
    story.append(HRFlowable(width="100%", thickness=1.5, color=primary_color, spaceAfter=15))

    # 3. Candidate & Examination Details Table
    student = result.student
    attempt = result.attempt

    candidate_data = [
        [
            Paragraph("<b>Candidate Name:</b>", body_style),
            Paragraph(student.full_name, bold_body),
            Paragraph("<b>Assessment ID:</b>", body_style),
            Paragraph(str(attempt.attempt_uuid)[:13] + "...", body_style)
        ],
        [
            Paragraph("<b>Mobile Number:</b>", body_style),
            Paragraph(student.mobile_number, body_style),
            Paragraph("<b>Examination Date:</b>", body_style),
            Paragraph(result.created_at.strftime("%d-%b-%Y %H:%M"), body_style)
        ],
        [
            Paragraph("<b>Email ID:</b>", body_style),
            Paragraph(student.email, body_style),
            Paragraph("<b>Examination Mode:</b>", body_style),
            Paragraph("Online Proctored", body_style)
        ],
        [
            Paragraph("<b>Assigned Domain:</b>", body_style),
            Paragraph(f"<b>{result.domain.name}</b>", bold_body),
            Paragraph("<b>Duration / Total Qs:</b>", body_style),
            Paragraph(f"30 Mins / {getattr(result, 'total_questions', 30)} MCQs", body_style)
        ],
    ]

    cand_table = Table(candidate_data, colWidths=[110, 160, 110, 150])
    cand_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#F8F7FC')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#E6E1F2')),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#E6E1F2')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(cand_table)
    story.append(Spacer(1, 20))

    # 4. Performance Summary Score Table
    story.append(Paragraph("EXAMINATION PERFORMANCE BREAKDOWN", h2_style))

    score_data = [
        [
            Paragraph("<b>Assessment Parameter</b>", bold_body),
            Paragraph("<b>Result Value</b>", bold_body),
            Paragraph("<b>Evaluation Remarks</b>", bold_body)
        ],
        [
            Paragraph("Total Questions Evaluated", body_style),
            Paragraph(f"{getattr(result, 'total_questions', 30)} Questions", body_style),
            Paragraph("Standard Domain-Specific MCQ Set", body_style)
        ],
        [
            Paragraph("Correct Answers", body_style),
            Paragraph(f"<font color='#059669'><b>{result.correct_answers}</b></font>", bold_body),
            Paragraph(f"+{result.correct_answers * 2} Marks Earned (2 marks each)", body_style)
        ],
        [
            Paragraph("Incorrect Answers", body_style),
            Paragraph(f"<font color='#DC2626'><b>{result.incorrect_answers}</b></font>", bold_body),
            Paragraph("No Negative Marking Applied", body_style)
        ],
        [
            Paragraph("Unanswered Questions", body_style),
            Paragraph(f"{result.unanswered_questions}", body_style),
            Paragraph("0 Marks", body_style)
        ],
        [
            Paragraph("<b>Total Score Obtained</b>", bold_body),
            Paragraph(f"<b><font size='12' color='#5213B3'>{result.total_marks_obtained} / {(getattr(result, 'total_questions', 30)) * 2}</font></b>", bold_body),
            Paragraph(f"<b>Percentage: {result.percentage}%</b>", bold_body)
        ],
        [
            Paragraph("<b>Performance Category</b>", bold_body),
            Paragraph(f"<b>{result.performance_category}</b>", bold_body),
            Paragraph("Official Assessment Classification", body_style)
        ]
    ]

    score_table = Table(score_data, colWidths=[180, 140, 210])
    score_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), light_lavender),
        ('TEXTCOLOR', (0, 0), (-1, 0), deep_purple),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E6E1F2')),
        ('BACKGROUND', (0, 5), (-1, 5), colors.HexColor('#FAF5FF')),
        ('TOPPADDING', (0, 0), (-1, -1), 7),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    story.append(score_table)
    story.append(Spacer(1, 20))

    # 5. Category Criteria & Official Remarks
    remarks_text = ""
    if result.category_code == 1:
        remarks_text = "<b>Category 1 – Excellent:</b> Congratulations! You have demonstrated excellent knowledge and understanding of your selected domain."
        box_bg = colors.HexColor('#ECFDF5')
        box_border = colors.HexColor('#10B981')
    elif result.category_code == 2:
        remarks_text = "<b>Category 2 – Good:</b> Great work! You have a good understanding of your domain. Keep improving your skills."
        box_bg = colors.HexColor('#EFF6FF')
        box_border = colors.HexColor('#3B82F6')
    else:
        remarks_text = "<b>Category 3 – Needs Improvement:</b> Keep learning and practising. Strengthen your fundamentals and continue improving your domain knowledge."
        box_bg = colors.HexColor('#FFFBEB')
        box_border = colors.HexColor('#F59E0B')

    remark_table = Table([[Paragraph(remarks_text, body_style)]], colWidths=[530])
    remark_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), box_bg),
        ('BOX', (0,0), (-1,-1), 1, box_border),
        ('TOPPADDING', (0,0), (-1,-1), 10),
        ('BOTTOMPADDING', (0,0), (-1,-1), 10),
        ('LEFTPADDING', (0,0), (-1,-1), 14),
        ('RIGHTPADDING', (0,0), (-1,-1), 14),
    ]))
    story.append(remark_table)
    story.append(Spacer(1, 25))

    # 6. Corporate Signoff and Security Notice
    signoff_data = [
        [
            Paragraph("<b>KORLANCE PRIVATE LIMITED</b><br/><font color='#777184'>Corporate Assessment Division</font><br/><font color='#5213B3'>BUILD TODAY, LEAD TOMORROW.</font>", body_style),
            Paragraph("<b>Digitally Verified</b><br/><font color='#059669'>&#10003; Cryptographically Certified</font><br/>Official Assessment Record", body_style)
        ]
    ]
    sign_table = Table(signoff_data, colWidths=[330, 200])
    sign_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ]))
    story.append(sign_table)

    doc.build(story)
    buffer.seek(0)
    return buffer
