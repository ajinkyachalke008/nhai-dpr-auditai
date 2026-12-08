"""Project CRUD, Completeness Matrix, Audit Logs, and Crypto-Shred Delete routes."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...config import Settings
from ...core.schemas import CompletenessCheckRead, ProjectCreate, ProjectRead
from ...db.models import AuditLog, AuditRun, CompletenessCheck, Document, Finding, Project, ProjectMembership, Structure
from ...engines.rule_catalog import RULE_CATALOG
from ...registry.completeness import evaluate_completeness
from ...registry.document_registry import stage_and_register_upload
from ...security import UserContext, VaultService, record_audit_event, require_role
from ..deps import get_app_settings, get_current_user, get_db, get_project_scope, get_session_maker, get_vault
from ..worker import execute_audit_pipeline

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


@router.post("/seed-sample", status_code=status.HTTP_202_ACCEPTED)
async def seed_nh753b_sample(
    background_tasks: BackgroundTasks,
    request: Request,
    user: UserContext = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    vault: VaultService = Depends(get_vault),
    settings: Settings = Depends(get_app_settings),
) -> dict:
    """Create or open the pre-built NH-753B sample bundle workspace and run its deterministic audit."""
    require_role(user.global_role, ("reviewing_officer", "admin"))
    sample_dir = Path(__file__).resolve().parents[4] / "nirikshak" / "samples" / "nh-753b-sample"
    if not sample_dir.is_dir():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="NH-753B sample bundle directory not found")

    existing = (
        await db.execute(select(Project).where(Project.code == "NH-753B", Project.deleted_at.is_(None)))
    ).scalar_one_or_none()
    if existing is not None:
        mem = (
            await db.execute(
                select(ProjectMembership).where(
                    ProjectMembership.project_id == existing.project_id,
                    ProjectMembership.user_id == user.user_id,
                )
            )
        ).scalar_one_or_none()
        if mem is None:
            db.add(ProjectMembership(project_id=existing.project_id, user_id=user.user_id, role=user.global_role))
        latest_run = (
            await db.execute(
                select(AuditRun).where(AuditRun.project_id == existing.project_id).order_by(desc(AuditRun.started_at)).limit(1)
            )
        ).scalar_one_or_none()
        if latest_run is not None and latest_run.status == "completed":
            return {
                "project_id": str(existing.project_id),
                "code": existing.code,
                "run_id": str(latest_run.run_id),
                "status": latest_run.status,
                "already_seeded": True,
            }
        proj = existing
    else:
        pid = uuid.uuid4()
        proj = Project(
            project_id=pid,
            code="NH-753B",
            name="GJ/MH Border - Sagbara - Dediapada - Netrang (Sample Bundle)",
            project_type="HAM",
            lane_upgrade="2_TO_4_LANE",
            wrapped_dek=vault.generate_wrapped_dek(pid),
            retention_days=365,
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
            details={"code": proj.code, "project_type": proj.project_type, "source": "sample_seeder"},
        )

    existing_docs = (
        await db.execute(select(Document).where(Document.project_id == proj.project_id))
    ).scalars().all()
    if not existing_docs:
        sample_files = [
            (fpath.name, fpath.read_bytes())
            for fpath in sorted(sample_dir.iterdir())
            if fpath.is_file() and fpath.suffix.lower() in (".pdf", ".xlsx", ".xlsm", ".pptx", ".kmz")
        ]
        await stage_and_register_upload(
            db,
            proj,
            user.user_id,
            sample_files,
            status="approved",
            vault=vault,
            settings=settings,
        )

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
    maker = get_session_maker(request)
    background_tasks.add_task(execute_audit_pipeline, maker, settings, proj.project_id, run_id, user.user_id)
    return {
        "project_id": str(proj.project_id),
        "code": proj.code,
        "run_id": str(run_id),
        "status": "queued",
        "already_seeded": False,
    }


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
    docs_all = list((await db.execute(select(Document).where(Document.project_id == proj.project_id))).scalars().all())
    if latest_run is None or latest_run.status != "completed":
        return await evaluate_completeness(
            None,
            proj,
            docs_all,
            latest_run.run_id if latest_run else uuid.uuid4(),
            {},
            persist=False,
            default_unprocessed=True,
        )
    res = await db.execute(
        select(CompletenessCheck).where(
            CompletenessCheck.project_id == proj.project_id,
            CompletenessCheck.audit_run_id == latest_run.run_id,
        )
    )
    checks = list(res.scalars().all())
    # If newer documents were uploaded after the latest completed run, surface them as unprocessed
    docs_by_id = {d.document_id: d for d in docs_all}
    newer_docs = [d for d in docs_all if latest_run.started_at and d.created_at and d.created_at > latest_run.started_at]
    if newer_docs:
        from ...registry.completeness import template_for_project
        tmpl_by_key = {item.key: item for item in template_for_project(proj.project_type, proj.lane_upgrade)}
        for chk in checks:
            tmpl = tmpl_by_key.get(chk.required_item_key)
            if not tmpl:
                continue
            newer_match = next((d for d in newer_docs if d.doc_type in tmpl.doc_types), None)
            if newer_match is not None:
                chk.state = "Uploaded but not processed"
                chk.matched_document_id = newer_match.document_id
                chk.reason = f"Newer upload {newer_match.doc_name} ({newer_match.revision_number}) awaits re-audit"
            elif chk.matched_document_id and chk.matched_document_id not in docs_by_id:
                chk.state = "Missing"
                chk.matched_document_id = None
    return checks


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
    finding_pins = []
    for f in findings:
        ev0 = f.evidence_json[0] if isinstance(f.evidence_json, list) and f.evidence_json else {}
        comp = ev0.get("comparison_pair", {}) if isinstance(ev0, dict) else {}
        finding_pins.append({
            "finding_id": str(f.finding_id),
            "rule_id": f.rule_id,
            "engine": f.engine,
            "severity": f.severity,
            "status": f.status,
            "title": f.title,
            "chainage_m": f.chainage_m,
            "affected_ranges": comp.get("affected_ranges", []) if isinstance(comp, dict) else [],
            "affected_chainages": comp.get("affected_chainages", []) if isinstance(comp, dict) else [],
        })

    # Derive fallback extent if project extent wasn't populated yet
    all_ch: list[int] = [s.chainage_m for s in structures] + [
        f.chainage_m for f in findings if f.chainage_m is not None
    ]
    start_m = proj.design_start_m if proj.design_start_m is not None else (min(all_ch) if all_ch else 0)
    end_m = proj.design_end_m if proj.design_end_m is not None else (max(all_ch) if all_ch else 0)
    raw_curves = corridor_meta.get("curves_summary") or {}
    curves_summary = {
        "total_hcurves": int(raw_curves.get("total_hcurves", 0) or 0),
        "total_vcurves": int(raw_curves.get("total_vcurves", 0) or 0),
        "flagged_curves": raw_curves.get("flagged_curves", []),
        "hcurves": raw_curves.get("hcurves", []),
        "vcurves": raw_curves.get("vcurves", []),
        "k_values_table": raw_curves.get("k_values_table", {}),
    }

    return {
        "project_id": str(proj.project_id),
        "project_code": proj.code,
        "extent": {"start_m": start_m, "end_m": end_m},
        "existing_extent": corridor_meta.get("existing_extent"),
        "design_length_km": corridor_meta.get("design_length_km"),
        "stated_length_km": corridor_meta.get("stated_length_km"),
        "kmz_length_km": corridor_meta.get("kmz_length_km", 0.0),
        "tcs_intervals": corridor_meta.get("tcs_intervals", []),
        "tcs_gaps": corridor_meta.get("tcs_gaps", []),
        "road_tables": corridor_meta.get("road_tables", []),
        "clearance_spec": corridor_meta.get("clearance_spec", []),
        "bypasses": corridor_meta.get("bypasses", []),
        "kmz_tracks": corridor_meta.get("kmz_tracks", []),
        "kmz_markers": corridor_meta.get("kmz_markers", []),
        "dxf_drawings": corridor_meta.get("dxf_drawings", []),
        "curves_summary": curves_summary,
        "structures": struct_points,
        "findings": finding_pins,
    }


@router.get("/{pid}/dashboard")
async def get_project_dashboard(
    ctx: tuple[AsyncSession, Project, str, UserContext] = Depends(get_project_scope),
) -> dict:
    """Return full NIRIKSHAK-style KPIs, 24-rule pass/fail coverage, and engineering comparisons."""
    db, proj, role, _user = ctx
    latest_run = (
        await db.execute(select(AuditRun).where(AuditRun.project_id == proj.project_id).order_by(desc(AuditRun.started_at)).limit(1))
    ).scalar_one_or_none()
    metrics = dict(latest_run.metrics_json or {}) if latest_run else {}
    overview = dict(metrics.get("overview", {}))

    docs = list((await db.execute(select(Document).where(Document.project_id == proj.project_id))).scalars().all())
    findings = list(
        (
            await db.execute(
                select(Finding).where(
                    Finding.project_id == proj.project_id,
                    Finding.status.notin_(("superseded", "resolved_by_revision")),
                )
            )
        ).scalars().all()
    )
    comp_rows: list[CompletenessCheck] = []
    if latest_run is not None:
        comp_rows = list(
            (
                await db.execute(
                    select(CompletenessCheck).where(
                        CompletenessCheck.project_id == proj.project_id,
                        CompletenessCheck.audit_run_id == latest_run.run_id,
                    )
                )
            ).scalars().all()
        )

    sev_counts: dict[str, int] = {"Critical": 0, "Major": 0, "Minor": 0, "Advisory": 0}
    by_rule: dict[str, list[Finding]] = {}
    for f in findings:
        sev_counts[f.severity] = sev_counts.get(f.severity, 0) + 1
        by_rule.setdefault(f.rule_id, []).append(f)

    stored_outcomes: dict[str, dict] = dict(metrics.get("rule_outcomes") or {})
    run_completed = latest_run is not None and latest_run.status == "completed"

    rule_outcomes: list[dict] = []
    checks_passed = 0
    checks_failed = 0
    checks_not_verifiable = 0
    checks_not_run = 0
    for r in RULE_CATALOG:
        matched = by_rule.get(r.rule_id, [])
        stored = stored_outcomes.get(r.rule_id)
        if not run_completed:
            rule_status = "NOT RUN"
            reason = "Audit has not completed yet"
            checked_count = 0
        elif matched:
            rule_status = "FAIL"
            reason = None
            checked_count = int((stored or {}).get("checked") or len(matched))
        elif stored is not None:
            raw_status = str(stored.get("status") or "NOT RUN")
            if raw_status == "PASS":
                rule_status = "PASS"
                reason = None
            elif raw_status == "NOT VERIFIABLE":
                rule_status = "NOT VERIFIABLE"
                reason = str(stored.get("reason") or "Required engineering inputs unavailable")
            else:
                rule_status = "NOT RUN"
                reason = str(stored.get("reason") or "Rule did not execute")
            checked_count = int(stored.get("checked") or 0)
        else:
            rule_status = "NOT RUN"
            reason = "Rule execution outcome not recorded for this run"
            checked_count = 0

        if rule_status == "PASS":
            checks_passed += 1
        elif rule_status == "FAIL":
            checks_failed += 1
        elif rule_status == "NOT VERIFIABLE":
            checks_not_verifiable += 1
        else:
            checks_not_run += 1

        rule_outcomes.append(
            {
                "rule_id": r.rule_id,
                "legacy_rule_id": r.legacy_rule_id,
                "engine": r.engine,
                "title": r.title,
                "standard": r.irc_morth_document,
                "clause": r.exact_clause,
                "severity": r.severity,
                "status": rule_status,
                "passed": rule_status == "PASS",
                "reason": reason,
                "checked_count": checked_count,
                "observations_count": len(matched),
                "finding_ids": [str(m.finding_id) for m in matched],
            }
        )

    comp_counts: dict[str, int] = {}
    for c in comp_rows:
        comp_counts[c.state] = comp_counts.get(c.state, 0) + 1

    pages_indexed = overview.get("pages_indexed")
    if pages_indexed is None:
        pages_indexed = sum(int(d.page_count or 0) for d in docs)

    return {
        "project": ProjectRead.model_validate(proj).model_dump(mode="json"),
        "effective_role": role,
        "latest_run": {
            "run_id": str(latest_run.run_id),
            "status": latest_run.status,
            "progress_pct": latest_run.progress_pct,
            "current_stage": latest_run.current_stage,
        }
        if latest_run
        else None,
        "documents_count": len(docs),
        "pages_indexed": int(pages_indexed),
        "checks_run": len(RULE_CATALOG),
        "checks_executed": checks_passed + checks_failed,
        "checks_passed": checks_passed,
        "checks_failed": checks_failed,
        "checks_not_verifiable": checks_not_verifiable,
        "checks_not_run": checks_not_run,
        "observations_count": len(findings),
        "severity_counts": sev_counts,
        "completeness_summary": comp_counts,
        "compared_summary": overview.get("compared_summary", {}),
        "rule_outcomes": rule_outcomes,
        "corridor_summary": metrics.get("corridor", {}),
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
