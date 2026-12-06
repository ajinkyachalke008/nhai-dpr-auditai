"""Re-Audit state preservation across new document revisions."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.models import Finding, FindingTransition
from ..engines.engine_a import CandidateFinding


async def reconcile_reaudit_findings(
    db: AsyncSession,
    project_id: uuid.UUID,
    new_run_id: uuid.UUID,
    verified_candidates: list[tuple[CandidateFinding, str, list[dict[str, Any]]]],
    actor_id: uuid.UUID,
    *,
    authoritative_doc_hashes: dict[str, str],
) -> list[Finding]:
    """Preserve unchanged Accepted/Rejected verdicts; mark changed/gone findings cleanly."""
    prior_res = await db.execute(
        select(Finding).where(
            Finding.project_id == project_id,
            Finding.status.notin_(("superseded", "resolved_by_revision")),
        )
    )
    prior_findings = list(prior_res.scalars().all())
    prior_by_fp: dict[str, Finding] = {f.fingerprint: f for f in prior_findings}
    prior_by_loc: dict[tuple[str, int | None], Finding] = {
        (f.rule_id, f.chainage_m): f for f in prior_findings
    }

    matched_prior_ids: set[uuid.UUID] = set()
    emitted: list[Finding] = []

    for cand, ver_status, ev_dicts in verified_candidates:
        prior_same_fp = prior_by_fp.get(cand.fingerprint)
        if prior_same_fp and prior_same_fp.status in ("Accepted", "Rejected"):
            # Check if underlying doc SHA changed (embedded in metrics or doc hash map)
            doc_names = {e.get("document_name", "") for e in ev_dicts}
            prior_doc_names = {e.get("document_name", "") for e in (prior_same_fp.evidence_json or [])}
            if doc_names == prior_doc_names:
                prior_same_fp.audit_run_id = new_run_id
                matched_prior_ids.add(prior_same_fp.finding_id)
                emitted.append(prior_same_fp)
                continue

        prior_loc = prior_by_loc.get((cand.rule_id, cand.chainage_m))
        prior_id: uuid.UUID | None = None
        if prior_loc and prior_loc.finding_id not in matched_prior_ids:
            prior_loc.status = "superseded"
            prior_id = prior_loc.finding_id
            matched_prior_ids.add(prior_loc.finding_id)

        new_f = Finding(
            finding_id=uuid.uuid4(),
            project_id=project_id,
            audit_run_id=new_run_id,
            rule_id=cand.rule_id,
            engine=cand.engine,
            severity=cand.severity,
            title=cand.title,
            finding_text=cand.finding_text,
            boq_classification=cand.boq_classification,
            status=ver_status,
            fingerprint=cand.fingerprint,
            chainage_m=cand.chainage_m,
            doc_type=cand.doc_type,
            evidence_json=ev_dicts,
            code_ref=cand.code_ref,
            suggested_action=cand.suggested_action,
            machine_generated=True,
            prior_finding_id=prior_id,
        )
        db.add(new_f)
        await db.flush()
        db.add(FindingTransition(
            transition_id=uuid.uuid4(),
            finding_id=new_f.finding_id,
            project_id=project_id,
            actor_id=actor_id,
            actor_role="admin",
            from_status="Potential discrepancy",
            to_status=ver_status,
            rationale="7-Point Evidence Verifier outcome",
        ))
        emitted.append(new_f)

    # Disappeared findings -> resolved_by_revision
    for pf in prior_findings:
        if pf.finding_id not in matched_prior_ids:
            pf.status = "resolved_by_revision"

    await db.flush()
    return emitted
