"""Audit execution, run history, run-vs-run diff, and polling routes."""

from __future__ import annotations

import uuid
from typing import Any, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...config import Settings
from ...core.schemas import AuditRunRead
from ...db.models import AuditRun, Finding, Project
from ...security import UserContext, require_role
from ..deps import get_app_settings, get_project_scope, get_session_maker
from ..worker import execute_audit_pipeline

router = APIRouter(prefix="/projects/{pid}/audits", tags=["audits"])


def _summarize_run(run: AuditRun) -> dict[str, Any]:
    metrics = dict(run.metrics_json or {})
    overview = dict(metrics.get("overview") or {})
    compared = dict(overview.get("compared_summary") or {})
    return {
        "run_id": str(run.run_id),
        "project_id": str(run.project_id),
        "status": run.status,
        "progress_pct": run.progress_pct,
        "current_stage": run.current_stage,
        "error_detail": run.error_detail,
        "started_at": run.started_at.isoformat() if run.started_at else None,
        "completed_at": run.completed_at.isoformat() if run.completed_at else None,
        "findings_total": metrics.get("findings_total"),
        "structures_linked": metrics.get("structures_linked"),
        "civil_cost_inr": compared.get("civil_cost_inr"),
        "total_a_inr": compared.get("total_a_inr"),
        "design_length_km": compared.get("design_length_km"),
        "tcs_segments_count": compared.get("tcs_segments_count"),
        "dxf_entities_total": overview.get("dxf_entities_total", 0),
        "authoritative_doc_count": len(metrics.get("authoritative_docs_snapshot") or []),
    }


async def _load_run_snapshot(
    db: AsyncSession,
    project_id: uuid.UUID,
    run: AuditRun,
) -> list[dict[str, Any]]:
    metrics = dict(run.metrics_json or {})
    snap = metrics.get("findings_snapshot")
    if isinstance(snap, list):
        return [dict(item) for item in snap if isinstance(item, dict)]

    # Fallback for legacy runs created before findings_snapshot was recorded
    rows = (
        await db.execute(
            select(Finding).where(Finding.project_id == project_id, Finding.audit_run_id == run.run_id)
        )
    ).scalars().all()
    return [
        {
            "finding_id": str(f.finding_id),
            "rule_id": f.rule_id,
            "engine": f.engine,
            "severity": f.severity,
            "title": f.title,
            "status": f.status,
            "fingerprint": f.fingerprint,
            "chainage_m": f.chainage_m,
            "prior_finding_id": str(f.prior_finding_id) if f.prior_finding_id else None,
        }
        for f in rows
    ]


@router.get("")
async def list_audit_runs(
    ctx: tuple[AsyncSession, Project, str, UserContext] = Depends(get_project_scope),
) -> list[dict[str, Any]]:
    """List all audit runs for a project ordered newest first."""
    db, proj, _role, _user = ctx
    runs = (
        await db.execute(
            select(AuditRun).where(AuditRun.project_id == proj.project_id).order_by(desc(AuditRun.started_at))
        )
    ).scalars().all()
    return [_summarize_run(r) for r in runs]


