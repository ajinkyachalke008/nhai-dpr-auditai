"""Tests for Finding Lifecycle State Machine, Re-Audit Preservation, and Local Narrator."""

from __future__ import annotations

import uuid

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from dpr_auditai.config import Settings
from dpr_auditai.core.schemas import SevenPointEvidence
from dpr_auditai.db.models import AuditRun, Finding, Project, User
from dpr_auditai.db.session import create_engine_and_sessionmaker, get_scoped_db, init_schema
from dpr_auditai.engines.engine_a import CandidateFinding
from dpr_auditai.engines.rule_catalog import seed_rule_definitions
from dpr_auditai.lifecycle.narrator import narrate_finding_local
from dpr_auditai.lifecycle.reaudit import reconcile_reaudit_findings
from dpr_auditai.lifecycle.state_machine import transition_finding
from dpr_auditai.security import hash_password


@pytest.mark.asyncio
async def test_finding_transitions_rationale_rbac_and_reaudit(tmp_path) -> None:
    db_path = tmp_path / "lifecycle.db"
    engine, maker = create_engine_and_sessionmaker(f"sqlite+aiosqlite:///{db_path.as_posix()}")
    await init_schema(engine)

    uid = uuid.uuid4()
    pid = uuid.uuid4()
    run1_id = uuid.uuid4()
    run2_id = uuid.uuid4()
    ev = SevenPointEvidence(
        document_id=uuid.uuid4(), document_name="Schedule A.pdf", page=19, value="ABSENT",
        table_or_element_ref="Appendix A-IV", unit="presence",
        comparison_pair={"observed": 0, "expected_or_counterpart": ">= 1"},
        tolerance={"rule_operator": "absent"},
        verification_mode="absence_check", quote="Appendix A-IV", verified=True,
    )

    async with get_scoped_db(maker) as db:
        await seed_rule_definitions(db)
        db.add(User(user_id=uid, email="ro@nhai.gov.in", full_name="RO", password_hash=hash_password("Pass1234!"), global_role="reviewing_officer"))
        await db.flush()
        db.add(Project(project_id=pid, code="NH-753B", name="NH-753B", project_type="HAM", lane_upgrade="2_TO_4_LANE", wrapped_dek=b"0" * 44, created_by=uid))
        await db.flush()
        db.add(AuditRun(run_id=run1_id, project_id=pid, triggered_by=uid, status="completed", progress_pct=100, current_stage="done"))
        db.add(AuditRun(run_id=run2_id, project_id=pid, triggered_by=uid, status="completed", progress_pct=100, current_stage="done"))
        await db.flush()

        cand1 = CandidateFinding(
            rule_id="ENG-A-COMP-001", engine="A", severity="Major",
            title="Appendix A-IV empty", finding_text="Empty", evidence=[ev], chainage_m=None,
        )
        cand_gone = CandidateFinding(
            rule_id="ENG-A-SCHED-001", engine="A", severity="Major",
            title="Bridge count mismatch", finding_text="20 vs 21", evidence=[ev], chainage_m=120000,
        )
        emitted = await reconcile_reaudit_findings(
            db, pid, run1_id,
            [
                (cand1, "Evidence verified", [ev.model_dump(mode="json")]),
                (cand_gone, "Needs manual verification", [ev.model_dump(mode="json")]),
            ],
            actor_id=uid, authoritative_doc_hashes={},
        )
        f1, f_gone = emitted

        # Short rationale rejected with HTTP 422
        with pytest.raises(HTTPException) as exc:
            await transition_finding(db, f1, to_status="Rejected", actor_id=uid, actor_role="reviewing_officer", rationale="too short")
        assert exc.value.status_code == 422

        # Reviewer forbidden from Accepted
        with pytest.raises(HTTPException) as exc_rbac:
            await transition_finding(db, f1, to_status="Accepted", actor_id=uid, actor_role="reviewer", rationale="Verified on page 19")
        assert exc_rbac.value.status_code == 403

        await transition_finding(db, f1, to_status="Accepted", actor_id=uid, actor_role="reviewing_officer", rationale="Verified empty Appendix A-IV")
        assert f1.status == "Accepted"

        # Re-audit preserves Accepted f1 and marks f_gone resolved_by_revision
        emitted2 = await reconcile_reaudit_findings(
            db, pid, run2_id,
            [(cand1, "Evidence verified", [ev.model_dump(mode="json")])],
            actor_id=uid, authoritative_doc_hashes={},
        )
        assert emitted2[0].finding_id == f1.finding_id
        assert emitted2[0].status == "Accepted"
        refreshed_gone = (await db.execute(select(Finding).where(Finding.finding_id == f_gone.finding_id))).scalar_one()
        assert refreshed_gone.status == "resolved_by_revision"

    # Narrator rejects hallucinated numbers
    cfg_on = Settings(enable_local_narration=True, no_external_ai=True)
    assert narrate_finding_local("Original 19", [ev], llm_call=lambda _t: "Fabricated 999 mismatch", settings=cfg_on) == "Original 19"
    assert narrate_finding_local("Original 19", [ev], llm_call=lambda _t: "Verified on page 19", settings=cfg_on) == "Verified on page 19"

    await engine.dispose()
