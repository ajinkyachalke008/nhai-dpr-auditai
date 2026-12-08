"""Regression tests for Priority 1 (4 rule outcome states) & Priority 2 (authentic fact counts + 6 completeness states)."""

from __future__ import annotations

import uuid

import pymupdf
from fastapi.testclient import TestClient

from dpr_auditai.api.main import create_app
from dpr_auditai.config import Settings
from dpr_auditai.db.models import AuditRun, Project, ProjectMembership, User
from dpr_auditai.db.session import get_scoped_db
from dpr_auditai.engines.rule_catalog import RULE_CATALOG


def _pdf_bytes(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    out = doc.tobytes()
    doc.close()
    return out


def test_priority1_dashboard_rule_states_and_priority2_completeness_states(tmp_path) -> None:
    cfg = Settings(
        database_url=f"sqlite+aiosqlite:///{(tmp_path / 'p12.db').as_posix()}",
        vault_root=tmp_path / "vault",
    )
    app = create_app(cfg)

    with TestClient(app) as client:
        login = client.post(
            "/api/v1/auth/login",
            json={"email": "officer@nhai.gov.in", "password": "NhaiOfficer#2026"},
        )
        assert login.status_code == 200
        hdr = {"Authorization": f"Bearer {login.json()['access_token']}"}

        proj = client.post(
            "/api/v1/projects",
            headers=hdr,
            json={
                "code": "NH-P12-TEST",
                "name": "Priority 1 & 2 Verification Corridor",
                "project_type": "HAM",
                "lane_upgrade": "2_TO_4_LANE",
            },
        )
        assert proj.status_code == 201
        pid = proj.json()["project_id"]

        # 1. Before any audit runs: all rules must be NOT RUN (never PASS)
        dash_pre = client.get(f"/api/v1/projects/{pid}/dashboard", headers=hdr).json()
        assert dash_pre["checks_executed"] == 0
        assert dash_pre["checks_passed"] == 0
        assert dash_pre["checks_failed"] == 0
        assert dash_pre["checks_not_verifiable"] == 0
        assert dash_pre["checks_not_run"] == len(RULE_CATALOG)
        assert all(r["status"] == "NOT RUN" and r["passed"] is False for r in dash_pre["rule_outcomes"])

        # 2. Upload documents covering:
        #    - Schedule A (valid PDF with extent -> Found and successfully processed)
        #    - Schedule B (corrupt PDF bytes -> Unreadable)
        #    - Traffic Survey Report (readable PDF with 0 extracted facts -> Present but not verified)
        #    - Cost Estimate.xlsx (PK magic bytes but corrupt ZIP -> Processing failed)
        #    - Schedule C, D, Alignment left absent -> Missing
        files = [
            ("files", ("Schedule A.pdf", _pdf_bytes("Design Ch. 100+000 to 120+000. Existing length of 20.000 km (from km 100/000 to km 120/000)."), "application/pdf")),
            ("files", ("Schedule B.pdf", b"%PDF-1.4\ncorrupt-payload-cannot-parse", "application/pdf")),
            ("files", ("Traffic Report.pdf", _pdf_bytes("Traffic Survey Report: AADT 14500 PCU, Design MSA 45."), "application/pdf")),
            ("files", ("Cost Estimate.xlsx", b"PK\x03\x04corrupt-xlsx-archive-payload", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")),
        ]
        up = client.post(f"/api/v1/projects/{pid}/documents/upload", headers=hdr, files=files)
        assert up.status_code == 201

        # 3. Before running audit: uploaded readable docs must show "Uploaded but not processed", corrupt PDF "Unreadable", absent "Missing"
        comp_pre = client.get(f"/api/v1/projects/{pid}/completeness", headers=hdr).json()
        comp_pre_map = {c["required_item_key"]: c["state"] for c in comp_pre}
        assert comp_pre_map["schedule_a"] == "Uploaded but not processed"
        assert comp_pre_map["schedule_b"] == "Unreadable"
        assert comp_pre_map["traffic_report"] == "Uploaded but not processed"
        assert comp_pre_map["boq"] == "Uploaded but not processed"
        assert comp_pre_map["schedule_c"] == "Missing"

        # 4. Run audit
        run_res = client.post(f"/api/v1/projects/{pid}/audits/run", headers=hdr)
        assert run_res.status_code == 202
        run_id = run_res.json()["run_id"]
        st = client.get(f"/api/v1/projects/{pid}/audits/{run_id}", headers=hdr).json()
        assert st["status"] == "completed"

        # 5. Verify post-audit completeness states
        comp_post = client.get(f"/api/v1/projects/{pid}/completeness", headers=hdr).json()
        comp_post_map = {c["required_item_key"]: c["state"] for c in comp_post}
        assert comp_post_map["schedule_a"] == "Found and successfully processed"
        assert comp_post_map["schedule_b"] == "Unreadable"
        assert comp_post_map["traffic_report"] == "Present but not verified"
        assert comp_post_map["boq"] == "Processing failed"
        assert comp_post_map["schedule_c"] == "Missing"

        # 6. Verify Priority 1 rule outcomes: missing inputs must be NOT VERIFIABLE (never PASS)
        dash_post = client.get(f"/api/v1/projects/{pid}/dashboard", headers=hdr).json()
        by_id = {r["rule_id"]: r for r in dash_post["rule_outcomes"]}
        assert by_id["ENG-A-COMP-002"]["status"] == "FAIL"
        assert by_id["ENG-A-COMP-002"]["passed"] is False
        assert by_id["ENG-A-COMP-001"]["status"] == "PASS"
        assert by_id["ENG-A-COMP-001"]["passed"] is True
        # Missing BOQ / Curve / DXF inputs -> NOT VERIFIABLE
        assert by_id["ENG-B-ARITH-001"]["status"] == "NOT VERIFIABLE"
        assert by_id["ENG-B-ARITH-001"]["passed"] is False
        assert by_id["IRC-SP84-HC-001"]["status"] == "NOT VERIFIABLE"
        assert by_id["IRC-SP84-HC-001"]["passed"] is False
        assert by_id["ENG-A-CAD-001"]["status"] == "NOT VERIFIABLE"
        assert by_id["ENG-A-CAD-001"]["passed"] is False
        assert dash_post["checks_not_verifiable"] >= 10
        assert (
            dash_post["checks_passed"]
            + dash_post["checks_failed"]
            + dash_post["checks_not_verifiable"]
            + dash_post["checks_not_run"]
        ) == dash_post["checks_run"]

        # 7. Upload a new document after completed run -> shows "Uploaded but not processed"
        up2 = client.post(
            f"/api/v1/projects/{pid}/documents/upload",
            headers=hdr,
            files=[("files", ("Schedule D.pdf", _pdf_bytes("IRC:SP:84-2019"), "application/pdf"))],
        )
        assert up2.status_code == 201
        comp_after_new = {c["required_item_key"]: c["state"] for c in client.get(f"/api/v1/projects/{pid}/completeness", headers=hdr).json()}
        assert comp_after_new["schedule_d"] == "Uploaded but not processed"


async def test_priority1_legacy_run_without_rule_outcomes_reports_not_run(tmp_path) -> None:
    cfg = Settings(
        database_url=f"sqlite+aiosqlite:///{(tmp_path / 'p1_legacy.db').as_posix()}",
        vault_root=tmp_path / "vault",
    )
    app = create_app(cfg)
    async with app.router.lifespan_context(app):
        from httpx import ASGITransport, AsyncClient
        from sqlalchemy import select

        maker = app.state.session_maker
        async with get_scoped_db(maker) as db:
            officer = (await db.execute(select(User).where(User.email == "officer@nhai.gov.in"))).scalar_one()
            pid = uuid.uuid4()
            db.add(Project(
                project_id=pid,
                code="NH-LEGACY-RUN",
                name="Legacy Run Test",
                project_type="HAM",
                lane_upgrade="2_TO_4_LANE",
                wrapped_dek=b"0" * 44,
                created_by=officer.user_id,
            ))
            await db.flush()
            db.add(ProjectMembership(project_id=pid, user_id=officer.user_id, role="reviewing_officer"))
            db.add(AuditRun(
                run_id=uuid.uuid4(),
                project_id=pid,
                triggered_by=officer.user_id,
                status="completed",
                progress_pct=100,
                current_stage="completed",
                metrics_json={},  # No rule_outcomes recorded
            ))

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            login = await client.post(
                "/api/v1/auth/login",
                json={"email": "officer@nhai.gov.in", "password": "NhaiOfficer#2026"},
            )
            hdr = {"Authorization": f"Bearer {login.json()['access_token']}"}
            dash = (await client.get(f"/api/v1/projects/{pid}/dashboard", headers=hdr)).json()
            assert dash["checks_passed"] == 0
            assert dash["checks_not_run"] == len(RULE_CATALOG)
            assert all(r["status"] == "NOT RUN" and r["passed"] is False for r in dash["rule_outcomes"])
