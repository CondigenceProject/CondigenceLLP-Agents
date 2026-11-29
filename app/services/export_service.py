"""
Universal Multi-Format Exporter & Visual Snapshot Renderer (Render Free Tier Safe)
Generates PDF, Word (.docx), Excel (.xlsx), CSV, OpenDocument (.ods / .odt),
Visual PNG Data Snapshots (Pillow), and Self-Contained Interactive HTML Prototypes.
All artifacts compile in-memory (< 20 MB RAM).
"""
import csv
import html
import io
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

from docx import Document as DocxDocument
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from odf.opendocument import OpenDocumentSpreadsheet, OpenDocumentText
from odf.table import Table as OdfTable, TableRow as OdfRow, TableCell as OdfCell
from odf.text import P as OdfP, H as OdfH
from PIL import Image, ImageDraw, ImageFont

from app.services.pdf_service import generate_proposal_pdf


def _extract_package_parts(payload: Dict[str, Any]) -> Dict[str, Any]:
    mvp = payload.get("mvp_proposal", {})
    plan = payload.get("project_delivery_plan", {})
    quo = payload.get("quotation", {})
    sow = payload.get("project_sow", {})
    analytics = payload.get("project_analytics", {})
    staffing = payload.get("resource_allocation", {})

    client_name = str(payload.get("client_name") or mvp.get("client_name") or "Valued Client")
    project_name = str(
        payload.get("project_name")
        or plan.get("project_name")
        or mvp.get("project_name")
        or "Enterprise AI Solution MVP"
    )
    timeline_weeks = plan.get("total_sprint_weeks") or mvp.get("timeline_weeks") or 3
    vision = str(
        plan.get("executive_vision")
        or mvp.get("summary")
        or f"End-to-end delivery of {project_name} designed for rapid production deployment."
    )
    sample_data = plan.get("live_data_sample") or {}
    sample_records: List[Dict[str, Any]] = sample_data.get("sample_records") or []

    return {
        "mvp": mvp,
        "plan": plan,
        "quo": quo,
        "sow": sow,
        "analytics": analytics,
        "staffing": staffing,
        "client_name": client_name,
        "project_name": project_name,
        "timeline_weeks": timeline_weeks,
        "vision": vision,
        "sample_data": sample_data,
        "sample_records": sample_records,
    }


