"""Export routes (/api/v1/projects/{pid}/exports/{fmt})."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Response
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...db.models import AuditRun, CompletenessCheck, Finding, Project
from ...export.exporter import export_bundle
from ...security import UserContext, record_audit_event
from ..deps import get_project_scope

router = APIRouter(prefix="/projects/{pid}/exports", tags=["exports"])


@router.get("/{fmt}")
async def download_export(
    fmt: Literal["docx", "xlsx", "pdf", "json", "md"],
    ctx: tuple[AsyncSession, Project, str, UserContext] = Depends(get_project_scope),
) -> Response:
    db, proj, _role, user = ctx
    latest_run = (
        await db.execute(select(AuditRun).where(AuditRun.project_id == proj.project_id).order_by(desc(AuditRun.started_at)).limit(1))
    ).scalar_one_or_none()
    completeness: list[CompletenessCheck] = []
    if latest_run is not None:
        completeness = list(
            (await db.execute(select(CompletenessCheck).where(CompletenessCheck.project_id == proj.project_id, CompletenessCheck.audit_run_id == latest_run.run_id))).scalars().all()
        )
    findings = list(
        (await db.execute(select(Finding).where(Finding.project_id == proj.project_id, Finding.status.notin_(("superseded", "resolved_by_revision"))))).scalars().all()
    )
    blob, media_type, fname = export_bundle(proj, completeness, findings, fmt)
    await record_audit_event(
        db,
        project_id=proj.project_id,
        actor_id=user.user_id,
        action="EXPORT_GENERATED",
        resource_type="export",
        resource_id=fname,
        details={"format": fmt, "findings": len(findings)},
    )
    return Response(
        content=blob,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{fname}"'},
    )
