"""Multi-format exporters: DOCX, multi-tab XLSX, PDF, JSON, and Markdown."""

from __future__ import annotations

import io
import json
from datetime import date
from typing import Any, Literal

import docx
import openpyxl
from docx.shared import Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from ..db.models import CompletenessCheck, Finding, Project


def export_bundle(
    project: Project,
    completeness: list[CompletenessCheck],
    findings: list[Finding],
    fmt: Literal["docx", "xlsx", "pdf", "json", "md"],
) -> tuple[bytes, str, str]:
    """Generate (bytes, media_type, filename) for the requested format."""
    stamp = date.today().isoformat()
    safe_code = "".join(c if c.isalnum() or c in "-_" else "_" for c in project.code)

    if fmt == "json":
        payload = {
            "project": {
                "project_id": str(project.project_id),
                "code": project.code,
                "name": project.name,
                "project_type": project.project_type,
                "lane_upgrade": project.lane_upgrade,
            },
            "generated_on": stamp,
            "completeness": [
                {
                    "key": c.required_item_key,
                    "display_name": c.display_name,
                    "state": c.state,
                    "reason": c.reason,
                }
                for c in completeness
            ],
            "findings": [
                {
                    "finding_id": str(f.finding_id),
                    "rule_id": f.rule_id,
                    "engine": f.engine,
                    "severity": f.severity,
                    "status": f.status,
                    "boq_classification": f.boq_classification,
                    "title": f.title,
                    "finding_text": f.finding_text,
                    "code_ref": f.code_ref,
                    "suggested_action": f.suggested_action,
                    "evidence": f.evidence_json,
                }
                for f in findings
            ],
        }
        return json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8"), "application/json", f"{safe_code}_audit_{stamp}.json"

    if fmt == "md":
        lines = [
            f"# DPR-AuditAI Review Memorandum — {project.code}",
            "",
            f"**Project:** {project.name} ({project.project_type}, {project.lane_upgrade})  ",
            f"**Generated:** {stamp}  ",
            f"**Findings:** {len(findings)}",
            "",
            "## Document Completeness Matrix",
            "",
            "| Requirement | State | Notes |",
            "| --- | --- | --- |",
        ]
        for c in completeness:
            lines.append(f"| {c.display_name} | {c.state} | {c.reason} |")
        lines += ["", "## Findings", ""]
        for idx, f in enumerate(findings, 1):
            lines.append(f"### {idx}. [{f.severity}] {f.title} (`{f.rule_id}` · `{f.status}`)")
            lines.append("")
            lines.append(f.finding_text)
            if f.boq_classification:
                lines.append(f"- **BOQ Classification:** {f.boq_classification}")
            if f.code_ref:
                lines.append(f"- **Code Ref:** {f.code_ref}")
            lines.append("")
        return "\n".join(lines).encode("utf-8"), "text/markdown; charset=utf-8", f"{safe_code}_memo_{stamp}.md"

    if fmt == "xlsx":
        wb = openpyxl.Workbook()
        ws_sum = wb.active
        ws_sum.title = "Summary"
        ws_sum.append(["Project Code", project.code])
        ws_sum.append(["Project Name", project.name])
        ws_sum.append(["Contract Mode", project.project_type])
        ws_sum.append(["Lane Config", project.lane_upgrade])
        ws_sum.append(["Generated On", stamp])
        ws_sum.append(["Total Findings", len(findings)])

        ws_comp = wb.create_sheet("Completeness")
        ws_comp.append(["Key", "Document Requirement", "Conditional", "State", "Reason"])
        for c in completeness:
            ws_comp.append([c.required_item_key, c.display_name, c.is_conditional, c.state, c.reason])

        ws_find = wb.create_sheet("Findings")
        ws_find.append(["Rule ID", "Engine", "Severity", "Status", "BOQ Class", "Title", "Finding", "Code Ref", "Action"])
        for f in findings:
            ws_find.append([f.rule_id, f.engine, f.severity, f.status, f.boq_classification or "", f.title, f.finding_text, f.code_ref or "", f.suggested_action or ""])

        ws_boq = wb.create_sheet("BOQ Audit")
        ws_boq.append(["Rule ID", "Classification", "Status", "Severity", "Title", "Details"])
        for f in findings:
            if f.engine == "B" or f.boq_classification:
                ws_boq.append([f.rule_id, f.boq_classification or "", f.status, f.severity, f.title, f.finding_text])

        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", f"{safe_code}_audit_{stamp}.xlsx"

    if fmt == "docx":
        doc = docx.Document()
        h = doc.add_heading(f"DPR-AuditAI Review Memorandum — {project.code}", level=0)
        if h.runs:
            h.runs[0].font.color.rgb = RGBColor.from_string("1F3864")
        doc.add_paragraph(
            f"Project: {project.name} | Type: {project.project_type} | Lane: {project.lane_upgrade} | Date: {stamp}"
        )
        doc.add_paragraph(
            "All findings below are generated deterministically with verified source evidence. "
            "Final acceptance or rejection authority remains with the NHAI Reviewing Officer."
        )

        doc.add_heading("1. Document Completeness Matrix", level=1)
        tbl = doc.add_table(rows=1, cols=3)
        tbl.style = "Table Grid"
        hdr = tbl.rows[0].cells
        hdr[0].text, hdr[1].text, hdr[2].text = "Requirement", "State", "Reason"
        for c in completeness:
            row = tbl.add_row().cells
            row[0].text, row[1].text, row[2].text = c.display_name, c.state, c.reason

        doc.add_heading("2. Audit Findings", level=1)
        for idx, f in enumerate(findings, 1):
            p = doc.add_paragraph()
            run = p.add_run(f"{idx}. [{f.severity}] {f.title} ({f.rule_id} · {f.status})")
            run.bold = True
            run.font.size = Pt(11)
            doc.add_paragraph(f.finding_text)
            if f.boq_classification:
                doc.add_paragraph(f"BOQ Classification: {f.boq_classification}")
            if f.code_ref:
                doc.add_paragraph(f"Reference: {f.code_ref}")

        doc.add_heading("3. Officer Sign-Off", level=1)
        doc.add_paragraph("Reviewing Officer Name: ________________________    Signature / Date: ________________")

        buf = io.BytesIO()
        doc.save(buf)
        return buf.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document", f"{safe_code}_memo_{stamp}.docx"

    # PDF export
    buf = io.BytesIO()
    pdf_doc = SimpleDocTemplate(buf, pagesize=A4)
    styles = getSampleStyleSheet()
    story: list[Any] = [
        Paragraph(f"DPR-AuditAI Review Memorandum — {project.code}", styles["Title"]),
        Spacer(1, 8),
        Paragraph(f"{project.name} ({project.project_type} / {project.lane_upgrade}) — {stamp}", styles["Normal"]),
        Spacer(1, 12),
        Paragraph("Document Completeness Matrix", styles["Heading2"]),
    ]
    comp_rows = [["Requirement", "State"]] + [[c.display_name, c.state] for c in completeness]
    story.append(Table(comp_rows, style=TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F3864")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ])))
    story.append(Spacer(1, 12))
    story.append(Paragraph("Findings", styles["Heading2"]))
    for idx, f in enumerate(findings, 1):
        story.append(Paragraph(f"<b>{idx}. [{f.severity}] {f.title}</b> ({f.rule_id} · {f.status})", styles["Normal"]))
        story.append(Paragraph(f.finding_text, styles["Normal"]))
        story.append(Spacer(1, 6))
    pdf_doc.build(story)
    return buf.getvalue(), "application/pdf", f"{safe_code}_memo_{stamp}.pdf"
