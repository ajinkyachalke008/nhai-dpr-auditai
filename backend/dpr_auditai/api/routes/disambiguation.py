"""Officer Disambiguation Queue routes."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.schemas import DisambiguationResolveRequest
from ...db.models import Project, UncertainMatch
from ...security import UserContext, record_audit_event, require_role
from ..deps import get_project_scope

router = APIRouter(prefix="/projects/{pid}/disambiguation", tags=["disambiguation"])


@router.get("")
async def list_disambiguation(
    status_filter: str | None = None,
    ctx: tuple[AsyncSession, Project, str, UserContext] = Depends(get_project_scope),
) -> list[dict]:
    db, proj, _role, _user = ctx
    stmt = select(UncertainMatch).where(UncertainMatch.project_id == proj.project_id)
    if status_filter:
        stmt = stmt.where(UncertainMatch.status == status_filter)
    res = await db.execute(stmt)
    return [
        {
            "match_id": str(m.match_id),
            "source_record": m.source_record,
            "candidate_structures": m.candidate_structures,
            "uncertainty_reason": m.uncertainty_reason,
            "confidence": float(m.confidence),
            "status": m.status,
            "resolved_structure_id": str(m.resolved_structure_id) if m.resolved_structure_id else None,
            "officer_note": m.officer_note,
        }
        for m in res.scalars().all()
    ]


@router.post("/{mid}/resolve")
async def resolve_disambiguation(
    mid: uuid.UUID,
    body: DisambiguationResolveRequest,
    ctx: tuple[AsyncSession, Project, str, UserContext] = Depends(get_project_scope),
) -> dict:
    db, proj, role, user = ctx
    m = (
        await db.execute(select(UncertainMatch).where(UncertainMatch.project_id == proj.project_id, UncertainMatch.match_id == mid))
    ).scalar_one_or_none()
    if m is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Disambiguation item not found")

    # Reviewer may submit draft note only; binding resolution requires reviewing_officer or admin
    if role == "reviewer":
        m.officer_note = body.officer_note or ""
        await db.flush()
        return {"match_id": str(m.match_id), "status": m.status, "draft_note_saved": True}

    require_role(role, ("reviewing_officer", "admin"))
    m.status = body.resolution
    m.resolved_structure_id = body.resolved_structure_id
    m.officer_note = body.officer_note
    m.resolved_by = user.user_id
    m.resolved_at = datetime.now(timezone.utc)
    await record_audit_event(
        db,
        project_id=proj.project_id,
        actor_id=user.user_id,
        action="DISAMBIGUATION_RESOLVED",
        resource_type="uncertain_match",
        resource_id=str(m.match_id),
        details={"resolution": body.resolution},
    )
    await db.flush()
    return {"match_id": str(m.match_id), "status": m.status, "resolved_structure_id": str(m.resolved_structure_id) if m.resolved_structure_id else None}
