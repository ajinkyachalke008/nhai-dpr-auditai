"""Tests for Document Registry, Revision Precedence, and Completeness Matrix."""

from __future__ import annotations

import io
import uuid
import zipfile

import openpyxl
import pytest

from dpr_auditai.config import Settings
from dpr_auditai.db.models import Project, User
from dpr_auditai.db.session import create_engine_and_sessionmaker, get_scoped_db, init_schema
from dpr_auditai.registry.completeness import evaluate_completeness
from dpr_auditai.registry.document_registry import classify_doc_type, stage_and_register_upload
from dpr_auditai.registry.precedence import override_document_authority, resolve_authority_precedence
from dpr_auditai.security import VaultService, hash_password


def _minimal_pdf_bytes(text: str = "Schedule A") -> bytes:
    import pymupdf
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def _minimal_xlsx_bytes() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "RECAP (HAM)"
    ws.append(["1", "Sub Estimate 1", 1000.0])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


@pytest.mark.asyncio
async def test_zip_slip_precedence_and_completeness_matrix(tmp_path) -> None:
    db_path = tmp_path / "reg.db"
    vault_root = tmp_path / "vault"
    cfg = Settings(vault_root=vault_root)
    vault = VaultService(vault_root=vault_root, kek=cfg.kek_bytes())
    engine, maker = create_engine_and_sessionmaker(f"sqlite+aiosqlite:///{db_path.as_posix()}")
    await init_schema(engine)

    uid = uuid.uuid4()
    pid = uuid.uuid4()
    async with get_scoped_db(maker) as db:
        db.add(User(user_id=uid, email="ro@nhai.gov.in", full_name="RO", password_hash=hash_password("Pass1234!"), global_role="reviewing_officer"))
        await db.flush()
        proj = Project(
            project_id=pid,
            code="NH-753B",
            name="NH-753B",
            project_type="HAM",
            lane_upgrade="2_TO_4_LANE",
            wrapped_dek=vault.generate_wrapped_dek(pid),
            created_by=uid,
        )
        db.add(proj)
        await db.flush()

        # ZipSlip must be rejected
        bad_zip = io.BytesIO()
        with zipfile.ZipFile(bad_zip, "w") as zf:
            zf.writestr("../escape.pdf", _minimal_pdf_bytes())
        with pytest.raises(ValueError, match="Unsafe path"):
            await stage_and_register_upload(db, proj, uid, [("bad.zip", bad_zip.getvalue())], vault=vault, settings=cfg)

        # Register two revisions of Schedule A + broken PDF + BOQ
        docs_r1 = await stage_and_register_upload(
            db, proj, uid,
            [("Schedule A - R1 (01.08.2026).pdf", _minimal_pdf_bytes("Schedule A R1"))],
            status="submitted", vault=vault, settings=cfg,
        )
        docs_r4 = await stage_and_register_upload(
            db, proj, uid,
            [("Schedule A - R4 (15.09.2026).pdf", _minimal_pdf_bytes("Schedule A R4"))],
            status="approved", vault=vault, settings=cfg,
        )
        docs_other = await stage_and_register_upload(
            db, proj, uid,
            [
                ("Schedule B (broken).pdf", b"not-a-pdf"),
                ("Cost Estimate (R4).xlsx", _minimal_xlsx_bytes()),
            ],
            status="submitted", vault=vault, settings=cfg,
        )

        resolved = await resolve_authority_precedence(db, pid, actor_id=uid)
        sch_a = [d for d in resolved if d.doc_type == "schedule_a"]
        r1_doc = next(d for d in sch_a if d.document_id == docs_r1[0].document_id)
        r4_doc = next(d for d in sch_a if d.document_id == docs_r4[0].document_id)
        assert r4_doc.is_authoritative is True
        assert r1_doc.is_authoritative is False
        assert r4_doc.supersedes_document_id == r1_doc.document_id

        # Completeness evaluation across all canonical states
        run_id = uuid.uuid4()
        checks = await evaluate_completeness(
            db, proj, resolved, run_id,
            extracted_signals={
                str(r4_doc.document_id): {"fact_count": 5},
                str(docs_other[0].document_id): {"unreadable": True, "error": "Invalid PDF magic header"},
                str(docs_other[1].document_id): {"fact_count": 0, "not_verified_reason": "Pending BOQ verify"},
            },
        )
        by_key = {c.required_item_key: c.state for c in checks}
        assert by_key["schedule_a"] == "Found and successfully processed"
        assert by_key["schedule_b"] == "Unreadable"
        assert by_key["boq"] == "Present but not verified"
        assert by_key["schedule_c"] == "Missing"

        unprocessed_checks = await evaluate_completeness(
            None, proj, resolved, uuid.uuid4(),
            extracted_signals={str(docs_other[0].document_id): {"unreadable": True, "error": "Invalid PDF magic header"}},
            persist=False,
            default_unprocessed=True,
        )
        unproc_by_key = {c.required_item_key: c.state for c in unprocessed_checks}
        assert unproc_by_key["schedule_a"] == "Uploaded but not processed"
        assert unproc_by_key["schedule_b"] == "Unreadable"
        assert unproc_by_key["schedule_c"] == "Missing"

        # Officer override flips R1 to authoritative
        await override_document_authority(
            db, pid, r1_doc, status="approved", is_authoritative=True, reason="Officer approved R1", actor_id=uid
        )
        assert r1_doc.is_authoritative is True
        assert r4_doc.is_authoritative is False

    # Filename doc_type classification with underscores/revision suffixes
    assert classify_doc_type("Schedule_A_R1.pdf") == "schedule_a"
    assert classify_doc_type("Schedule D_R1.pdf") == "schedule_d"
    assert classify_doc_type("TCS_Schedule_R2.xlsx") == "tcs_schedule"
    assert classify_doc_type("GAD_Plan_R1.pdf") == "road_furniture"
    assert classify_doc_type("GAD_Alignment_R1.dxf") == "dxf"
    assert classify_doc_type("Corridor_v1.kmz") == "kmz"

    await engine.dispose()
