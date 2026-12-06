"""Audit execution and polling routes."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...config import Settings
from ...core.schemas import AuditRunRead
from ...db.models import AuditRun, Project
from ...security import UserContext, require_role
from ..worker import execute_audit_pipeline
from ..deps import get_app_settings, get_project_scope, get_session_maker

router = APIRouter(prefix="/projects/{pid}/audits", tags=["audits"])


@router.post("/run", response_model=AuditRunRead, status_code=status.HTTP_202_ACCEPTED)
async def trigger_audit(
    background_tasks: BackgroundTasks,
    request: Request,
    ctx: tuple[AsyncSession, Project, str, UserContext] = Depends(get_project_scope),
    settings: Settings = Depends(get_app_settings),
) -> AuditRun:
    db, proj, role, user = ctx
    require_role(role, ("reviewer", "reviewing_officer", "admin"))
    maker = get_session_maker(request)
    run_id = uuid.uuid4()
    run = AuditRun(
        run_id=run_id,
        project_id=proj.project_id,
        triggered_by=user.user_id,
        status="queued",
        progress_pct=0,
        current_stage="queued",
    )
    db.add(run)
    await db.commit()
    background_tasks.add_task(execute_audit_pipeline, maker, settings, proj.project_id, run_id, user.user_id)
    return run


@router.get("/{run_id}", response_model=AuditRunRead)
async def get_audit_status(
    run_id: uuid.UUID,
    ctx: tuple[AsyncSession, Project, str, UserContext] = Depends(get_project_scope),
) -> AuditRun:
    db, proj, _role, _user = ctx
    run = (
        await db.execute(select(AuditRun).where(AuditRun.project_id == proj.project_id, AuditRun.run_id == run_id))
    ).scalar_one_or_none()
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audit run not found")
    return run