@router.get("/diff")
async def diff_audit_runs(
    base_run_id: Optional[uuid.UUID] = Query(default=None),
    target_run_id: Optional[uuid.UUID] = Query(default=None),
    ctx: tuple[AsyncSession, Project, str, UserContext] = Depends(get_project_scope),
) -> dict[str, Any]:
    """Compare two completed audit runs (defaults to previous vs latest completed)."""
    db, proj, _role, _user = ctx
    completed_runs = list(
        (
            await db.execute(
                select(AuditRun)
                .where(AuditRun.project_id == proj.project_id, AuditRun.status == "completed")
                .order_by(desc(AuditRun.started_at))
            )
        ).scalars().all()
    )
    by_id = {r.run_id: r for r in completed_runs}

    if not completed_runs:
        return {
            "base_run": None,
            "target_run": None,
            "resolved_findings": [],
            "new_findings": [],
            "persistent_findings": [],
            "document_changes": [],
            "metric_deltas": {},
        }

    target_run = by_id.get(target_run_id) if target_run_id else completed_runs[0]
    if target_run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target completed audit run not found")

    if base_run_id is not None:
        base_run = by_id.get(base_run_id)
        if base_run is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Base completed audit run not found")
    else:
        others = [r for r in completed_runs if r.run_id != target_run.run_id]
        base_run = others[0] if others else None

    target_snap = await _load_run_snapshot(db, proj.project_id, target_run)
    target_by_fp = {item["fingerprint"]: item for item in target_snap if item.get("fingerprint")}

    if base_run is None:
        return {
            "base_run": None,
            "target_run": _summarize_run(target_run),
            "resolved_findings": [],
            "new_findings": target_snap,
            "persistent_findings": [],
            "document_changes": [
                {
                    "doc_type": d.get("doc_type", "other"),
                    "change_type": "initial",
                    "base_doc_name": None,
                    "base_revision": None,
                    "target_doc_name": d.get("doc_name"),
                    "target_revision": d.get("revision_number"),
                }
                for d in ((target_run.metrics_json or {}).get("authoritative_docs_snapshot") or [])
            ],
            "metric_deltas": {
                "resolved_count": 0,
                "new_count": len(target_snap),
                "persistent_count": 0,
                "findings_delta": len(target_snap),
            },
        }

    base_snap = await _load_run_snapshot(db, proj.project_id, base_run)
    base_by_fp = {item["fingerprint"]: item for item in base_snap if item.get("fingerprint")}

    live_status_by_id = {
        str(fid): st
        for fid, st in (
            await db.execute(
                select(Finding.finding_id, Finding.status).where(Finding.project_id == proj.project_id)
            )
        ).all()
    }

    resolved_findings: list[dict[str, Any]] = []
    persistent_findings: list[dict[str, Any]] = []
    new_findings: list[dict[str, Any]] = []

    for fp, base_item in base_by_fp.items():
        if fp in target_by_fp:
            tgt_item = target_by_fp[fp]
            live_st = live_status_by_id.get(tgt_item.get("finding_id", ""), tgt_item.get("status", ""))
            persistent_findings.append({
                **tgt_item,
                "base_status": base_item.get("status"),
                "target_status": live_st,
                "verdict_preserved": live_st in ("Accepted", "Rejected"),
            })
        else:
            live_st = live_status_by_id.get(base_item.get("finding_id", ""), "resolved_by_revision")
            resolved_findings.append({
                **base_item,
                "live_status": live_st,
            })

    for fp, tgt_item in target_by_fp.items():
        if fp not in base_by_fp:
            live_st = live_status_by_id.get(tgt_item.get("finding_id", ""), tgt_item.get("status", ""))
            new_findings.append({
                **tgt_item,
                "status": live_st,
            })

    base_docs = {
        (d.get("doc_type") or d.get("doc_name", "")): d
        for d in ((base_run.metrics_json or {}).get("authoritative_docs_snapshot") or [])
    }
    target_docs = {
        (d.get("doc_type") or d.get("doc_name", "")): d
        for d in ((target_run.metrics_json or {}).get("authoritative_docs_snapshot") or [])
    }
    document_changes: list[dict[str, Any]] = []
    for k in sorted(set(base_docs) | set(target_docs)):
        bd = base_docs.get(k)
        td = target_docs.get(k)
        if bd and td:
            if bd.get("sha256") != td.get("sha256") or bd.get("doc_name") != td.get("doc_name"):
                change_type = "upgraded"
            else:
                change_type = "unchanged"
        elif td and not bd:
            change_type = "added"
        else:
            change_type = "removed"
        document_changes.append({
            "doc_type": k,
            "change_type": change_type,
            "base_doc_name": bd.get("doc_name") if bd else None,
            "base_revision": bd.get("revision_number") if bd else None,
            "target_doc_name": td.get("doc_name") if td else None,
            "target_revision": td.get("revision_number") if td else None,
        })

    base_sum = _summarize_run(base_run)
    tgt_sum = _summarize_run(target_run)

    def _num_delta(key: str) -> Optional[float]:
        bv, tv = base_sum.get(key), tgt_sum.get(key)
        if isinstance(bv, (int, float)) and isinstance(tv, (int, float)):
            return round(float(tv) - float(bv), 3)
        return None

    return {
        "base_run": base_sum,
        "target_run": tgt_sum,
        "resolved_findings": resolved_findings,
        "new_findings": new_findings,
        "persistent_findings": persistent_findings,
        "document_changes": document_changes,
        "metric_deltas": {
            "resolved_count": len(resolved_findings),
            "new_count": len(new_findings),
            "persistent_count": len(persistent_findings),
            "findings_delta": len(target_snap) - len(base_snap),
            "civil_cost_delta_inr": _num_delta("civil_cost_inr"),
            "total_a_delta_inr": _num_delta("total_a_inr"),
            "design_length_delta_km": _num_delta("design_length_km"),
            "tcs_segments_delta": _num_delta("tcs_segments_count"),
            "dxf_entities_delta": _num_delta("dxf_entities_total"),
        },
    }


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
