"""Tests for multi-format exporters and nirikshak/report.py dynamic rule count fix."""

from __future__ import annotations

import io
import json
import uuid
from pathlib import Path

import docx
import openpyxl

from dpr_auditai.core.nirikshak_bridge import ensure_nirikshak_on_path
from dpr_auditai.db.models import CompletenessCheck, Finding, Project
from dpr_auditai.export.exporter import export_bundle

ensure_nirikshak_on_path()
from nirikshak.extract.bundle import BundleFacts  # noqa: E402
from nirikshak.ingest.loader import DocumentSet  # noqa: E402
from nirikshak.report import to_docx  # noqa: E402
from nirikshak.rules.engine import run_audit  # noqa: E402


def test_nirikshak_docx_uses_actual_rule_count(tmp_path) -> None:
    facts = BundleFacts(ds=DocumentSet(root=".", docs=[]))
    res = run_audit(facts)
    out_docx = tmp_path / "memo.docx"
    to_docx(res, str(out_docx))
    doc = docx.Document(str(out_docx))
    all_text = "\n".join(p.text for p in doc.paragraphs)
    for tbl in doc.tables:
        for row in tbl.rows:
            all_text += "\n" + " ".join(c.text for c in row.cells)
    assert "of 17" not in all_text
    assert f"of {len(res.outcomes)}" in all_text


def test_exporter_all_five_formats() -> None:
    pid = uuid.uuid4()
    proj = Project(
        project_id=pid, code="NH-753B", name="NH-753B Upgrade",
        project_type="HAM", lane_upgrade="2_TO_4_LANE",
        wrapped_dek=b"0" * 44, created_by=uuid.uuid4(),
    )
    comp = [
        CompletenessCheck(
            check_id=uuid.uuid4(), project_id=pid, audit_run_id=uuid.uuid4(),
            required_item_key="schedule_a", display_name="Schedule-A",
            is_conditional=False, state="Found", reason="Indexed",
        )
    ]
    find = [
        Finding(
            finding_id=uuid.uuid4(), project_id=pid, audit_run_id=uuid.uuid4(),
            rule_id="ENG-B-ARITH-001", engine="B", severity="Critical",
            title="BOQ mismatch", finding_text="Sum differs", boq_classification="Confirmed arithmetic error",
            status="Evidence verified", fingerprint="0" * 16, evidence_json=[],
        )
    ]

    blob_xlsx, _, _ = export_bundle(proj, comp, find, "xlsx")
    wb = openpyxl.load_workbook(io.BytesIO(blob_xlsx))
    assert wb.sheetnames == ["Summary", "Completeness", "Findings", "BOQ Audit"]

    blob_docx, _, _ = export_bundle(proj, comp, find, "docx")
    d = docx.Document(io.BytesIO(blob_docx))
    assert any("Completeness Matrix" in p.text for p in d.paragraphs)

    blob_pdf, _, _ = export_bundle(proj, comp, find, "pdf")
    assert blob_pdf.startswith(b"%PDF-")

    blob_json, _, _ = export_bundle(proj, comp, find, "json")
    assert json.loads(blob_json)["project"]["code"] == "NH-753B"

    blob_md, _, _ = export_bundle(proj, comp, find, "md")
    assert b"Document Completeness Matrix" in blob_md
