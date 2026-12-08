"""Multi-format exporters: DOCX, multi-tab XLSX, PDF, JSON, and Markdown with evidence crops and SHA-256 sign-off seal."""

from __future__ import annotations

import hashlib
import io
import json
from datetime import date, datetime, timezone
from typing import Any, Literal, Optional, Sequence

import docx
import openpyxl
from docx.shared import Inches, Pt, RGBColor
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Image as RLImage
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from ..db.models import CompletenessCheck, Finding, Project

PENDING_TRIAGE_STATUSES = {
    "Potential discrepancy",
    "Evidence verified",
    "Needs manual verification",
    "Not verifiable",
    "Clarification requested",
}


def compute_signoff_seal(
    project: Project,
    findings: Sequence[Finding],
    *,
    latest_run_id: Optional[str] = None,
    authoritative_doc_hashes: Optional[Sequence[str]] = None,
    actor_email: Optional[str] = None,
    actor_role: Optional[str] = None,
) -> dict[str, Any]:
    """Compute a deterministic SHA-256 officer sign-off seal over project, docs, and finding statuses."""
    accepted = sum(1 for f in findings if f.status == "Accepted")
    rejected = sum(1 for f in findings if f.status == "Rejected")
    pending = sum(1 for f in findings if f.status in PENDING_TRIAGE_STATUSES)
    seal_state = "SEAL_VERIFIED" if pending == 0 else "PROVISIONAL_DRAFT"

    canonical_payload = {
        "project_id": str(project.project_id),
        "project_code": project.code,
        "latest_run_id": latest_run_id or "",
        "authoritative_doc_sha256s": sorted(authoritative_doc_hashes or []),
        "findings": sorted(
            [
                {
                    "finding_id": str(f.finding_id),
                    "rule_id": f.rule_id,
                    "status": f.status,
                    "title": f.title,
                    "severity": f.severity,
                    "finding_text_sha256": hashlib.sha256(f.finding_text.encode("utf-8")).hexdigest(),
                    "fingerprint": f.fingerprint,
                }
                for f in findings
            ],
            key=lambda x: x["finding_id"],
        ),
    }
    digest = hashlib.sha256(
        json.dumps(canonical_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()

    return {
        "seal_sha256": digest,
        "seal_state": seal_state,
        "total_findings": len(findings),
        "accepted_count": accepted,
        "rejected_count": rejected,
        "pending_triage_count": pending,
        "authoritative_doc_count": len(authoritative_doc_hashes or []),
        "latest_run_id": latest_run_id,
        "generated_by": actor_email or "system",
        "generated_role": actor_role or "system",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
    }


def _primary_evidence_caption(f: Finding) -> str:
    evs = f.evidence_json or []
    if not evs:
        return "Evidence: summary finding"
    ev = evs[0]
    doc_name = ev.get("document_name", "Document")
    page = ev.get("page")
    ref = ev.get("table_or_element_ref") or ""
    quote = str(ev.get("quote") or "")[:90]
    pg_txt = f"p.{page}" if page else "N/A"
    return f"Proof: {doc_name} ({pg_txt}) · {ref} · {quote}".strip(" ·")


def export_bundle(
    project: Project,
    completeness: list[CompletenessCheck],
    findings: list[Finding],
    fmt: Literal["docx", "xlsx", "pdf", "json", "md"],
    *,
    evidence_crops: Optional[dict[str, bytes]] = None,
    signoff_seal: Optional[dict[str, Any]] = None,
) -> tuple[bytes, str, str]:
    """Generate (bytes, media_type, filename) for the requested format."""
    stamp = date.today().isoformat()
    safe_code = "".join(c if c.isalnum() or c in "-_" else "_" for c in project.code)
    crops = evidence_crops or {}
    seal = signoff_seal or compute_signoff_seal(project, findings)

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
            "signoff_seal": seal,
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
            f"**Findings:** {len(findings)} · **Seal State:** `{seal['seal_state']}` (`{seal['seal_sha256'][:16]}...`)",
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
        lines += [
            "## Officer Sign-Off Seal",
            "",
            f"- **Seal State:** `{seal['seal_state']}` (Pending triage: `{seal['pending_triage_count']}`)",
            f"- **SHA-256 Digest:** `{seal['seal_sha256']}`",
            f"- **Accepted / Rejected:** `{seal['accepted_count']}` / `{seal['rejected_count']}`",
            "",
        ]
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
        ws_sum.append(["Seal State", seal["seal_state"]])
        ws_sum.append(["Sign-Off SHA-256", seal["seal_sha256"]])
        ws_sum.append(["Pending Triage", seal["pending_triage_count"]])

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

        doc.add_heading("2. Audit Findings & Evidence Crops", level=1)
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
            crop_png = crops.get(str(f.finding_id))
            if crop_png:
                cap_p = doc.add_paragraph()
                cap_run = cap_p.add_run(_primary_evidence_caption(f))
                cap_run.italic = True
                doc.add_picture(io.BytesIO(crop_png), width=Inches(5.3))

        doc.add_heading("3. Officer Sign-Off & Cryptographic Seal", level=1)
        seal_tbl = doc.add_table(rows=4, cols=2)
        seal_tbl.style = "Table Grid"
        seal_rows = [
            ("Seal Status", f"{seal['seal_state']} (Pending triage: {seal['pending_triage_count']})"),
            ("SHA-256 Digest", seal["seal_sha256"]),
            ("Officer Decisions", f"Accepted: {seal['accepted_count']} | Rejected: {seal['rejected_count']} | Total: {seal['total_findings']}"),
            ("Generated By", f"{seal['generated_by']} ({seal['generated_role']}) @ {seal['generated_at_utc']}"),
        ]
        for r_idx, (k, v) in enumerate(seal_rows):
            seal_tbl.rows[r_idx].cells[0].text = k
            seal_tbl.rows[r_idx].cells[1].text = v
        doc.add_paragraph("Reviewing Officer Name: ________________________    Signature / Date: ________________")

        buf = io.BytesIO()
        doc.save(buf)
        return buf.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document", f"{safe_code}_memo_{stamp}.docx"

    # PDF export with cropped PNG evidence & seal summary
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
    story.append(Paragraph("Findings & Highlighted Evidence", styles["Heading2"]))
    for idx, f in enumerate(findings, 1):
        story.append(Paragraph(f"<b>{idx}. [{f.severity}] {f.title}</b> ({f.rule_id} · {f.status})", styles["Normal"]))
        story.append(Paragraph(f.finding_text, styles["Normal"]))
        crop_png = crops.get(str(f.finding_id))
        if crop_png:
            story.append(Paragraph(f"<i>{_primary_evidence_caption(f)}</i>", styles["Normal"]))
            with PILImage.open(io.BytesIO(crop_png)) as pil_im:
                w_px, h_px = pil_im.size
            max_w = 430.0
            scale_factor = min(1.0, max_w / max(float(w_px), 1.0))
            draw_w = float(w_px) * scale_factor
            draw_h = min(220.0, float(h_px) * scale_factor)
            story.append(Spacer(1, 4))
            story.append(RLImage(io.BytesIO(crop_png), width=draw_w, height=draw_h))
        story.append(Spacer(1, 8))

    story.append(Spacer(1, 10))
    story.append(Paragraph("Officer Sign-Off & Cryptographic Seal", styles["Heading2"]))
    seal_table = Table(
        [
            ["Seal Status", f"{seal['seal_state']} (Pending: {seal['pending_triage_count']})"],
            ["SHA-256 Seal", seal["seal_sha256"]],
            ["Tally", f"Accepted: {seal['accepted_count']} / Rejected: {seal['rejected_count']} / Total: {seal['total_findings']}"],
        ],
        style=TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
        ]),
    )
    story.append(seal_table)
    pdf_doc.build(story)
    return buf.getvalue(), "application/pdf", f"{safe_code}_memo_{stamp}.pdf"
