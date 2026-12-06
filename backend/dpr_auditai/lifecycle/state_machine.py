"""Finding Lifecycle State Machine with RBAC and rationale guards (Improvement 7)."""

from __future__ import annotations

import uuid
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.models import Finding, FindingTransition
from ..security import record_audit_event, require_role

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "Potential discrepancy": {"Evidence verified", "Needs manual verification", "Not verifiable"},
    "Evidence verified": {"Accepted", "Rejected", "Needs manual verification"},
    "Needs manual verification": {"Evidence verified", "Accepted", "Rejected", "Not verifiable"},
    "Not verifiable": {"Needs manual verification", "Accepted", "Rejected"},
    "Accepted": {"Needs manual verification", "Rejected"},
    "Rejected": {"Needs manual verification", "Accepted"},
}

OFFICER_ONLY_TARGET_STATES = {"Accepted", "Rejected"}
RATIONALE_REQUIRED_STATES = {"Rejected"}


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
