"""
Exact 3-Page BLUE ORIGIN Internship Offer Letter PDF Generator (ReportLab).
Matches the corporate Offer Letter visual template (top purple wave header,
circular white logo cutout, centered pale K watermark, footer icons & address bar,
HR stamp, 6-month / 45-day training terms, Rs.15,000/- stipend, and 5 domain paid tools).
"""

import io
import os
from django.conf import settings
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

PURPLE_MAIN = colors.HexColor("#0070F8")
PURPLE_DARK = colors.HexColor("#002080")
PURPLE_WATERMARK = colors.HexColor("#F4F8FF")
INK_TEXT = colors.HexColor("#111827")
MUTED_TEXT = colors.HexColor("#374151")


def _find_static_img(filename):
    for rel in (
        os.path.join("static", "img", filename),
        os.path.join("staticfiles", "img", filename),
    ):
        p = os.path.join(settings.BASE_DIR, rel)
        if os.path.exists(p):
            return p
    return None


def _draw_offer_page_chrome(canvas, doc):
    """Draw the exact official BLUE ORIGIN Offer Letter stationary background across every A4 page."""
    canvas.saveState()
    w, h = A4

    letterhead_path = _find_static_img("offer_letter_letterhead.jpg")
    if letterhead_path:
        canvas.drawImage(
            letterhead_path,
            0,
            0,
            width=w,
            height=h,
            preserveAspectRatio=False,
        )
        canvas.restoreState()
        return

    # Fallback vector letterhead only if static image is missing
    canvas.saveState()
    cx, cy = w * 0.50, h * 0.45
    canvas.setFillColor(PURPLE_WATERMARK)
    p = canvas.beginPath()
    p.moveTo(cx - 34 * mm, cy - 42 * mm)
    p.lineTo(cx - 16 * mm, cy - 42 * mm)
    p.lineTo(cx - 16 * mm, cy - 8 * mm)
    p.lineTo(cx + 18 * mm, cy - 42 * mm)
    p.lineTo(cx + 38 * mm, cy - 42 * mm)
    p.lineTo(cx - 1 * mm, cy - 2 * mm)
    p.lineTo(cx + 38 * mm, cy + 44 * mm)
    p.lineTo(cx + 18 * mm, cy + 44 * mm)
    p.lineTo(cx - 16 * mm, cy + 6 * mm)
    p.lineTo(cx - 16 * mm, cy + 44 * mm)
    p.lineTo(cx - 34 * mm, cy + 44 * mm)
    p.close()
    canvas.drawPath(p, stroke=0, fill=1)
    canvas.restoreState()
    canvas.restoreState()


