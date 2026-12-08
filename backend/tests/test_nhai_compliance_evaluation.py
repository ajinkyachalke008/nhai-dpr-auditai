"""Tests for NHAI Problem Statement Compliance Audit payload and report export endpoints."""

from __future__ import annotations

import json

from fastapi.testclient import TestClient

from dpr_auditai.api.main import create_app
from dpr_auditai.config import Settings
from dpr_auditai.core.nhai_compliance import get_nhai_compliance_audit


def test_nhai_compliance_audit_counts_and_endpoints(tmp_path) -> None:
    audit = get_nhai_compliance_audit()
    assert audit["summary"]["total_requirements"] == 5
    assert audit["summary"]["yes_count"] == 1
    assert audit["summary"]["no_count"] == 4
    assert audit["summary"]["partially_implemented_count"] == 4
    assert audit["summary"]["not_verified_count"] == 0
    assert len(audit["characteristics"]) == 4
    assert len(audit["demo_requirements"]) == 2

    cfg = Settings(
        database_url=f"sqlite+aiosqlite:///{(tmp_path / 'eval.db').as_posix()}",
        vault_root=tmp_path / "vault",
    )
    app = create_app(cfg)
    with TestClient(app) as client:
        login_res = client.post(
            "/api/v1/auth/login",
            json={"email": "officer@nhai.gov.in", "password": "NhaiOfficer#2026"},
        )
        assert login_res.status_code == 200
        hdr = {"Authorization": f"Bearer {login_res.json()['access_token']}"}

        eval_res = client.get("/api/v1/evaluation", headers=hdr)
        assert eval_res.status_code == 200
        body = eval_res.json()
        assert body["nhai_compliance"]["summary"]["total_requirements"] == 5

        md_res = client.get("/api/v1/evaluation/compliance-report?fmt=md", headers=hdr)
        assert md_res.status_code == 200
        assert "NHAI Innovation Hackathon 8.0 Compliance Audit" in md_res.text
        assert "NO — PARTIALLY IMPLEMENTED" in md_res.text

        json_res = client.get("/api/v1/evaluation/compliance-report?fmt=json", headers=hdr)
        assert json_res.status_code == 200
        parsed = json.loads(json_res.content)
        assert parsed["summary"]["yes_count"] == 1
