"""
Client Proposal & MVP Architecture PDF Generator Service.
Generates executive-grade, branded Condigence LLP PDF proposals directly from approved/staged agent packages.
"""
import io
from datetime import datetime, timezone
from typing import Any, Dict

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable,
)


def _safe_str(val: Any, default: str = "") -> str:
    if val is None:
        return default
    return str(val).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def generate_proposal_pdf(ticket_id: str, payload: Dict[str, Any]) -> bytes:
    """
    Compiles a complete branded Client Proposal & MVP Solution Blueprint PDF in memory.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=48,
        rightMargin=48,
        topMargin=48,
        bottomMargin=48,
    )

    styles = getSampleStyleSheet()
    c_primary = colors.HexColor("#0f172a")
    c_accent = colors.HexColor("#4f46e5")
    c_emerald = colors.HexColor("#059669")
    c_border = colors.HexColor("#cbd5e1")
    c_bg_light = colors.HexColor("#f8fafc")
    c_bg_header = colors.HexColor("#1e293b")

    title_style = ParagraphStyle(
        "PropTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=24,
        textColor=c_primary,
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "PropSub",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#475569"),
        spaceAfter=10,
    )
    h1_style = ParagraphStyle(
        "PropH1",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=16,
        textColor=c_accent,
        spaceBefore=12,
        spaceAfter=6,
        keepWithNext=True,
    )
    body_style = ParagraphStyle(
        "PropBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12.5,
        textColor=colors.HexColor("#1e293b"),
        spaceAfter=5,
    )
    th_style = ParagraphStyle(
        "PropTH",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11,
        textColor=colors.white,
    )
    td_style = ParagraphStyle(
        "PropTD",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.2,
        leading=11,
        textColor=c_primary,
    )
    td_bold = ParagraphStyle(
        "PropTDBold",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.2,
        leading=11,
        textColor=c_primary,
    )

    mvp = payload.get("mvp_proposal", {})
    plan = payload.get("project_delivery_plan", {})
    quo = payload.get("quotation", {})
    sow = payload.get("project_sow", {})
    staffing = payload.get("resource_allocation", {})

    client_name = _safe_str(payload.get("client_name") or mvp.get("client_name") or "Valued Client")
    project_name = _safe_str(
        payload.get("project_name")
        or plan.get("project_name")
        or mvp.get("project_name")
        or "AI Software Solution MVP"
    )
    timeline_weeks = plan.get("total_sprint_weeks") or mvp.get("timeline_weeks") or 3
    date_str = datetime.now(timezone.utc).strftime("%B %d, %Y")

    story = []

    # 1. Header Banner
    story.append(
        Paragraph(
            "CONDIGENCE LLP — ENTERPRISE AI &amp; SOFTWARE SOLUTIONS",
            ParagraphStyle("Brand", fontName="Helvetica-Bold", fontSize=9, leading=11, textColor=c_accent),
        )
    )
    story.append(Paragraph(f"Official Proposal &amp; MVP Blueprint: {project_name}", title_style))
    story.append(
        Paragraph(
            f"<b>Prepared For:</b> {client_name} &nbsp;|&nbsp; <b>Date:</b> {date_str} &nbsp;|&nbsp; "
            f"<b>Reference ID:</b> #{_safe_str(ticket_id)} &nbsp;|&nbsp; <b>Delivery Target:</b> {timeline_weeks} Weeks",
            subtitle_style,
        )
    )
    story.append(HRFlowable(width="100%", thickness=1.5, color=c_accent, spaceBefore=0, spaceAfter=10))

    # 2. Executive Vision
    vision = _safe_str(
        plan.get("executive_vision")
        or mvp.get("summary")
        or f"End-to-end delivery of {project_name} designed for rapid production deployment and measurable ROI."
    )
    story.append(Paragraph("1. Executive Solution Vision", h1_style))
    story.append(Paragraph(vision, body_style))

    # 3. User Journeys (from Hero ProjectAgent)
    journeys = plan.get("user_journeys", [])
    if journeys:
        story.append(Paragraph("2. Interactive User Journeys &amp; Experience Flows", h1_style))
        j_data = [[
            Paragraph("Scenario", th_style),
            Paragraph("Trigger &amp; Flow Steps", th_style),
            Paragraph("Business Outcome", th_style),
        ]]
        for j in journeys:
            steps_txt = "<br/>".join([f"• {_safe_str(s)}" for s in j.get("steps", [])])
            j_data.append([
                Paragraph(f"<b>{_safe_str(j.get('scenario'))}</b>", td_bold),
                Paragraph(f"<i>Trigger: {_safe_str(j.get('trigger'))}</i><br/>{steps_txt}", td_style),
                Paragraph(_safe_str(j.get("outcome")), td_style),
            ])
        t_j = Table(j_data, colWidths=[125, 250, 141])
        t_j.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), c_bg_header),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.5, c_border),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, c_bg_light]),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ])
        )
        story.append(t_j)

    # 4. System Architecture Blueprint
    arch = plan.get("system_architecture", {})
    if arch:
        story.append(Paragraph("3. Target System Architecture &amp; Security Stack", h1_style))
        apis = arch.get("external_apis", [])
        apis_str = ", ".join([_safe_str(a) for a in apis]) if isinstance(apis, list) else _safe_str(apis)
        arch_data = [
            [Paragraph("Layer", th_style), Paragraph("Recommended Technology &amp; Design", th_style)],
            [Paragraph("Frontend / Channel", td_bold), Paragraph(_safe_str(arch.get("frontend")), td_style)],
            [Paragraph("Backend &amp; Orchestration", td_bold), Paragraph(_safe_str(arch.get("backend")), td_style)],
            [Paragraph("Database &amp; Cache", td_bold), Paragraph(_safe_str(arch.get("database")), td_style)],
            [Paragraph("AI Engine", td_bold), Paragraph(_safe_str(arch.get("ai_engine")), td_style)],
            [Paragraph("External APIs", td_bold), Paragraph(apis_str, td_style)],
            [Paragraph("Security &amp; Privacy", td_bold), Paragraph(_safe_str(arch.get("security_layer")), td_style)],
        ]
        t_arch = Table(arch_data, colWidths=[130, 386])
        t_arch.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), c_bg_header),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.5, c_border),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, c_bg_light]),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ])
        )
        story.append(t_arch)

    # 5. Scope Boundary: P0 MVP vs P1 Future Roadmap
    scope_boundary = plan.get("p0_vs_p1_scope", {})
    p0_items = scope_boundary.get("p0_mvp_features") or [f.get("feature") for f in mvp.get("p0_features", [])]
    p1_items = scope_boundary.get("p1_future_roadmap") or ["Multi-channel voice &amp; advanced analytics"]
    if p0_items:
        story.append(Paragraph("4. Scope Boundary: Phase 1 MVP (P0) vs Future Roadmap (P1)", h1_style))
        p0_txt = "<br/>".join([f"✓ {_safe_str(x)}" for x in p0_items])
        p1_txt = "<br/>".join([f"→ {_safe_str(x)}" for x in p1_items])
        s_data = [
            [Paragraph("Phase 1 MVP Scope (Included in Sprint)", th_style), Paragraph("Phase 2 Future Enhancements (P1)", th_style)],
            [Paragraph(p0_txt, td_style), Paragraph(p1_txt, td_style)],
        ]
        t_s = Table(s_data, colWidths=[270, 246])
        t_s.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), c_bg_header),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.5, c_border),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ])
        )
        story.append(t_s)

    # 6. Commercial Quotation & 18% GST
    story.append(Paragraph("5. Commercial Quotation &amp; Payment Milestones", h1_style))
    currency = _safe_str(quo.get("currency", "INR"))
    line_items = quo.get("line_items", [])
    q_data = [[
        Paragraph("Description / Module", th_style),
        Paragraph("Effort / Qty", th_style),
        Paragraph(f"Amount ({currency})", th_style),
    ]]
    for item in line_items:
        amt = item.get("total", item.get("amount", 0))
        q_data.append([
            Paragraph(_safe_str(item.get("item") or item.get("description") or "Engineering Services"), td_style),
            Paragraph(_safe_str(item.get("hours") or item.get("quantity") or "-"), td_style),
            Paragraph(f"{float(amt):,.2f}", td_style),
        ])
    subtotal = float(quo.get("subtotal", 0))
    gst = float(quo.get("gst_amount", subtotal * 0.18))
    grand_total = float(quo.get("grand_total", subtotal + gst))
    q_data.append([Paragraph("<b>Subtotal</b>", td_bold), Paragraph("", td_style), Paragraph(f"<b>{subtotal:,.2f}</b>", td_bold)])
    q_data.append([Paragraph("<b>GST (18%)</b>", td_bold), Paragraph("", td_style), Paragraph(f"<b>{gst:,.2f}</b>", td_bold)])
    q_data.append([
        Paragraph("<b>TOTAL PROJECT INVESTMENT (Incl. 18% GST)</b>", ParagraphStyle("Tot", parent=td_bold, textColor=c_emerald)),
        Paragraph("", td_style),
        Paragraph(f"<b>{currency} {grand_total:,.2f}</b>", ParagraphStyle("TotV", parent=td_bold, textColor=c_emerald)),
    ])
    t_q = Table(q_data, colWidths=[290, 96, 130])
    t_q.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), c_bg_header),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("GRID", (0, 0), (-1, -1), 0.5, c_border),
            ("ROWBACKGROUNDS", (0, 1), (-1, -4), [colors.white, c_bg_light]),
            ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#ecfdf5")),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ])
    )
    story.append(t_q)
    story.append(Spacer(1, 6))

    # Milestones
    milestones = plan.get("milestones", [])
    if milestones:
        m_data = [[
            Paragraph("Sprint Milestone", th_style),
            Paragraph("Key Deliverables &amp; Acceptance Criteria", th_style),
            Paragraph("Payment Split", th_style),
        ]]
        for m in milestones:
            deliv = ", ".join([_safe_str(d) for d in m.get("deliverables", [])])
            acc = _safe_str(m.get("acceptance_criteria", ""))
            m_data.append([
                Paragraph(f"<b>{_safe_str(m.get('milestone'))}</b><br/>({m.get('duration_days', 5)} days)", td_bold),
                Paragraph(f"{deliv}<br/><i>Acceptance: {acc}</i>", td_style),
                Paragraph(f"<b>{_safe_str(m.get('payment_percentage'))}</b>", td_bold),
            ])
        t_m = Table(m_data, colWidths=[145, 291, 80])
        t_m.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), c_bg_header),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.5, c_border),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, c_bg_light]),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ])
        )
        story.append(t_m)

    # 7. Legal SOW & Sign-Off
    story.append(Paragraph("6. Statement of Work (SOW), Legal Terms &amp; Client Sign-Off", h1_style))
    story.append(
        Paragraph(
            f"• <b>SOW Reference:</b> {_safe_str(sow.get('sow_number', 'SOW-2026-COND'))} &nbsp;|&nbsp; "
            f"<b>Governing Law:</b> {_safe_str(sow.get('governing_law', 'Laws of India'))}<br/>"
            f"• <b>Intellectual Property:</b> {_safe_str(sow.get('ip_assignment', '100% exclusive client IP assignment upon final payment settlement.'))}<br/>"
            f"• <b>Confidentiality &amp; Warranty:</b> 3-Year Mutual NDA, Indian DPDP Act 2023 compliance, and "
            f"{_safe_str(sow.get('warranty_period_days', 30))}-day post-launch bug-fix warranty.",
            body_style,
        )
    )
    cta = _safe_str(plan.get("client_cta", "Reply 'Agree to Build' or sign below to initiate Milestone 1 kickoff immediately."))
    story.append(Spacer(1, 6))
    story.append(
        Paragraph(
            f"<b>Next Step (Kickoff Authorization):</b> {cta}",
            ParagraphStyle("CTA", parent=body_style, textColor=c_accent, backColor=c_bg_light, borderPadding=6),
        )
    )
    story.append(Spacer(1, 14))
    sig_data = [
        [
            Paragraph("<b>For Condigence LLP</b><br/><br/>Authorized Signatory / AI CEO Office<br/>Date: " + date_str, td_style),
            Paragraph(f"<b>Accepted For {client_name}</b><br/><br/>Client Signature: _______________________<br/>Date: _______________", td_style),
        ]
    ]
    t_sig = Table(sig_data, colWidths=[258, 258])
    t_sig.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.5, c_border), ("INNERGRID", (0, 0), (-1, -1), 0.5, c_border), ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    story.append(t_sig)

    doc.build(story)
    return buffer.getvalue()