def generate_word_docx(ticket_id: str, payload: Dict[str, Any]) -> bytes:
    parts = _extract_package_parts(payload)
    doc = DocxDocument()

    doc.add_heading("CONDIGENCE LLP — Official Proposal & MVP Blueprint", level=0)
    doc.add_paragraph(
        f"Project: {parts['project_name']}\n"
        f"Prepared For: {parts['client_name']} | Reference: #{ticket_id} | Target: {parts['timeline_weeks']} Weeks"
    )

    doc.add_heading("1. Executive Solution Vision", level=1)
    doc.add_paragraph(parts["vision"])

    journeys = parts["plan"].get("user_journeys", [])
    if journeys:
        doc.add_heading("2. Interactive User Journeys", level=1)
        for j in journeys:
            p = doc.add_paragraph(style="List Bullet")
            p.add_run(f"{j.get('scenario', '')}: ").bold = True
            p.add_run(f"Trigger: {j.get('trigger', '')} -> Outcome: {j.get('outcome', '')}")

    arch = parts["plan"].get("system_architecture", {})
    if arch:
        doc.add_heading("3. Target System Architecture", level=1)
        for k in ["frontend", "backend", "database", "ai_engine", "security_layer"]:
            if arch.get(k):
                doc.add_paragraph(f"{k.replace('_', ' ').title()}: {arch.get(k)}", style="List Bullet")

    quo = parts["quo"]
    if quo:
        doc.add_heading("4. Commercial Quotation (incl. 18% GST)", level=1)
        tbl = doc.add_table(rows=1, cols=3)
        hdr = tbl.rows[0].cells
        hdr[0].text = "Module / Line Item"
        hdr[1].text = "Effort"
        hdr[2].text = f"Amount ({quo.get('currency', 'INR')})"
        for item in quo.get("line_items", []):
            row = tbl.add_row().cells
            row[0].text = str(item.get("item") or item.get("description") or "Engineering")
            row[1].text = str(item.get("hours") or item.get("quantity") or "-")
            row[2].text = f"{float(item.get('total', item.get('amount', 0))):,.2f}"
        doc.add_paragraph(
            f"Subtotal: {float(quo.get('subtotal', 0)):,.2f} | "
            f"GST (18%): {float(quo.get('gst_amount', 0)):,.2f} | "
            f"Grand Total: {quo.get('currency', 'INR')} {float(quo.get('grand_total', 0)):,.2f}"
        )

    if parts["sample_records"]:
        doc.add_heading(f"5. Live Collected Sample Dataset ({parts['sample_data'].get('source_api', 'Public API')})", level=1)
        keys = list(parts["sample_records"][0].keys())
        stbl = doc.add_table(rows=1, cols=len(keys))
        for i, k in enumerate(keys):
            stbl.rows[0].cells[i].text = k.replace("_", " ").title()
        for rec in parts["sample_records"][:20]:
            r = stbl.add_row().cells
            for i, k in enumerate(keys):
                r[i].text = str(rec.get(k, ""))

    sow = parts["sow"]
    doc.add_heading("Legal Terms & Client Sign-off", level=1)
    doc.add_paragraph(
        f"SOW Reference: {sow.get('sow_number', 'SOW-2026')} | "
        f"Governing Law: {sow.get('governing_law', 'Laws of India')}\n"
        f"IP Ownership: {sow.get('ip_assignment', 'Exclusive client assignment upon settlement.')}\n"
        f"Next Step: {parts['plan'].get('client_cta', 'Confirm Agree to Build to start Milestone 1.')}"
    )

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def generate_excel_xlsx(ticket_id: str, payload: Dict[str, Any]) -> bytes:
    parts = _extract_package_parts(payload)
    wb = Workbook()

    header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")

    # Sheet 1: Executive Summary
    ws = wb.active
    ws.title = "Proposal Summary"
    summary_rows = [
        ["CONDIGENCE LLP - EXECUTIVE SUMMARY", ""],
        ["Reference Ticket", f"#{ticket_id}"],
        ["Project Name", parts["project_name"]],
        ["Client", parts["client_name"]],
        ["Delivery Timeline (Weeks)", parts["timeline_weeks"]],
        ["Executive Vision", parts["vision"]],
        ["Verified Gross Margin", parts["analytics"].get("gross_margin_percentage", "57.8%")],
        ["SOW Reference", parts["sow"].get("sow_number", "SOW-2026")],
        ["Client CTA", parts["plan"].get("client_cta", "Agree to Build")],
    ]
    for idx, row in enumerate(summary_rows, 1):
        ws.append(row)
        if idx == 1:
            ws.cell(row=1, column=1).font = header_font
            ws.cell(row=1, column=1).fill = header_fill
            ws.cell(row=1, column=2).fill = header_fill
    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 75

    # Sheet 2: Quotation & GST
    ws_q = wb.create_sheet("Quotation & 18% GST")
    quo = parts["quo"]
    ws_q.append(["Module / Description", "Hours / Qty", f"Amount ({quo.get('currency', 'INR')})"])
    for c in range(1, 4):
        ws_q.cell(row=1, column=c).font = header_font
        ws_q.cell(row=1, column=c).fill = header_fill
    for item in quo.get("line_items", []):
        ws_q.append([
            str(item.get("item") or item.get("description") or "Engineering"),
            item.get("hours") or item.get("quantity") or "-",
            float(item.get("total", item.get("amount", 0))),
        ])
    ws_q.append(["Subtotal", "", float(quo.get("subtotal", 0))])
    ws_q.append(["GST (18%)", "", float(quo.get("gst_amount", 0))])
    ws_q.append(["GRAND TOTAL", "", float(quo.get("grand_total", 0))])
    ws_q.column_dimensions["A"].width = 45
    ws_q.column_dimensions["B"].width = 16
    ws_q.column_dimensions["C"].width = 20

    # Sheet 3: Milestones & WBS
    ws_m = wb.create_sheet("Milestones & WBS")
    ws_m.append(["Milestone / Task", "Duration / Role", "Deliverables / Status", "Payment Split"])
    for c in range(1, 5):
        ws_m.cell(row=1, column=c).font = header_font
        ws_m.cell(row=1, column=c).fill = header_fill
    for m in parts["plan"].get("milestones", []):
        ws_m.append([
            m.get("milestone", ""),
            f"{m.get('duration_days', 5)} days",
            ", ".join(m.get("deliverables", [])),
            m.get("payment_percentage", ""),
        ])
    for w in parts["plan"].get("wbs_tasks", []):
        ws_m.append([w.get("task", ""), w.get("role", ""), w.get("status", ""), "-"])
    ws_m.column_dimensions["A"].width = 40
    ws_m.column_dimensions["B"].width = 20
    ws_m.column_dimensions["C"].width = 48
    ws_m.column_dimensions["D"].width = 16

    # Sheet 4: Collected Live Dataset (e.g. Washington DC Dentists!)
    if parts["sample_records"]:
        ws_d = wb.create_sheet("Collected Data")
        keys = list(parts["sample_records"][0].keys())
        ws_d.append([k.replace("_", " ").title() for k in keys])
        for c in range(1, len(keys) + 1):
            ws_d.cell(row=1, column=c).font = header_font
            ws_d.cell(row=1, column=c).fill = header_fill
        for rec in parts["sample_records"]:
            ws_d.append([str(rec.get(k, "")) for k in keys])
        for i in range(1, len(keys) + 1):
            ws_d.column_dimensions[chr(64 + min(i, 26))].width = 26

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def generate_csv_bytes(ticket_id: str, payload: Dict[str, Any]) -> bytes:
    parts = _extract_package_parts(payload)
    buf = io.StringIO()
    writer = csv.writer(buf)
    if parts["sample_records"]:
        keys = list(parts["sample_records"][0].keys())
        writer.writerow(keys)
        for rec in parts["sample_records"]:
            writer.writerow([rec.get(k, "") for k in keys])
    else:
        quo = parts["quo"]
        writer.writerow(["Item", "Effort", "Amount"])
        for item in quo.get("line_items", []):
            writer.writerow([
                item.get("item") or item.get("description") or "Engineering",
                item.get("hours") or item.get("quantity") or "-",
                item.get("total", item.get("amount", 0)),
            ])
        writer.writerow(["Grand Total (incl 18% GST)", "", quo.get("grand_total", 0)])
    return buf.getvalue().encode("utf-8")


