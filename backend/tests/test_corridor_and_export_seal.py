"""Tests for KMZ Haversine extraction, /corridor endpoint, cropped DOCX/PDF exports, and SHA-256 sign-off seal."""

from __future__ import annotations

import io
import json
import uuid
import zipfile
from pathlib import Path

import docx
import pymupdf
from httpx import ASGITransport, AsyncClient

from dpr_auditai.api.main import create_app
from dpr_auditai.config import Settings
from dpr_auditai.db.models import AuditRun, CompletenessCheck, Finding, Project
from dpr_auditai.export.exporter import compute_signoff_seal, export_bundle
from dpr_auditai.extractors.auxiliary import extract_kmz_coordinates
from dpr_auditai.verifier.render import render_pdf_evidence_png


def _build_test_kmz() -> bytes:
    kml = """<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
  <Document>
    <Placemark>
      <name>NH-753B Alignment</name>
      <LineString>
        <coordinates>73.6000,21.5000,0 73.6100,21.5000,0 bad_token 73.6200,21.5000,0</coordinates>
      </LineString>
    </Placemark>
    <Placemark>
      <name>Start Junction 116+670</name>
      <Point><coordinates>73.6000,21.5000,0</coordinates></Point>
    </Placemark>
  </Document>
</kml>"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("doc.kml", kml)
    return buf.getvalue()


def _make_sample_pdf_bytes() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text((72, 120), "Schedule-D Clause 2(a) cites IRC:SP:73-2018.", fontsize=12)
    out = doc.tobytes()
    doc.close()
    return out


def test_kmz_haversine_tracks_and_markers() -> None:
    res = extract_kmz_coordinates("align.kmz", _build_test_kmz())
    assert res["coordinate_points"] == 4
    assert 1.8 <= res["length_km"] <= 2.3  # ~0.02 deg lon at 21.5N ~ 2.07 km
    assert len(res["tracks"]) == 1
    assert len(res["tracks"][0]["points"]) == 3
    assert len(res["markers"]) == 1
    assert res["markers"][0]["name"] == "Start Junction 116+670"


def test_cropped_png_and_seal_state_flip() -> None:
    pdf_bytes = _make_sample_pdf_bytes()
    png = render_pdf_evidence_png(pdf_bytes, 1, bbox=[70, 105, 320, 130], mode="crop", dpi=110)
    assert png.startswith(b"\x89PNG\r\n\x1a\n")

    pid = uuid.uuid4()
    proj = Project(
        project_id=pid,
        code="NH-753B",
        name="NH-753B Upgrade",
        project_type="HAM",
        lane_upgrade="2_TO_4_LANE",
        wrapped_dek=b"0" * 44,
        created_by=uuid.uuid4(),
    )
    fid = uuid.uuid4()
    f = Finding(
        finding_id=fid,
        project_id=pid,
        audit_run_id=uuid.uuid4(),
        rule_id="ENG-A-CONS-001",
        engine="A",
        severity="Major",
        title="Manual mismatch",
        finding_text="Wrong manual cited",
        status="Evidence verified",
        fingerprint="a" * 16,
        evidence_json=[{"document_name": "Schedule D.pdf", "page": 1, "table_or_element_ref": "Clause 2(a)", "quote": "IRC:SP:73-2018"}],
    )
    comp = [
        CompletenessCheck(
            check_id=uuid.uuid4(),
            project_id=pid,
            audit_run_id=f.audit_run_id,
            required_item_key="schedule_d",
            display_name="Schedule-D",
            is_conditional=False,
            state="Found",
            reason="Indexed",
        )
    ]

    draft_seal = compute_signoff_seal(proj, [f], authoritative_doc_hashes=["abc123"])
    assert draft_seal["seal_state"] == "PROVISIONAL_DRAFT"
    assert draft_seal["pending_triage_count"] == 1

    f.status = "Accepted"
    verified_seal = compute_signoff_seal(proj, [f], authoritative_doc_hashes=["abc123"])
    assert verified_seal["seal_state"] == "SEAL_VERIFIED"
    assert verified_seal["pending_triage_count"] == 0
    assert verified_seal["seal_sha256"] != draft_seal["seal_sha256"]

    blob_docx, _, _ = export_bundle(
        proj, comp, [f], "docx", evidence_crops={str(fid): png}, signoff_seal=verified_seal
    )
    with zipfile.ZipFile(io.BytesIO(blob_docx)) as zf:
        media_files = [n for n in zf.namelist() if n.startswith("word/media/")]
        assert len(media_files) == 1
    doc_parsed = docx.Document(io.BytesIO(blob_docx))
    assert any("SEAL_VERIFIED" in c.text for t in doc_parsed.tables for r in t.rows for c in r.cells)

    blob_pdf, _, _ = export_bundle(
        proj, comp, [f], "pdf", evidence_crops={str(fid): png}, signoff_seal=verified_seal
    )
    assert blob_pdf.startswith(b"%PDF-")
    assert len(blob_pdf) > 2500

    blob_json, _, _ = export_bundle(proj, comp, [f], "json", signoff_seal=verified_seal)
    assert json.loads(blob_json)["signoff_seal"]["seal_sha256"] == verified_seal["seal_sha256"]


async def test_corridor_endpoint_and_export_seal_api(tmp_path) -> None:
    db_path = tmp_path / "corridor_api.db"
    cfg = Settings(
        database_url=f"sqlite+aiosqlite:///{db_path.as_posix()}",
        vault_root=tmp_path / "vault",
    )
    app = create_app(cfg)
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            login_res = await client.post(
                "/api/v1/auth/login",
                json={"email": "officer@nhai.gov.in", "password": "NhaiOfficer#2026"},
            )
            assert login_res.status_code == 200
            token = login_res.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}

            proj_res = await client.post(
                "/api/v1/projects",
                headers=headers,
                json={
                    "code": "NH-CORRIDOR-01",
                    "name": "NH Corridor Test",
                    "project_type": "HAM",
                    "lane_upgrade": "2_TO_4_LANE",
                },
            )
            assert proj_res.status_code == 201
            pid = proj_res.json()["project_id"]

            # Non-member reviewer receives 403
            rev_login = await client.post(
                "/api/v1/auth/login",
                json={"email": "reviewer@nhai.gov.in", "password": "NhaiReviewer#2026"},
            )
            rev_headers = {"Authorization": f"Bearer {rev_login.json()['access_token']}"}
            forbidden_res = await client.get(f"/api/v1/projects/{pid}/corridor", headers=rev_headers)
            assert forbidden_res.status_code == 403

            # Upload TEST-002 Schedules A-D PDFs + KMZ alignment, then run audit
            bundle_dir = Path(__file__).resolve().parents[2] / "ground_truth" / "cases" / "TEST-002" / "bundle"
            files_payload = [
                ("files", (p.name, p.read_bytes(), "application/pdf"))
                for p in sorted(bundle_dir.glob("*.pdf"))
            ]
            assert len(files_payload) == 4
            files_payload.append(("files", ("align.kmz", _build_test_kmz(), "application/vnd.google-earth.kmz")))
            up_res = await client.post(
                f"/api/v1/projects/{pid}/documents/upload",
                headers=headers,
                files=files_payload,
                data={"doc_status": "approved"},
            )
            assert up_res.status_code == 201

            run_res = await client.post(f"/api/v1/projects/{pid}/audits/run", headers=headers)
            assert run_res.status_code == 202
            run_id = run_res.json()["run_id"]
            for _ in range(30):
                st_res = await client.get(f"/api/v1/projects/{pid}/audits/{run_id}", headers=headers)
                if st_res.json()["status"] == "completed":
                    break
                import asyncio
                await asyncio.sleep(0.1)

            # Member corridor + export seal preview reflect populated audit & KMZ telemetry
            cor_res = await client.get(f"/api/v1/projects/{pid}/corridor", headers=headers)
            assert cor_res.status_code == 200
            cor_data = cor_res.json()
            assert cor_data["project_code"] == "NH-CORRIDOR-01"
            assert cor_data["kmz_length_km"] > 1.8
            assert len(cor_data["kmz_tracks"]) == 1
            assert len(cor_data["findings"]) >= 1

            seal_res = await client.get(f"/api/v1/projects/{pid}/exports/seal", headers=headers)
            assert seal_res.status_code == 200
            assert seal_res.json()["seal_state"] == "PROVISIONAL_DRAFT"

            dl_res = await client.get(f"/api/v1/projects/{pid}/exports/docx", headers=headers)
            assert dl_res.status_code == 200
            assert dl_res.headers.get("X-DPR-AuditAI-Seal") == seal_res.json()["seal_sha256"]
            with zipfile.ZipFile(io.BytesIO(dl_res.content)) as zf:
                assert any(n.startswith("word/media/") for n in zf.namelist())

            # Verify dashboard endpoint & one-click NH-753B sample seeder
            dash_res = await client.get(f"/api/v1/projects/{pid}/dashboard", headers=headers)
            assert dash_res.status_code == 200
            dash_data = dash_res.json()
            assert dash_data["checks_run"] >= 19
            assert len(dash_data["rule_outcomes"]) == dash_data["checks_run"]

            seed_res = await client.post("/api/v1/projects/seed-sample", headers=headers)
            assert seed_res.status_code == 202
            seed_pid = seed_res.json()["project_id"]
            seed_run = seed_res.json()["run_id"]
            for _ in range(40):
                st2 = await client.get(f"/api/v1/projects/{seed_pid}/audits/{seed_run}", headers=headers)
                if st2.json()["status"] == "completed":
                    break
                import asyncio
                await asyncio.sleep(0.1)
            seed_dash = await client.get(f"/api/v1/projects/{seed_pid}/dashboard", headers=headers)
            assert seed_dash.status_code == 200
            assert seed_dash.json()["documents_count"] == 6
            assert seed_dash.json()["observations_count"] >= 6

            seed_cor = await client.get(f"/api/v1/projects/{seed_pid}/corridor", headers=headers)
            assert seed_cor.status_code == 200
            sc = seed_cor.json()
            assert sc["existing_extent"] == {"start_m": 116670, "end_m": 173025}
            assert len(sc["tcs_intervals"]) == 10
            assert sc["tcs_intervals"][0]["lane_config"] == "4-Lane"
            assert len(sc["road_tables"]) == 6
            assert len(sc["clearance_spec"]) == 3
            assert len(sc["curves_summary"]["hcurves"]) == 10
            assert len(sc["curves_summary"]["vcurves"]) == 10
            assert sc["curves_summary"]["vcurves"][0]["chainage_m"] == 123500
            assert any(f["chainage_m"] is not None for f in sc["findings"])

            # Upload revised Schedule B (fixing R012/R001-like state via DXF) + DXF CAD drawing & inspect Run-vs-Run Diff
            import ezdxf
            dxf_doc = ezdxf.new()
            dxf_doc.layers.add("CAD_STRUCT", color=3)
            msp = dxf_doc.modelspace()
            msp.add_lwpolyline([(0, 0), (500, 120)], dxfattribs={"layer": "CAD_STRUCT"})
            msp.add_text("VUP @ 121+300", dxfattribs={"layer": "CAD_STRUCT", "insert": (100, 20)})
            msp.add_text("ROB @ 199+900", dxfattribs={"layer": "CAD_STRUCT", "insert": (450, 90)})
            dxf_buf = io.StringIO()
            dxf_doc.write(dxf_buf)

            # Triage one finding as Accepted in Run 1 so Run 2 verifies verdict preservation
            f_list1 = (await client.get(f"/api/v1/projects/{seed_pid}/findings", headers=headers)).json()
            acc_target = next(f for f in f_list1 if f["rule_id"] == "ENG-A-COMP-001")
            tr_res = await client.patch(
                f"/api/v1/projects/{seed_pid}/findings/{acc_target['finding_id']}/status",
                headers=headers,
                json={"to_status": "Accepted", "rationale": "Confirmed Appendix A-IV empty in Run 1"},
            )
            assert tr_res.status_code == 200

            rev_up = await client.post(
                f"/api/v1/projects/{seed_pid}/documents/upload",
                headers=headers,
                files=[("files", ("GAD_Alignment_R1.dxf", dxf_buf.getvalue().encode("utf-8"), "application/dxf"))],
                data={"doc_status": "approved"},
            )
            assert rev_up.status_code == 201

            run3_res = await client.post(f"/api/v1/projects/{seed_pid}/audits/run", headers=headers)
            assert run3_res.status_code == 202
            run3_id = run3_res.json()["run_id"]
            for _ in range(40):
                st3 = await client.get(f"/api/v1/projects/{seed_pid}/audits/{run3_id}", headers=headers)
                if st3.json()["status"] == "completed":
                    break
                import asyncio
                await asyncio.sleep(0.1)
            assert st3.json()["status"] == "completed"

            # Verify DXF telemetry & CAD cross-check findings + Run-vs-Run Diff API
            cor3 = (await client.get(f"/api/v1/projects/{seed_pid}/corridor", headers=headers)).json()
            assert len(cor3["dxf_drawings"]) == 1
            assert cor3["dxf_drawings"][0]["entity_count"] == 3
            assert any(f["rule_id"] == "ENG-A-CAD-001" for f in cor3["findings"])

            runs_list = (await client.get(f"/api/v1/projects/{seed_pid}/audits", headers=headers)).json()
            assert len(runs_list) >= 2
            diff_res = await client.get(
                f"/api/v1/projects/{seed_pid}/audits/diff?base_run_id={seed_run}&target_run_id={run3_id}",
                headers=headers,
            )
            assert diff_res.status_code == 200
            diff_data = diff_res.json()
            assert any(nf["rule_id"] == "ENG-A-CAD-001" for nf in diff_data["new_findings"])
            assert any(
                pf["rule_id"] == "ENG-A-COMP-001" and pf["verdict_preserved"] is True
                for pf in diff_data["persistent_findings"]
            )
            assert any(dc["change_type"] == "added" and dc["doc_type"] == "dxf" for dc in diff_data["document_changes"])
            assert isinstance(AuditRun.__tablename__, str)
