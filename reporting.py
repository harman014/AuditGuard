"""Evidence-grade PDF workpaper generation for AuditGuard.

Creates concise, professional audit workpapers in PDF format from AI-assisted
or rule-based findings.  Uses ReportLab for PDF composition with a clean,
minimal styling consistent with the linient design system.

Workpapers are intended for auditor review and approval before reliance or
distribution.  Each finding includes the 5 C's framework (Criteria, Condition,
Cause, Consequence, Corrective Action) with policy citations.
"""

from __future__ import annotations

from datetime import datetime, timezone
from html import escape
from io import BytesIO
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _footer(canvas, document) -> None:
    """Draw a subtle footer line and page number on every page."""
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#CBD5E1"))
    canvas.line(18 * mm, 14 * mm, document.pagesize[0] - 18 * mm, 14 * mm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#64748B"))
    canvas.drawString(18 * mm, 9 * mm, "AuditGuard | Audit workpaper | Confidential")
    canvas.drawRightString(document.pagesize[0] - 18 * mm, 9 * mm, f"Page {document.page}")
    canvas.restoreState()


def _finding_blocks(finding_text: str, styles) -> list:
    """Parse a 5 C's finding string into reportlab Paragraph blocks.

    Expected finding_text format (markdown with ## headings):
        ## Criteria
        <text>
        ## Condition
        <text>
        ## Cause
        <text>
        ## Consequence
        <text>
        ## Corrective Action
        <text>
    """
    blocks: list = []
    body: list = []
    for raw_line in finding_text.splitlines():
        line = raw_line.strip()
        if line.startswith("## "):
            if body:
                blocks.append(Paragraph("<br/>".join(body), styles["BodyText"]))
                body = []
            blocks.append(Spacer(1, 3 * mm))
            # Strip the "## " prefix and use Heading2 style
            blocks.append(Paragraph(escape(line[3:]), styles["Heading2"]))
        elif line:
            body.append(escape(line))
    if body:
        blocks.append(Paragraph("<br/>".join(body), styles["BodyText"]))
    return blocks


def build_audit_workpaper_pdf(findings: list[dict[str, Any]], policy_version: str) -> bytes:
    """Create a concise PDF workpaper from approved/generated findings.

    Each finding is expected to be a dict with at least:
      - Transaction_ID: the transaction identifier
      - finding_text: markdown-formatted 5 C's text

    The output is a byte string containing the complete PDF, ready for download.
    """
    output = BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=20 * mm,
        title="AuditGuard Audit Workpaper",
        author="AuditGuard",
    )
    styles = getSampleStyleSheet()

    # Linient-coloured style overrides (cool grays, no neon)
    colors_hex = {
        "title_bg": "#F8FAFC",
        "title_fg": "#0F172A",
        "heading2_fg": "#1D4ED8",
        "heading2_bg": "transparent",
        "body_text_color": "#0F172A",
        "body_text_leading": 14,
        "table_header_bg": "#E2E8F0",
        "table_header_fg": "#0F172A",
        "table_grid": "#CBD5E1",
        "footer_line": "#CBD5E1",
        "footer_text": "#64748B",
    }

    styles.add(ParagraphStyle(name="TitleBlue", parent=styles["Title"], textColor=colors.HexColor("#0F172A"), spaceAfter=4 * mm))
    styles["Heading2"].textColor = colors.HexColor("#1D4ED8")
    styles["Heading2"].spaceBefore = 2 * mm
    styles["BodyText"].leading = 14

    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    story: list = [
        Paragraph("AuditGuard Audit Workpaper", styles["TitleBlue"]),
        Paragraph("Continuous Audit & Compliance Engine", styles["Heading2"]),
        Spacer(1, 4 * mm),
        Table(
            [["Workpaper generated", generated_at], ["Policy version", escape(policy_version)], ["Findings included", str(len(findings))]],
            colWidths=[48 * mm, 116 * mm],
            style=TableStyle([
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#E2E8F0")),
                ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#0F172A")),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("PADDING", (0, 0), (-1, -1), 7),
            ]),
        ),
        Spacer(1, 7 * mm),
        Paragraph(
            "Scope and conclusion: This workpaper contains draft audit findings for reviewer sign-off. "
            "Each item remains subject to auditor review and approval before reliance or distribution.",
            styles["BodyText"],
        ),
    ]

    for index, finding in enumerate(findings):
        story.append(PageBreak())
        story.append(
            Paragraph(f"Finding {index + 1}: Transaction {escape(str(finding['Transaction_ID']))}", styles["Heading1"])
        )
        story.extend(_finding_blocks(str(finding["finding_text"]), styles))

    document.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return output.getvalue()