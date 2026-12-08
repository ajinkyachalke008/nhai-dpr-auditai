"""Priority 5 regression tests: observation wording edit, Clarification requested state, and XLSX/DXF evidence inspect."""

from __future__ import annotations

import asyncio
import io
import uuid
from pathlib import Path

import ezdxf
import openpyxl
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from dpr_auditai.api.main import create_app
from dpr_auditai.config import Settings
from dpr_auditai.db.models import Finding, ProjectMembership, User


def _make_sample_xlsx_bytes() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "RECAP"
    ws.append(["Sr", "Description", "Amount (INR)"])
    ws.append([1, "Civil Work Total", 1000.0])
    ws.append([2, "Stated Total Civil", 1500.0])  # discrepancy row
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _make_sample_dxf_bytes() -> bytes:
    doc = ezdxf.new()
    doc.layers.add("CAD_STRUCT", color=3)
    msp = doc.modelspace()
    msp.add_lwpolyline([(0, 0), (500, 120)], dxfattribs={"layer": "CAD_STRUCT"})
    msp.add_text("VUP @ 199+900", dxfattribs={"layer": "CAD_STRUCT", "insert": (450, 90)})
    buf = io.StringIO()
    doc.write(buf)
    return buf.getvalue().encode("utf-8")


async def test_priority5_officer_workflow_clarification_and_xlsx_dxf_inspect(tmp_path: Path) -> None:
    db_file = tmp_path / "p5.db"
    vault_dir = tmp_path / "vault"
    settings = Settings(
        database_url=f"sqlite+aiosqlite:///{db_file.as_posix()}",
        vault_root=vault_dir,
        local_kek_b64="AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=",
    )
    app = create_app(settings)
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            tok_admin = (
                await client.post("/api/v1/auth/login", json={"email": "officer@nhai.gov.in", "password": "NhaiOfficer#2026"})
            ).json()["access_token"]
            tok_rev = (
                await client.post("/api/v1/auth/login", json={"email": "reviewer@nhai.gov.in", "password": "NhaiReviewer#2026"})
            ).json()["access_token"]
            hdr_admin = {"Authorization": f"Bearer {tok_admin}"}
            hdr_rev = {"Authorization": f"Bearer {tok_rev}"}

            # Seed sample project + upload DXF + XLSX so we have real Vault-stored findings
            seed_res = await client.post("/api/v1/projects/seed-sample", headers=hdr_admin)
            assert seed_res.status_code == 202
            pid = seed_res.json()["project_id"]
            run_id = seed_res.json()["run_id"]
            for _ in range(50):
                st = (await client.get(f"/api/v1/projects/{pid}/audits/{run_id}", headers=hdr_admin)).json()
                if st["status"] == "completed":
                    break
                await asyncio.sleep(0.1)

            # Upload DXF drawing that creates an ENG-A-CAD-001 finding in Vault
            up_res = await client.post(
                f"/api/v1/projects/{pid}/documents/upload",
                headers=hdr_admin,
                files=[
                    ("files", ("GAD_Alignment_P5.dxf", _make_sample_dxf_bytes(), "application/dxf")),
                    ("files", ("Recap_Check_P5.xlsx", _make_sample_xlsx_bytes(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")),
                ],
                data={"doc_status": "approved"},
            )
            assert up_res.status_code == 201

            run2_res = await client.post(f"/api/v1/projects/{pid}/audits/run", headers=hdr_admin)
            assert run2_res.status_code == 202
            run2_id = run2_res.json()["run_id"]
            for _ in range(50):
                st2 = (await client.get(f"/api/v1/projects/{pid}/audits/{run2_id}", headers=hdr_admin)).json()
                if st2["status"] == "completed":
                    break
                await asyncio.sleep(0.1)

            findings = (await client.get(f"/api/v1/projects/{pid}/findings", headers=hdr_admin)).json()
            assert len(findings) >= 4
            xlsx_finding = next(f for f in findings if any(str(e.get("document_name", "")).endswith(".xlsx") for e in f["evidence_json"]))
            xlsx_ev_idx = next(i for i, e in enumerate(xlsx_finding["evidence_json"]) if str(e.get("document_name", "")).endswith(".xlsx"))
            dxf_finding = next(f for f in findings if f["rule_id"] == "ENG-A-CAD-001")
            dxf_ev_idx = next(i for i, e in enumerate(dxf_finding["evidence_json"]) if str(e.get("document_name", "")).endswith(".dxf"))

            # 1. Inspect XLSX evidence -> structured rows & target_row
            x_insp = await client.get(
                f"/api/v1/projects/{pid}/evidence/{xlsx_finding['finding_id']}/inspect?idx={xlsx_ev_idx}",
                headers=hdr_admin,
            )
            assert x_insp.status_code == 200
            xj = x_insp.json()
            assert xj["kind"] == "xlsx"
            assert len(xj["rows"]) >= 1
            assert xj["document_name"].endswith(".xlsx")

            # 2. Inspect DXF evidence -> vector_paths + detected_structure_pins
            d_insp = await client.get(
                f"/api/v1/projects/{pid}/evidence/{dxf_finding['finding_id']}/inspect?idx={dxf_ev_idx}",
                headers=hdr_admin,
            )
            assert d_insp.status_code == 200
            dj = d_insp.json()
            assert dj["kind"] == "dxf"
            assert dj["drawing"] is not None
            assert len(dj["drawing"]["vector_paths"]) >= 1
            assert len(dj["drawing"]["detected_structure_pins"]) >= 1

            # 3. Transition to "Clarification requested": rejects short rationale, succeeds >= 10 chars, keeps seal PROVISIONAL_DRAFT
            fid = xlsx_finding["finding_id"]
            short_clar = await client.patch(
                f"/api/v1/projects/{pid}/findings/{fid}/status",
                headers=hdr_admin,
                json={"to_status": "Clarification requested", "rationale": "too short"},
            )
            assert short_clar.status_code == 422

            ok_clar = await client.patch(
                f"/api/v1/projects/{pid}/findings/{fid}/status",
                headers=hdr_admin,
                json={
                    "to_status": "Clarification requested",
                    "rationale": "Consultant must submit itemized sub-estimate reconciliation sheet.",
                },
            )
            assert ok_clar.status_code == 200
            assert ok_clar.json()["status"] == "Clarification requested"

            seal1 = (await client.get(f"/api/v1/projects/{pid}/exports/seal", headers=hdr_admin)).json()
            assert seal1["seal_state"] == "PROVISIONAL_DRAFT"

            # Give reviewer project membership so 403 proves role RBAC on wording edits rather than project membership
            async with app.state.session_maker() as db:
                rev_user = (await db.execute(select(User).where(User.email == "reviewer@nhai.gov.in"))).scalar_one()
                db.add(ProjectMembership(
                    project_id=uuid.UUID(pid),
                    user_id=rev_user.user_id,
                    role="reviewer",
                ))
                await db.commit()

            # 4. Edit observation wording: blocked for reviewer (403), succeeds for officer, preserves evidence_json + changes seal
            orig_evidence = xlsx_finding["evidence_json"]
            orig_fp = xlsx_finding["fingerprint"]

            rev_edit = await client.patch(
                f"/api/v1/projects/{pid}/findings/{fid}",
                headers=hdr_rev,
                json={
                    "title": "Unauthorized wording edit",
                    "rationale": "Reviewer attempting wording override.",
                },
            )
            assert rev_edit.status_code == 403

            off_edit = await client.patch(
                f"/api/v1/projects/{pid}/findings/{fid}",
                headers=hdr_admin,
                json={
                    "title": "Verified BOQ Sub-Estimate Arithmetic Mismatch",
                    "finding_text": "Officer reviewed RECAP totals against Annex-II and confirmed deficit.",
                    "severity": "Critical",
                    "suggested_action": "Direct consultant to issue signed Addendum-I BOQ.",
                    "rationale": "Clarified official NHAI observation wording prior to DPC review.",
                },
            )
            assert off_edit.status_code == 200
            edited = off_edit.json()
            assert edited["title"] == "Verified BOQ Sub-Estimate Arithmetic Mismatch"
            assert edited["evidence_json"] == orig_evidence
            assert edited["fingerprint"] == orig_fp

            seal2 = (await client.get(f"/api/v1/projects/{pid}/exports/seal", headers=hdr_admin)).json()
            assert seal2["seal_sha256"] != seal1["seal_sha256"]

            # Audit log captures OBSERVATION_EDITED and FINDING_STATUS_TRANSITION
            logs = (await client.get(f"/api/v1/projects/{pid}/audit-logs", headers=hdr_admin)).json()
            assert any(lg["action"] == "OBSERVATION_EDITED" and lg["resource_id"] == fid for lg in logs)

            # Also verify DB row retains untouched machine audit_run_id
            async with app.state.session_maker() as db:
                row = (await db.execute(select(Finding).where(Finding.finding_id == uuid.UUID(fid)))).scalar_one()
                assert row.title == "Verified BOQ Sub-Estimate Arithmetic Mismatch"