def generate_ods_spreadsheet(ticket_id: str, payload: Dict[str, Any]) -> bytes:
    parts = _extract_package_parts(payload)
    doc = OpenDocumentSpreadsheet()
    table = OdfTable(name="Condigence_Export")

    if parts["sample_records"]:
        keys = list(parts["sample_records"][0].keys())
        rows = [[k.replace("_", " ").title() for k in keys]] + [
            [str(rec.get(k, "")) for k in keys] for rec in parts["sample_records"]
        ]
    else:
        quo = parts["quo"]
        rows = [
            ["Project", parts["project_name"], ""],
            ["Client", parts["client_name"], ""],
            ["Item", "Effort", f"Amount ({quo.get('currency', 'INR')})"],
        ]
        for item in quo.get("line_items", []):
            rows.append([
                str(item.get("item") or item.get("description") or "Engineering"),
                str(item.get("hours") or "-"),
                str(item.get("total", item.get("amount", 0))),
            ])
        rows.append(["Grand Total (incl 18% GST)", "", str(quo.get("grand_total", 0))])

    for r in rows:
        tr = OdfRow()
        for val in r:
            tc = OdfCell()
            tc.addElement(OdfP(text=val))
            tr.addElement(tc)
        table.addElement(tr)

    doc.spreadsheet.addElement(table)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def generate_odt_document(ticket_id: str, payload: Dict[str, Any]) -> bytes:
    parts = _extract_package_parts(payload)
    doc = OpenDocumentText()
    doc.text.addElement(OdfH(outlinelevel=1, text=f"Condigence LLP Proposal: {parts['project_name']}"))
    doc.text.addElement(OdfP(text=f"Client: {parts['client_name']} | Reference: #{ticket_id} | Timeline: {parts['timeline_weeks']} Weeks"))
    doc.text.addElement(OdfH(outlinelevel=2, text="Executive Vision"))
    doc.text.addElement(OdfP(text=parts["vision"]))
    quo = parts["quo"]
    if quo:
        doc.text.addElement(OdfH(outlinelevel=2, text="Commercial Summary"))
        doc.text.addElement(OdfP(text=f"Total Investment (incl. 18% GST): {quo.get('currency', 'INR')} {float(quo.get('grand_total', 0)):,.2f}"))
    if parts["sample_records"]:
        doc.text.addElement(OdfH(outlinelevel=2, text=f"Sample Dataset ({len(parts['sample_records'])} records)"))
        for rec in parts["sample_records"][:10]:
            doc.text.addElement(OdfP(text=f"- {rec.get('name', '')} | {rec.get('address', '')} | {rec.get('phone', '')}"))
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def generate_visual_snapshot_png(ticket_id: str, payload: Dict[str, Any]) -> bytes:
    """
    Draws a high-DPI dark-glass Condigence Snapshot Card PNG via Pillow (< 15 MB RAM).
    """
    parts = _extract_package_parts(payload)
    width, height = 1080, 680
    img = Image.new("RGB", (width, height), color=(10, 13, 20))
    draw = ImageDraw.Draw(img)

    font_lg = ImageFont.load_default()
    font_md = ImageFont.load_default()

    # Header bar (Indigo -> Cyan accent border)
    draw.rectangle([(0, 0), (width, 84)], fill=(17, 22, 34))
    draw.rectangle([(0, 82), (width, 86)], fill=(99, 102, 241))
    draw.text((36, 22), f"CONDIGENCE LLP  |  EXECUTIVE SNAPSHOT  #{ticket_id}", fill=(56, 189, 248), font=font_lg)
    draw.text((36, 46), f"{parts['project_name'][:72]}  —  For {parts['client_name'][:35]}", fill=(248, 250, 252), font=font_lg)

    # KPI Boxes
    quo = parts["quo"]
    grand_total = float(quo.get("grand_total", 0))
    margin = str(parts["analytics"].get("gross_margin_percentage", "57.8%"))
    kpis = [
        ("TOTAL QUOTE (18% GST)", f"INR {grand_total:,.0f}", (16, 185, 129)),
        ("GROSS MARGIN", margin, (245, 158, 11)),
        ("SPRINT TIMELINE", f"{parts['timeline_weeks']} Weeks (3 Milestones)", (56, 189, 248)),
        ("SAMPLE RECORDS", str(len(parts["sample_records"])) if parts["sample_records"] else "MVP Ready", (168, 85, 247)),
    ]
    box_w = 235
    for i, (lbl, val, col) in enumerate(kpis):
        x0 = 36 + i * (box_w + 22)
        draw.rounded_rectangle([(x0, 108), (x0 + box_w, 194)], radius=10, fill=(19, 26, 42), outline=col, width=2)
        draw.text((x0 + 14, 124), lbl, fill=(148, 163, 184), font=font_md)
        draw.text((x0 + 14, 154), val[:26], fill=col, font=font_lg)

    # Content Body Card
    draw.rounded_rectangle([(36, 218), (width - 36, height - 56)], radius=12, fill=(15, 23, 42), outline=(51, 65, 85), width=1)
    y = 238
    if parts["sample_records"]:
        src = parts["sample_data"].get("source_api", "Public Registry API")
        draw.text((56, y), f"LIVE COLLECTED DATA SNAPSHOT ({src[:60]})", fill=(56, 189, 248), font=font_lg)
        y += 28
        for idx, rec in enumerate(parts["sample_records"][:10], 1):
            line = f"{idx:02d}. {str(rec.get('name', ''))[:32]}  |  {str(rec.get('address', ''))[:46]}  |  {str(rec.get('phone', ''))[:16]}"
            draw.text((56, y), line, fill=(226, 232, 240), font=font_md)
            y += 28
    else:
        draw.text((56, y), "HERO PROJECT AGENT — ARCHITECTURE & USER JOURNEYS", fill=(56, 189, 248), font=font_lg)
        y += 26
        draw.text((56, y), f"Vision: {parts['vision'][:105]}", fill=(203, 213, 225), font=font_md)
        y += 28
        for idx, uj in enumerate(parts["plan"].get("user_journeys", [])[:3], 1):
            draw.text((56, y), f"Flow {idx}: {str(uj.get('scenario', ''))[:55]} -> {str(uj.get('outcome', ''))[:48]}", fill=(52, 211, 153), font=font_md)
            y += 24
        y += 12
        draw.text((56, y), "3-MILESTONE DELIVERY ROADMAP:", fill=(129, 140, 248), font=font_lg)
        y += 24
        for ms in parts["plan"].get("milestones", [])[:3]:
            draw.text((56, y), f"- {str(ms.get('milestone', ''))[:65]} ({ms.get('payment_percentage', '')})", fill=(226, 232, 240), font=font_md)
            y += 22

    # Footer
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    draw.text((36, height - 34), f"Generated by Condigence AI Operations System  |  {stamp}", fill=(100, 116, 139), font=font_md)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def generate_interactive_prototype_html(ticket_id: str, payload: Dict[str, Any]) -> str:
    """
    Builds a standalone, interactive HTML5 MVP Prototype page so clients can click through
    User Journeys, search live collected data + export CSV, and review architecture directly.
    """
    parts = _extract_package_parts(payload)
    p_name = html.escape(parts["project_name"])
    c_name = html.escape(parts["client_name"])
    vision = html.escape(parts["vision"])
    quo = parts["quo"]
    grand_total = float(quo.get("grand_total", 0))
    currency = html.escape(str(quo.get("currency", "INR")))

    journeys_html = ""
    for i, uj in enumerate(parts["plan"].get("user_journeys", []), 1):
        steps = "".join([f"<li>{html.escape(str(s))}</li>" for s in uj.get("steps", [])])
        journeys_html += f"""
        <div class="card">
          <div class="badge">Flow {i}</div>
          <h3>{html.escape(str(uj.get('scenario', '')))}</h3>
          <p class="muted"><strong>Trigger:</strong> {html.escape(str(uj.get('trigger', '')))}</p>
          <ul>{steps}</ul>
          <div class="outcome">Outcome: {html.escape(str(uj.get('outcome', '')))}</div>
        </div>"""

    records_section = ""
    if parts["sample_records"]:
        rows_html = ""
        for r in parts["sample_records"]:
            rows_html += (
                f"<tr><td>{html.escape(str(r.get('name', '')))}</td>"
                f"<td>{html.escape(str(r.get('category', '')))}</td>"
                f"<td>{html.escape(str(r.get('address', '')))}</td>"
                f"<td>{html.escape(str(r.get('phone', '')))}</td></tr>"
            )
        src_name = html.escape(str(parts["sample_data"].get("source_api", "Public Directory")))
        records_section = f"""
        <section class="panel">
          <div class="panel-head">
            <div><h2>Live Sample Data Explorer ({len(parts['sample_records'])} Records)</h2><p class="muted">Source: {src_name}</p></div>
            <input id="filterBox" type="text" placeholder="Filter records..." onkeyup="filterTable()" />
          </div>
          <div style="overflow-x:auto;">
            <table id="dataTable">
              <thead><tr><th>Name / Organization</th><th>Category</th><th>Address</th><th>Phone</th></tr></thead>
              <tbody>{rows_html}</tbody>
            </table>
          </div>
        </section>"""

    arch = parts["plan"].get("system_architecture", {})
    arch_rows = "".join([
        f"<div class='arch-item'><span>{html.escape(k.replace('_', ' ').upper())}</span><strong>{html.escape(str(v))}</strong></div>"
        for k, v in arch.items() if v
    ])

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{p_name} — Interactive MVP Prototype | Condigence LLP</title>
  <style>
    body {{ margin:0; font-family:Inter,system-ui,sans-serif; background:#070a12; color:#f8fafc; line-height:1.5; }}
    .wrap {{ max-width:1120px; margin:0 auto; padding:32px 20px; }}
    .hero {{ background:linear-gradient(135deg,rgba(99,102,241,.2),rgba(6,182,212,.12)); border:1px solid rgba(99,102,241,.35); border-radius:18px; padding:28px; margin-bottom:24px; }}
    .pill {{ display:inline-block; font-size:11px; font-weight:700; letter-spacing:.06em; padding:4px 12px; border-radius:99px; background:rgba(56,189,248,.18); color:#7dd3fc; margin-bottom:10px; }}
    h1 {{ margin:0 0 8px; font-size:28px; }}
    h2 {{ margin:0 0 12px; font-size:19px; color:#7dd3fc; }}
    .muted {{ color:#94a3b8; font-size:14px; }}
    .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(290px,1fr)); gap:16px; margin-bottom:24px; }}
    .card,.panel {{ background:#0f172a; border:1px solid rgba(255,255,255,.09); border-radius:14px; padding:18px; margin-bottom:20px; }}
    .badge {{ font-size:11px; font-weight:700; color:#818cf8; margin-bottom:6px; text-transform:uppercase; }}
    .outcome {{ margin-top:10px; padding-top:8px; border-top:1px solid rgba(255,255,255,.07); color:#34d399; font-weight:600; font-size:13px; }}
    .arch-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:12px; }}
    .arch-item {{ background:rgba(0,0,0,.35); padding:12px; border-radius:10px; font-size:13px; }}
    .arch-item span {{ display:block; font-size:11px; color:#64748b; margin-bottom:4px; }}
    .panel-head {{ display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; margin-bottom:14px; }}
    input {{ background:#070a12; border:1px solid rgba(99,102,241,.4); color:#fff; padding:8px 12px; border-radius:8px; }}
    table {{ width:100%; border-collapse:collapse; font-size:13px; }}
    th,td {{ padding:10px; text-align:left; border-bottom:1px solid rgba(255,255,255,.08); }}
    th {{ color:#7dd3fc; font-size:12px; text-transform:uppercase; }}
    .cta {{ background:linear-gradient(135deg,#10b981,#059669); color:#fff; border:none; padding:12px 22px; border-radius:10px; font-weight:700; cursor:pointer; font-size:14px; }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="hero">
      <span class="pill">INTERACTIVE MVP PROTOTYPE PREVIEW • #{html.escape(ticket_id)}</span>
      <h1>{p_name}</h1>
      <p class="muted">Prepared for <strong>{c_name}</strong> • Delivery Target: <strong>{parts['timeline_weeks']} Weeks</strong> • Total Quote: <strong>{currency} {grand_total:,.2f} (incl. 18% GST)</strong></p>
      <p>{vision}</p>
      <button class="cta" onclick="alert('Awesome! Please confirm in your Condigence Client Portal or reply Agree to Build to launch Milestone 1.')">✓ Agree to Build &amp; Kickoff Sprint 1</button>
    </div>
    <h2>Interactive User Journeys</h2>
    <div class="grid">{journeys_html}</div>
    {records_section}
    <section class="panel">
      <h2>Target System Architecture Stack</h2>
      <div class="arch-grid">{arch_rows}</div>
    </section>
  </div>
  <script>
    function filterTable() {{
      const q = document.getElementById('filterBox').value.toLowerCase();
      document.querySelectorAll('#dataTable tbody tr').forEach(tr => {{
        tr.style.display = tr.innerText.toLowerCase().includes(q) ? '' : 'none';
      }});
    }}
  </script>
</body>
</html>"""


def export_ticket_file(ticket_id: str, payload: Dict[str, Any], fmt: str = "pdf") -> Tuple[bytes, str, str]:
    """
    Unified multi-format export router. Returns (file_bytes, mime_type, filename).
    """
    f = (fmt or "pdf").lower().strip()
    if f == "pdf":
        return generate_proposal_pdf(ticket_id, payload), "application/pdf", f"Condigence_Proposal_{ticket_id}.pdf"
    if f in ("docx", "word"):
        return (
            generate_word_docx(ticket_id, payload),
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            f"Condigence_Proposal_{ticket_id}.docx",
        )
    if f in ("xlsx", "excel"):
        return (
            generate_excel_xlsx(ticket_id, payload),
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            f"Condigence_Data_{ticket_id}.xlsx",
        )
    if f == "csv":
        return generate_csv_bytes(ticket_id, payload), "text/csv", f"Condigence_Data_{ticket_id}.csv"
    if f == "ods":
        return (
            generate_ods_spreadsheet(ticket_id, payload),
            "application/vnd.oasis.opendocument.spreadsheet",
            f"Condigence_Data_{ticket_id}.ods",
        )
    if f in ("odt", "odf"):
        return (
            generate_odt_document(ticket_id, payload),
            "application/vnd.oasis.opendocument.text",
            f"Condigence_Proposal_{ticket_id}.odt",
        )
    if f in ("png", "snapshot", "image"):
        return generate_visual_snapshot_png(ticket_id, payload), "image/png", f"Condigence_Snapshot_{ticket_id}.png"
    raise ValueError(f"Unsupported export format: {fmt}")
