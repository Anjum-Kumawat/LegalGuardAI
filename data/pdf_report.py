# data/pdf_report.py — Generate professional PDF audit reports (with QR code)

import io
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm, mm
from reportlab.lib.colors import HexColor, black, white
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether, Image as RLImage,
)

from data.qr_generator import generate_qr_png


COLOR_PRIMARY = HexColor("#6366f1")
COLOR_ACCENT  = HexColor("#8b5cf6")
COLOR_RED     = HexColor("#ef4444")
COLOR_YELLOW  = HexColor("#f59e0b")
COLOR_GREEN   = HexColor("#22c55e")
COLOR_GRAY    = HexColor("#64748b")
COLOR_BG      = HexColor("#f8fafc")


def _build_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Hero",         fontSize=28, leading=34, alignment=TA_CENTER, textColor=white, fontName="Helvetica-Bold", spaceAfter=6))
    styles.add(ParagraphStyle(name="HeroSub",      fontSize=11, leading=14, alignment=TA_CENTER, textColor=white, fontName="Helvetica"))
    styles.add(ParagraphStyle(name="SectionTitle", fontSize=16, leading=20, alignment=TA_LEFT,   textColor=COLOR_PRIMARY, fontName="Helvetica-Bold", spaceBefore=18, spaceAfter=8))
    styles.add(ParagraphStyle(name="BodyText2",    fontSize=10, leading=14, textColor=black, fontName="Helvetica"))
    styles.add(ParagraphStyle(name="Clause",       fontSize=9,  leading=12, textColor=HexColor("#334155"), fontName="Helvetica", leftIndent=8, rightIndent=8, spaceBefore=4, spaceAfter=4))
    styles.add(ParagraphStyle(name="ClauseHeader", fontSize=10, leading=13, textColor=black, fontName="Helvetica-Bold"))
    styles.add(ParagraphStyle(name="Small",        fontSize=8,  leading=10, textColor=COLOR_GRAY, fontName="Helvetica"))
    return styles


def _hero_table(url: str, region: str, lang: str, timestamp: str) -> Table:
    styles = _build_styles()
    data = [
        [Paragraph("⚖️ LegalGuard AI — Audit Report", styles["Hero"])],
        [Paragraph(
            f"<b>URL:</b> {url}  •  <b>Region:</b> {region}  •  "
            f"<b>Language:</b> {lang}  •  <b>Date:</b> {timestamp}",
            styles["HeroSub"]
        )],
    ]
    t = Table(data, colWidths=[18 * cm])
    t.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), COLOR_PRIMARY),
        ("TOPPADDING",    (0, 0), (-1, -1), 16),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 16),
        ("LEFTPADDING",   (0, 0), (-1, -1), 20),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 20),
    ]))
    return t


def _score_and_qr_table(score_info: dict, policy_url: str) -> Table:
    """Score card on left, QR code on right (scan to open policy)."""
    styles = _build_styles()
    grade_color = HexColor(score_info["color"])

    # Generate QR code for policy URL
    qr_img = None
    try:
        qr_bytes = generate_qr_png(policy_url or "https://legalguard.ai", box_size=5, border=1)
        qr_buf = io.BytesIO(qr_bytes)
        qr_img = RLImage(qr_buf, width=3.2 * cm, height=3.2 * cm)
    except Exception:
        qr_img = Paragraph("QR unavailable", styles["Small"])

    data = [
        [
            # Score cell
            [
                Paragraph(
                    f'<para align="center"><font size="48" color="{score_info["color"]}">'
                    f'<b>{score_info["grade"]}</b></font></para>',
                    styles["BodyText2"]
                ),
                Spacer(1, 4),
                Paragraph(f'<para align="center"><b>Score:</b> {score_info["score"]}/100</para>', styles["BodyText2"]),
            ],
            # Description cell
            [
                Paragraph(f"<b>Verdict:</b> {score_info['description']}", styles["BodyText2"]),
                Spacer(1, 6),
                Paragraph(
                    f"🔴 Violations: {score_info['violation_pct']}%  •  "
                    f"🟡 Caution: {score_info['caution_pct']}%  •  "
                    f"🟢 Compliant: {score_info['compliant_pct']}%",
                    styles["Small"]
                ),
            ],
            # QR code cell
            [
                qr_img,
                Paragraph('<para align="center">📱 Scan to open policy</para>', styles["Small"]),
            ],
        ],
    ]
    t = Table(data, colWidths=[4.5 * cm, 10 * cm, 3.5 * cm])
    t.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), COLOR_BG),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN",         (2, 0), (2, -1), "CENTER"),
        ("LEFTPADDING",   (0, 0), (-1, -1), 12),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 12),
        ("TOPPADDING",    (0, 0), (-1, -1), 14),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 14),
        ("BOX",           (0, 0), (-1, -1), 1, grade_color),
        ("LINEBEFORE",    (2, 0), (2, -1), 0.5, HexColor("#cbd5e1")),
    ]))
    return t


