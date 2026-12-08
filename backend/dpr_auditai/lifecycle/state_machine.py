"""Finding Lifecycle State Machine with RBAC and rationale guards (Improvement 7)."""

from __future__ import annotations

import uuid
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.models import Finding, FindingTransition
from ..security import record_audit_event, require_role

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "Potential discrepancy": {"Evidence verified", "Needs manual verification", "Not verifiable", "Clarification requested"},
    "Evidence verified": {"Accepted", "Rejected", "Needs manual verification", "Clarification requested"},
    "Needs manual verification": {"Evidence verified", "Accepted", "Rejected", "Not verifiable", "Clarification requested"},
    "Not verifiable": {"Needs manual verification", "Accepted", "Rejected", "Clarification requested"},
    "Clarification requested": {"Needs manual verification", "Evidence verified", "Not verifiable", "Accepted", "Rejected"},
    "Accepted": {"Needs manual verification", "Rejected", "Clarification requested"},
    "Rejected": {"Needs manual verification", "Accepted", "Clarification requested"},
}

OFFICER_ONLY_TARGET_STATES = {"Accepted", "Rejected"}
RATIONALE_REQUIRED_STATES = {"Rejected", "Clarification requested"}


async def transition_finding(
    db: AsyncSession,
    finding: Finding,
    *,
    to_status: str,
    actor_id: uuid.UUID,
    actor_role: str,
    rationale: Optional[str] = None,
) -> FindingTransition:
    from_status = finding.status
    allowed = ALLOWED_TRANSITIONS.get(from_status, set())
    if to_status not in allowed:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid transition from '{from_status}' to '{to_status}'",
        )

    if to_status in OFFICER_ONLY_TARGET_STATES:
        require_role(actor_role, ("reviewing_officer", "admin"))
    else:
        require_role(actor_role, ("reviewer", "reviewing_officer", "admin"))

    cleaned_rationale = (rationale or "").strip()
    needs_rationale = (
        to_status in RATIONALE_REQUIRED_STATES
        or (from_status == "Needs manual verification" and to_status == "Accepted")
        or (from_status == "Not verifiable" and to_status in ("Accepted", "Rejected"))
    )
    if needs_rationale and len(cleaned_rationale) < 10:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="A rationale of at least 10 characters is required for this transition",
        )

    finding.status = to_status
    tr = FindingTransition(
        transition_id=uuid.uuid4(),
        finding_id=finding.finding_id,
        project_id=finding.project_id,
        actor_id=actor_id,
        actor_role=actor_role,
        from_status=from_status,
        to_status=to_status,
        rationale=cleaned_rationale or None,
    )
    db.add(tr)
    await record_audit_event(
        db,
        project_id=finding.project_id,
        actor_id=actor_id,
        action="FINDING_STATUS_TRANSITION",
        resource_type="finding",
        resource_id=str(finding.finding_id),
        details={"from": from_status, "to": to_status, "rationale": cleaned_rationale},
    )
    await db.flush()
    return tr


async def edit_finding_observation(
    db: AsyncSession,
    finding: Finding,
    *,
    actor_id: uuid.UUID,
    actor_role: str,
    rationale: str,
    title: Optional[str] = None,
    finding_text: Optional[str] = None,
    severity: Optional[str] = None,
    suggested_action: Optional[str] = None,
) -> Finding:
    """Allow officers to refine observation wording while preserving evidence_json and logging provenance."""
    require_role(actor_role, ("reviewing_officer", "admin"))
    cleaned_rationale = rationale.strip()
    if len(cleaned_rationale) < 10:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="A rationale of at least 10 characters is required to edit observation wording",
        )

    changes: dict[str, dict[str, Optional[str]]] = {}
    if title is not None and title.strip() and title.strip() != finding.title:
        changes["title"] = {"before": finding.title, "after": title.strip()}
        finding.title = title.strip()
    if finding_text is not None and finding_text.strip() and finding_text.strip() != finding.finding_text:
        changes["finding_text"] = {"before": finding.finding_text, "after": finding_text.strip()}
        finding.finding_text = finding_text.strip()
    if severity is not None and severity != finding.severity:
        changes["severity"] = {"before": finding.severity, "after": severity}
        finding.severity = severity
    if suggested_action is not None and suggested_action.strip() != (finding.suggested_action or ""):
        changes["suggested_action"] = {
            "before": finding.suggested_action,
            "after": suggested_action.strip() or None,
        }
        finding.suggested_action = suggested_action.strip() or None

    if not changes:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No observation wording changes provided",
        )

    await record_audit_event(
        db,
        project_id=finding.project_id,
        actor_id=actor_id,
        action="OBSERVATION_EDITED",
        resource_type="finding",
        resource_id=str(finding.finding_id),
        details={"changes": changes, "rationale": cleaned_rationale, "actor_role": actor_role},
    )
    await db.flush()
    return finding
