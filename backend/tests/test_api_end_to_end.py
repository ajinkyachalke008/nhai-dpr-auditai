"""End-to-end FastAPI TestClient verification across auth, upload, HTTP 206, audit, RBAC, and exports."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from dpr_auditai.api.main import create_app
from dpr_auditai.config import Settings


def test_api_end_to_end_workflow(tmp_path) -> None:
    db_path = tmp_path / "e2e.db"
    vault_dir = tmp_path / "vault"
    cfg = Settings(
        database_url=f"sqlite+aiosqlite:///{db_path.as_posix()}",
        vault_root=vault_dir,
    )
    app = create_app(cfg)

    sample_dir = Path(__file__).resolve().parents[2] / "nirikshak" / "samples" / "nh-753b-sample"
    assert sample_dir.is_dir(), "Expected synthetic NH-753B sample bundle"

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200

        # Login as reviewing_officer
        login_res = client.post("/api/v1/auth/login", json={"email": "officer@nhai.gov.in", "password": "NhaiOfficer#2026"})
        assert login_res.status_code == 200
        ro_token = login_res.json()["access_token"]
        ro_hdr = {"Authorization": f"Bearer {ro_token}"}

        # Login as reviewer (non-member initially)
        rev_login = client.post("/api/v1/auth/login", json={"email": "reviewer@nhai.gov.in", "password": "NhaiReviewer#2026"})
        rev_hdr = {"Authorization": f"Bearer {rev_login.json()['access_token']}"}

        # Create project as reviewing_officer
        proj_res = client.post("/api/v1/projects", headers=ro_hdr, json={
            "code": "NH-753B-E2E",
            "name": "NH-753B End-to-End",
            "project_type": "HAM",
            "lane_upgrade": "2_TO_4_LANE",
        })
        assert proj_res.status_code == 201
        pid = proj_res.json()["project_id"]

        # Reviewer who is not a project member gets 403
        assert client.get(f"/api/v1/projects/{pid}", headers=rev_hdr).status_code == 403

        # Upload sample files
        files = []
        for fpath in sorted(sample_dir.iterdir()):
            if fpath.suffix.lower() in (".pdf", ".xlsx"):
                files.append(("files", (fpath.name, fpath.read_bytes(), "application/octet-stream")))
        up_res = client.post(f"/api/v1/projects/{pid}/documents/upload", headers=ro_hdr, files=files)
        assert up_res.status_code == 201
        docs = up_res.json()
        pdf_doc = next(d for d in docs if d["doc_name"].endswith(".pdf"))

        # Test HTTP 206 Partial Content byte-range streaming
        r206 = client.get(
            f"/api/v1/projects/{pid}/documents/{pdf_doc['document_id']}/file",
            headers={**ro_hdr, "Range": "bytes=0-1023"},
        )
        assert r206.status_code == 206
        assert r206.headers["Accept-Ranges"] == "bytes"
        assert r206.headers["Content-Range"].startswith("bytes 0-1023/")
        assert r206.content.startswith(b"%PDF-")

        # Trigger audit run (TestClient executes BackgroundTasks synchronously before returning)
        run_res = client.post(f"/api/v1/projects/{pid}/audits/run", headers=ro_hdr)
        assert run_res.status_code == 202
        run_id = run_res.json()["run_id"]
        status_res = client.get(f"/api/v1/projects/{pid}/audits/{run_id}", headers=ro_hdr)
        assert status_res.status_code == 200
        assert status_res.json()["status"] == "completed"

        # Completeness, Findings, Evidence PNG, Exports, Evaluation, Audit Logs
        comp = client.get(f"/api/v1/projects/{pid}/completeness", headers=ro_hdr).json()
        assert len(comp) >= 7
        findings = client.get(f"/api/v1/projects/{pid}/findings", headers=ro_hdr).json()
        assert len(findings) >= 6

        fid = findings[0]["finding_id"]
        # Reject short rationale
        bad_tr = client.patch(
            f"/api/v1/projects/{pid}/findings/{fid}/status",
            headers=ro_hdr,
            json={"to_status": "Rejected", "rationale": "short"},
        )
        assert bad_tr.status_code == 422

        # Accept finding
        ok_tr = client.patch(
            f"/api/v1/projects/{pid}/findings/{fid}/status",
            headers=ro_hdr,
            json={"to_status": "Accepted", "rationale": "Confirmed against Schedule evidence"},
        )
        assert ok_tr.status_code == 200
        assert ok_tr.json()["status"] == "Accepted"

        # Check exports
        for fmt in ("xlsx", "docx", "pdf", "json", "md"):
            ex = client.get(f"/api/v1/projects/{pid}/exports/{fmt}", headers=ro_hdr)
            assert ex.status_code == 200
            assert len(ex.content) > 100

        assert client.get("/api/v1/evaluation", headers=ro_hdr).status_code == 200
        logs_before = client.get(f"/api/v1/projects/{pid}/audit-logs", headers=ro_hdr).json()
        assert len(logs_before) >= 3

        # Delete project -> crypto-shred + tombstone preserved
        del_res = client.delete(f"/api/v1/projects/{pid}", headers=ro_hdr)
        assert del_res.status_code == 200
        assert client.get(f"/api/v1/projects/{pid}", headers=ro_hdr).status_code == 404