def _summary_table(summary: dict, total: int) -> Table:
    data = [
        ["🔴 Violations",    f"{summary.get('violation', 0)} ({100*summary.get('violation',0)/max(total,1):.1f}%)"],
        ["🟡 Caution",       f"{summary.get('caution',   0)} ({100*summary.get('caution',0)/max(total,1):.1f}%)"],
        ["🟢 Compliant",     f"{summary.get('compliant', 0)} ({100*summary.get('compliant',0)/max(total,1):.1f}%)"],
        ["📋 Total Clauses", f"{total}"],
    ]
    t = Table(data, colWidths=[5 * cm, 13 * cm])
    t.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0), HexColor("#fef2f2")),
        ("BACKGROUND",    (0, 1), (-1, 1), HexColor("#fffbeb")),
        ("BACKGROUND",    (0, 2), (-1, 2), HexColor("#f0fdf4")),
        ("BACKGROUND",    (0, 3), (-1, 3), COLOR_BG),
        ("FONTNAME",      (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE",      (0, 0), (-1, -1), 10),
        ("LEFTPADDING",   (0, 0), (-1, -1), 12),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 12),
        ("TOPPADDING",    (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("GRID",          (0, 0), (-1, -1), 0.5, HexColor("#e2e8f0")),
    ]))
    return t


def _clause_block(item: dict, region: str, index: int, styles) -> list:
    tab = item["confidence_tab"]
    tab_colors = {
        "violation": (COLOR_RED,    "🔴 VIOLATION",  HexColor("#fef2f2")),
        "caution":   (COLOR_YELLOW, "🟡 CAUTION",    HexColor("#fffbeb")),
        "compliant": (COLOR_GREEN,  "🟢 COMPLIANT",  HexColor("#f0fdf4")),
    }
    color, label, bg = tab_colors[tab]

    text = item["text"][:500] + ("..." if len(item["text"]) > 500 else "")
    # Escape reportlab-unsafe characters
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    matched_phrases = ""
    if item.get("matched_phrases"):
        phrases = ", ".join(f'"{p}"' for p in item["matched_phrases"])
        matched_phrases = f"<br/><b>🔎 Keywords:</b> <i>{phrases}</i>"

    header = (
        f'<font color="{color.hexval()}"><b>{label}</b></font>  •  '
        f'<b>Category:</b> {item["category"]}  •  '
        f'<b>AI Confidence:</b> {int(item["ai_confidence"] * 100)}%'
    )
    body = (
        f'<b>Clause:</b> {text}<br/>'
        f'<b>{region} Regulation:</b> {item["regulation"]}<br/>'
        f'<b>Why it matters:</b> {item["explanation"]}'
        f'{matched_phrases}'
    )

    block = Table(
        [[Paragraph(f"#{index}. {header}", styles["ClauseHeader"])],
         [Paragraph(body, styles["Clause"])]],
        colWidths=[18 * cm],
    )
    block.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), bg),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("BOX",           (0, 0), (-1, -1), 0.5, color),
    ]))
    return [KeepTogether([block, Spacer(1, 6)])]


def generate_pdf_report(report: dict, score_info: dict, url: str, region: str) -> bytes:
    """Generates a PDF audit report. Returns PDF bytes."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=1.5 * cm, rightMargin=1.5 * cm,
        topMargin=1.5 * cm, bottomMargin=1.5 * cm,
    )
    styles = _build_styles()
    story = []

    timestamp = datetime.now().strftime("%B %d, %Y at %H:%M")
    story.append(_hero_table(url, region, report.get("lang_name", "English"), timestamp))
    story.append(Spacer(1, 12))

    # Score + QR in one row
    story.append(Paragraph("📊 Overall Score", styles["SectionTitle"]))
    story.append(_score_and_qr_table(score_info, report.get("policy_url")))
    story.append(Spacer(1, 10))

    # Summary
    story.append(Paragraph("📈 Breakdown", styles["SectionTitle"]))
    story.append(_summary_table(report["summary"], report["total_clauses"]))
    story.append(Spacer(1, 10))

    # Policy source
    story.append(Paragraph(
        f'<b>Policy source:</b> <font color="{COLOR_PRIMARY.hexval()}">'
        f'{report.get("policy_url", "N/A")}</font>',
        styles["BodyText2"]
    ))
    if report.get("was_translated"):
        story.append(Spacer(1, 4))
        story.append(Paragraph(
            f'<i>🌐 This policy was automatically translated from '
            f'{report["lang_name"]} to English for analysis.</i>',
            styles["Small"]
        ))
    story.append(Spacer(1, 10))

    # Violations
    violations = [i for i in report["flagged"] if i["confidence_tab"] == "violation"]
    if violations:
        story.append(PageBreak())
        story.append(Paragraph(f"🔴 Violations ({len(violations)})", styles["SectionTitle"]))
        for idx, item in enumerate(violations[:30], start=1):
            story.extend(_clause_block(item, region, idx, styles))
        if len(violations) > 30:
            story.append(Paragraph(
                f"<i>... and {len(violations) - 30} more violations. See the dashboard for full list.</i>",
                styles["Small"]
            ))

    # Caution
    cautions = [i for i in report["flagged"] if i["confidence_tab"] == "caution"]
    if cautions:
        story.append(PageBreak())
        story.append(Paragraph(f"🟡 Caution ({len(cautions)})", styles["SectionTitle"]))
        for idx, item in enumerate(cautions[:20], start=1):
            story.extend(_clause_block(item, region, idx, styles))
        if len(cautions) > 20:
            story.append(Paragraph(
                f"<i>... and {len(cautions) - 20} more caution clauses.</i>",
                styles["Small"]
            ))

    # Footer
    story.append(Spacer(1, 16))
    story.append(Paragraph(
        "<i>Generated by LegalGuard AI • Hybrid Legal-BERT + rule-based T&amp;C auditor</i>",
        styles["Small"]
    ))

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()