def generate_offer_letter_pdf_bytes(ctx):
    """
    Generate the exact 3-page BLUE ORIGIN Internship Offer Letter PDF in memory.
    `ctx` keys: candidate_name, position, offer_code, start_date_str, end_date_str,
    issue_date_str, domain_short, stipend_monthly, tools_featured_5.
    """
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=35 * mm,
        bottomMargin=32 * mm,
        title=f"BLUE ORIGIN Offer Letter - {ctx.get('candidate_name', 'Candidate')}",
        author="BLUE ORIGIN PRIVATE LIMITED",
    )

    styles = getSampleStyleSheet()
    centered_title = ParagraphStyle(
        "OLTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=12.5,
        textColor=INK_TEXT,
        alignment=TA_CENTER,
        spaceAfter=14,
    )
    heading_left = ParagraphStyle(
        "OLHeadLeft",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=10.8,
        textColor=INK_TEXT,
        alignment=TA_LEFT,
        spaceBefore=8,
        spaceAfter=5,
    )
    heading_p2 = ParagraphStyle(
        "OLHeadP2",
        parent=heading_left,
        fontSize=10.3,
        spaceBefore=5,
        spaceAfter=2.5,
    )
    body = ParagraphStyle(
        "OLBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.8,
        leading=14.0,
        textColor=INK_TEXT,
        alignment=TA_LEFT,
        spaceAfter=6.5,
    )
    body_p2 = ParagraphStyle(
        "OLBodyP2",
        parent=body,
        fontSize=9.1,
        leading=12.4,
        spaceAfter=4,
    )
    summary_line = ParagraphStyle(
        "OLSum",
        parent=body,
        fontName="Helvetica-Bold",
        fontSize=9.8,
        spaceAfter=6,
    )
    bullet_s = ParagraphStyle(
        "OLBullet",
        parent=body,
        leftIndent=16,
        firstLineIndent=-10,
        spaceAfter=5,
    )

    pos = ctx["position"]
    domain_short = ctx["domain_short"]
    stipend_fmt = f"{int(ctx.get('stipend_monthly', 15000)):,}/-"

    story = []

    # ==================== PAGE 1 ====================
    story.append(Paragraph("Internship Offer Letter", centered_title))
    story.append(Paragraph(f"Dear <b>{ctx['candidate_name']}</b>,", body))
    story.append(Spacer(1, 2))
    story.append(Paragraph(
        f"We are pleased to offer you an internship as a <b>{pos}</b> with <b>Blue Origin Private Limited</b>. "
        f"This internship will provide practical experience, exposure to modern {domain_short} development, "
        f"and opportunities to work on real-world projects.",
        body,
    ))
    story.append(Spacer(1, 8))
    story.append(Paragraph("Internship Summary", heading_left))
    story.append(Paragraph(f"POSITION : {pos}", summary_line))
    story.append(Paragraph(f"OFFER ID : {ctx['offer_code']}", summary_line))
    story.append(Paragraph(f"DURATION : {ctx['start_date_str']} to {ctx['end_date_str']} (6 Months)", summary_line))
    story.append(Paragraph("EMPLOYMENT : Internship", summary_line))

    story.append(Paragraph("Role Overview", heading_left))
    story.append(Paragraph(
        "During the internship, you will work under the guidance of the assigned mentor and gain practical "
        "exposure through project-based tasks and structured learning activities. Responsibilities will be assigned "
        "based on business requirements, your skill level, and available opportunities. The internship will also help "
        "you improve your technical knowledge, problem-solving ability, and professional work practices. Your "
        "performance, conduct, and progress may be reviewed periodically throughout the internship.",
        body,
    ))

    story.append(Paragraph("Key Expectations", heading_left))
    for exp_item in (
        "Maintain professional conduct, punctuality, and regular communication with the reporting manager.",
        "Follow all information-security, confidentiality, acceptable-use, and data-protection requirements.",
        "Complete assigned learning tasks, documentation, reviews, and status updates within agreed timelines.",
        "Use company systems and credentials only for authorized internship activities.",
    ):
        story.append(Paragraph(f"&bull;&nbsp;&nbsp; {exp_item}", bullet_s))

    story.append(Spacer(1, 8))
    story.append(Paragraph(
        "<b>PPO &amp; Direct Referrals (32+ Collaborated Companies):</b> Upon successful internship completion and performance review, "
        "you are eligible to receive a <b>PPO (Pre-Placement Offer) with our 32+ collaborated companies</b> along with "
        "<b>direct referrals from those partner companies</b>.",
        body,
    ))

    story.append(PageBreak())

    # ==================== PAGE 2 ====================
    story.append(Paragraph("Internship Terms and Conditions", ParagraphStyle("OLTermsTitle", parent=heading_p2, fontSize=11.0, spaceBefore=0, spaceAfter=4)))

    story.append(Paragraph("1. Duration and commencement", heading_p2))
    story.append(Paragraph(
        "The internship will be for a period of <b>6 months</b>, including a <b>45 days training period</b> "
        "included within the internship tenure. The commencement date, attendance schedule, and team onboarding "
        "instructions will be communicated by HR or the reporting manager.",
        body_p2,
    ))

    story.append(Paragraph("2. Work arrangement", heading_p2))
    story.append(Paragraph(
        "The internship work arrangement may be offline or online depending on company requirements. You may be "
        "required to attend the Bengaluru office, approved client locations, or remote sessions based on training, "
        "meetings, evaluations, or operational needs.",
        body_p2,
    ))

    story.append(Paragraph("3. Stipend and expenses", heading_p2))
    story.append(Paragraph(
        f"The company will offer a monthly stipend of <b>Rs. {stipend_fmt}</b> to selected candidates. "
        "Candidates will gain hands-on industry experience by working on real-time projects. This opportunity "
        "provides practical exposure while earning a competitive stipend.",
        body_p2,
    ))

    story.append(Paragraph("4. Confidentiality and security", heading_p2))
    story.append(Paragraph(
        "You must protect confidential, proprietary, personal, client, and security-related information. Access "
        "credentials, reports, findings, screenshots, code, documents, and internal communication must not be "
        "shared without written authorization.",
        body_p2,
    ))

    story.append(Paragraph("5. Intellectual property", heading_p2))
    story.append(Paragraph(
        "Work products created as part of assigned internship activities, including documentation, scripts, reports, "
        "configurations, and research notes, will belong to Blue Origin Technologies Private Limited to the extent "
        "permitted by applicable law.",
        body_p2,
    ))

    story.append(Paragraph("6. Work Mode", heading_p2))
    story.append(Paragraph(
        "The work mode will be either Offline (WFO / Onsite) or Online (Remote), depending on the company requirements.",
        body_p2,
    ))

    story.append(Paragraph(f"7. Organization Paid Tools Included ({domain_short} - 5 Tools)", heading_p2))
    tool_rows = [["Tool Name", "Enterprise Use", "Monthly", "Yearly"]]
    for t in ctx.get("tools_featured_5", [])[:5]:
        tool_rows.append([
            Paragraph(f"<b>{t['name']}</b>", ParagraphStyle("TN", parent=body_p2, fontSize=8.0, leading=9.8, spaceAfter=0)),
            Paragraph(t["use_case"], ParagraphStyle("TU", parent=body_p2, fontSize=7.9, leading=9.8, spaceAfter=0)),
            f"Rs. {t['monthly_inr']}",
            f"Rs. {t['yearly_inr']}",
        ])
    tool_tbl = Table(tool_rows, colWidths=[52 * mm, 70 * mm, 24 * mm, 26 * mm])
    tool_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), PURPLE_DARK),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.0),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DCE7F5")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F8FF")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 2.8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.8),
    ]))
    story.append(tool_tbl)
    story.append(Spacer(1, 3))
    story.append(Paragraph(
        "<i>Note: 50% of organization tool licensing is paid by Blue Origin Pvt Ltd and 50% is refundable per policy; "
        "the remaining adjustment is debited in your first month's stipend.</i>",
        ParagraphStyle("OLNote", parent=body_p2, fontSize=8.0, leading=10.5, spaceAfter=0, textColor=MUTED_TEXT),
    ))

    story.append(PageBreak())

    # ==================== PAGE 3 ====================
    story.append(Paragraph(
        "By accepting this offer, you agree to adhere to the policies of <b>Blue Origin Private Limited</b>, including "
        "our anti-harassment, workplace conduct, and confidentiality policies, which apply to all interns.",
        body,
    ))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        "This letter constitutes the entire and exclusive agreement between you and <b>Blue Origin Private Limited</b> "
        "regarding your internship. It supersedes all previous discussions and agreements. Any changes or "
        "amendments must be made in writing and signed by both parties.",
        body,
    ))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        "We are excited to welcome you to the <b>Blue Origin Private Limited</b> team and look forward to your valuable "
        "contributions. We believe this internship will provide you with a rewarding and enriching experience.",
        body,
    ))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        "To confirm your acceptance of this offer, please sign below and return the signed letter at your earliest "
        "convenience. If you have any questions or require further clarification, please feel free to contact us.",
        body,
    ))
    story.append(Spacer(1, 14))
    story.append(Paragraph(
        "<b>I accept the internship with Blue Origin Private Limited under the terms and conditions set out in this letter.</b>",
        body,
    ))
    story.append(Spacer(1, 14))

    from reportlab.platypus import Flowable

    class _CorporateSealAndSign(Flowable):
        def __init__(self):
            super().__init__()
            self.width = 160 * mm
            self.height = 52 * mm

        def draw(self):
            c = self.canv
            c.saveState()
            stamp_path = _find_static_img("offer_letter_stamp_sign.png")
            if stamp_path:
                c.drawImage(
                    stamp_path,
                    0,
                    18 * mm,
                    width=34 * mm,
                    height=32.4 * mm,
                    preserveAspectRatio=True,
                    mask="auto",
                )
            else:
                cx, cy = 18 * mm, 34 * mm
                ink_seal = colors.HexColor("#001650")
                c.setStrokeColor(ink_seal)
                c.setLineWidth(1.5)
                c.circle(cx, cy, 14.5 * mm, stroke=1, fill=0)
                c.setFillColor(ink_seal)
                c.setFont("Helvetica-Bold", 6.0)
                c.drawCentredString(cx, cy, "BLUE ORIGIN PVT LTD")

            c.setFillColor(INK_TEXT)
            c.setFont("Helvetica", 10.0)
            c.drawString(0, 13 * mm, "Warm regards,")
            c.setFont("Helvetica-Bold", 10.2)
            c.drawString(0, 7.6 * mm, "KALYAN S")
            c.setFont("Helvetica", 10.0)
            c.drawString(0, 2.2 * mm, "Senior HR Manager")
            c.restoreState()

    story.append(_CorporateSealAndSign())
    story.append(Spacer(1, 20))
    sig_tbl = Table(
        [[
            Paragraph("SIGNATURE: _________________________", body),
            Paragraph(f"DATE: {ctx['issue_date_str']}", ParagraphStyle("OLRight", parent=body, alignment=2)),
        ]],
        colWidths=[105 * mm, 67 * mm],
    )
    story.append(sig_tbl)

    doc.build(story, onFirstPage=_draw_offer_page_chrome, onLaterPages=_draw_offer_page_chrome)
    return buf.getvalue()
