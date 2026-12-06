"""Project CRUD, Completeness Matrix, Audit Logs, and Crypto-Shred Delete routes."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.schemas import CompletenessCheckRead, ProjectCreate, ProjectRead
from ...db.models import AuditLog, AuditRun, CompletenessCheck, Finding, Project, ProjectMembership, Structure
from ...security import UserContext, VaultService, record_audit_event, require_role
from ..deps import get_current_user, get_db, get_project_scope, get_vault

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=list[ProjectRead])
async def list_projects(
    user: UserContext = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[Project]:
    if user.global_role == "admin":
        res = await db.execute(select(Project).where(Project.deleted_at.is_(None)).order_by(desc(Project.created_at)))
        return list(res.scalars().all())
    res = await db.execute(
        select(Project)
        .join(ProjectMembership, ProjectMembership.project_id == Project.project_id)
        .where(ProjectMembership.user_id == user.user_id, Project.deleted_at.is_(None))
        .order_by(desc(Project.created_at))
    )
    return list(res.scalars().all())


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
async def create_project(
    body: ProjectCreate,
    user: UserContext = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    vault: VaultService = Depends(get_vault),
) -> Project:
    require_role(user.global_role, ("reviewing_officer", "admin"))
    existing = (await db.execute(select(Project).where(Project.code == body.code))).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Project code '{body.code}' already exists")

    pid = uuid.uuid4()
    proj = Project(
        project_id=pid,
        code=body.code,
        name=body.name,
        project_type=body.project_type,
        lane_upgrade=body.lane_upgrade,
        wrapped_dek=vault.generate_wrapped_dek(pid),
        retention_days=body.retention_days,
        created_by=user.user_id,
    )
    db.add(proj)
    await db.flush()
    db.add(ProjectMembership(project_id=pid, user_id=user.user_id, role=user.global_role))
    await record_audit_event(
        db,
        project_id=pid,
        actor_id=user.user_id,
        action="PROJECT_CREATED",
        resource_type="project",
        resource_id=str(pid),
        details={"code": body.code, "project_type": body.project_type},
    )
    return proj


@router.get("/{pid}")
async def get_project_summary(
    ctx: tuple[AsyncSession, Project, str, UserContext] = Depends(get_project_scope),
) -> dict:
    db, proj, role, _user = ctx
    latest_run = (
        await db.execute(select(AuditRun).where(AuditRun.project_id == proj.project_id).order_by(desc(AuditRun.started_at)).limit(1))
    ).scalar_one_or_none()
    findings = (
        await db.execute(select(Finding).where(Finding.project_id == proj.project_id, Finding.status.notin_(("superseded", "resolved_by_revision"))))
    ).scalars().all()
    sev_counts: dict[str, int] = {"Critical": 0, "Major": 0, "Minor": 0, "Advisory": 0}
    for f in findings:
        sev_counts[f.severity] = sev_counts.get(f.severity, 0) + 1
    return {
        "project": ProjectRead.model_validate(proj).model_dump(mode="json"),
        "effective_role": role,
        "latest_run": {
            "run_id": str(latest_run.run_id),
            "status": latest_run.status,
            "progress_pct": latest_run.progress_pct,
            "current_stage": latest_run.current_stage,
        } if latest_run else None,
        "severity_counts": sev_counts,
        "total_active_findings": len(findings),
    }


@router.get("/{pid}/completeness", response_model=list[CompletenessCheckRead])
async def get_completeness(
    ctx: tuple[AsyncSession, Project, str, UserContext] = Depends(get_project_scope),
) -> list[CompletenessCheck]:
    db, proj, _role, _user = ctx
    latest_run = (
        await db.execute(select(AuditRun).where(AuditRun.project_id == proj.project_id).order_by(desc(AuditRun.started_at)).limit(1))
    ).scalar_one_or_none()
    if latest_run is None:
        return []
    res = await db.execute(
        select(CompletenessCheck).where(
            CompletenessCheck.project_id == proj.project_id,
            CompletenessCheck.audit_run_id == latest_run.run_id,
        )
    )
    return list(res.scalars().all())


@router.get("/{pid}/audit-logs")
async def get_project_audit_logs(
    ctx: tuple[AsyncSession, Project, str, UserContext] = Depends(get_project_scope),
) -> list[dict]:
    db, proj, _role, _user = ctx
    res = await db.execute(
        select(AuditLog).where(AuditLog.project_id == proj.project_id).order_by(desc(AuditLog.created_at))
    )
    return [
        {
            "event_id": str(e.event_id),
            "action": e.action,
            "resource_type": e.resource_type,
            "resource_id": e.resource_id,
            "actor_id": str(e.actor_id) if e.actor_id else None,
            "details": e.details_json,
            "created_at": e.created_at.isoformat() if e.created_at else None,
        }
        for e in res.scalars().all()
    ]


@router.get("/{pid}/corridor")
async def get_project_corridor(
    ctx: tuple[AsyncSession, Project, str, UserContext] = Depends(get_project_scope),
) -> dict:
    """Return chainage straight-line diagram telemetry, structures, findings, TCS gaps, and KMZ tracks."""
    db, proj, _role, _user = ctx
    latest_run = (
        await db.execute(select(AuditRun).where(AuditRun.project_id == proj.project_id).order_by(desc(AuditRun.started_at)).limit(1))
    ).scalar_one_or_none()
    corridor_meta = dict((latest_run.metrics_json or {}).get("corridor", {})) if latest_run else {}

    structures = (
        await db.execute(select(Structure).where(Structure.project_id == proj.project_id).order_by(Structure.chainage_m))
    ).scalars().all()
    findings = (
        await db.execute(
            select(Finding).where(
                Finding.project_id == proj.project_id,
                Finding.status.notin_(("superseded", "resolved_by_revision")),
            )
        )
    ).scalars().all()

    struct_points = [
        {
            "structure_id": str(s.structure_id),
            "canonical_key": s.canonical_key,
            "structure_type": s.structure_type,
            "chainage_m": s.chainage_m,
            "start_chainage_m": s.start_chainage_m,
            "end_chainage_m": s.end_chainage_m,
            "chainage_basis": s.chainage_basis,
            "side": s.side,
            "direction": s.direction,
            "engineering_details": s.engineering_details,
        }
        for s in structures
    ]
    finding_pins = [
        {
            "finding_id": str(f.finding_id),
            "rule_id": f.rule_id,
            "engine": f.engine,
            "severity": f.severity,
            "status": f.status,
            "title": f.title,
            "chainage_m": f.chainage_m,
        }
        for f in findings
    ]

    # Derive fallback extent if project extent wasn't populated yet
    all_ch: list[int] = [s.chainage_m for s in structures] + [
        f.chainage_m for f in findings if f.chainage_m is not None
    ]
    start_m = proj.design_start_m if proj.design_start_m is not None else (min(all_ch) if all_ch else 0)
    end_m = proj.design_end_m if proj.design_end_m is not None else (max(all_ch) if all_ch else 0)

    return {
        "project_id": str(proj.project_id),
        "project_code": proj.code,
        "extent": {"start_m": start_m, "end_m": end_m},
        "design_length_km": corridor_meta.get("design_length_km"),
        "stated_length_km": corridor_meta.get("stated_length_km"),
        "kmz_length_km": corridor_meta.get("kmz_length_km", 0.0),
        "tcs_intervals": corridor_meta.get("tcs_intervals", []),
        "tcs_gaps": corridor_meta.get("tcs_gaps", []),
        "kmz_tracks": corridor_meta.get("kmz_tracks", []),
        "kmz_markers": corridor_meta.get("kmz_markers", []),
        "curves_summary": corridor_meta.get("curves_summary", {"total_hcurves": 0, "total_vcurves": 0, "flagged_curves": []}),
        "structures": struct_points,
        "findings": finding_pins,
    }


@router.delete("/{pid}", status_code=status.HTTP_200_OK)
async def delete_project(
    ctx: tuple[AsyncSession, Project, str, UserContext] = Depends(get_project_scope),
    vault: VaultService = Depends(get_vault),
) -> dict:
    db, proj, role, user = ctx
    require_role(role, ("reviewing_officer", "admin"))
    pid = proj.project_id
    code = proj.code
    vault.crypto_shred(pid)
    # Wipe DEK and delete project row while leaving audit_logs intact + writing tombstone
    proj.wrapped_dek = b""
    proj.deleted_at = datetime.now(timezone.utc)
    await db.delete(proj)
    await record_audit_event(
        db,
        project_id=pid,
        actor_id=user.user_id,
        action="PROJECT_DELETED_TOMBSTONE",
        resource_type="project",
        resource_id=str(pid),
        details={"code": code},
    )
    return {"deleted": True, "project_id": str(pid)}
