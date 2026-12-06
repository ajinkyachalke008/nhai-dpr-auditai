"""Export routes (/api/v1/projects/{pid}/exports/seal & /exports/{fmt})."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Response
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...db.models import AuditRun, CompletenessCheck, Document, Finding, Project
from ...export.exporter import compute_signoff_seal, export_bundle
from ...security import UserContext, VaultService, record_audit_event
from ...verifier.render import render_pdf_evidence_png
from ..deps import get_project_scope, get_vault

router = APIRouter(prefix="/projects/{pid}/exports", tags=["exports"])

_MAX_EMBEDDED_CROPS = 25


async def _load_export_context(
    db: AsyncSession,
    proj: Project,
    user: UserContext,
) -> tuple[list[CompletenessCheck], list[Finding], list[Document], dict]:
    latest_run = (
        await db.execute(
            select(AuditRun).where(AuditRun.project_id == proj.project_id).order_by(desc(AuditRun.started_at)).limit(1)
        )
    ).scalar_one_or_none()
    completeness: list[CompletenessCheck] = []
    if latest_run is not None:
        completeness = list(
            (
                await db.execute(
                    select(CompletenessCheck).where(
                        CompletenessCheck.project_id == proj.project_id,
                        CompletenessCheck.audit_run_id == latest_run.run_id,
                    )
                )
            ).scalars().all()
        )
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
    auth_docs = list(
        (
            await db.execute(
                select(Document).where(
                    Document.project_id == proj.project_id,
                    Document.is_authoritative.is_(True),
                )
            )
        ).scalars().all()
    )
    seal = compute_signoff_seal(
        proj,
        findings,
        latest_run_id=str(latest_run.run_id) if latest_run else None,
        authoritative_doc_hashes=[d.sha256 for d in auth_docs],
        actor_email=user.email,
        actor_role=user.global_role,
    )
    return completeness, findings, auth_docs, seal


@router.get("/seal")
async def get_export_seal(
    ctx: tuple[AsyncSession, Project, str, UserContext] = Depends(get_project_scope),
) -> dict:
    """Preview cryptographic SHA-256 sign-off seal and unresolved triage tally."""
    db, proj, _role, user = ctx
    _comp, _findings, _docs, seal = await _load_export_context(db, proj, user)
    return seal


@router.get("/{fmt}")
async def download_export(
    fmt: Literal["docx", "xlsx", "pdf", "json", "md"],
    ctx: tuple[AsyncSession, Project, str, UserContext] = Depends(get_project_scope),
    vault: VaultService = Depends(get_vault),
) -> Response:
    db, proj, _role, user = ctx
    completeness, findings, auth_docs, seal = await _load_export_context(db, proj, user)

    evidence_crops: dict[str, bytes] = {}
    if fmt in ("docx", "pdf"):
        docs_by_name = {d.doc_name: d for d in auth_docs}
        pdf_cache: dict[str, bytes] = {}
        for f in findings:
            if len(evidence_crops) >= _MAX_EMBEDDED_CROPS:
                break
            for ev in f.evidence_json or []:
                doc_name = str(ev.get("document_name") or "")
                page_no = ev.get("page")
                if not doc_name.lower().endswith(".pdf") or not page_no:
                    continue
                doc = docs_by_name.get(doc_name)
                if doc is None:
                    doc = (
                        await db.execute(
                            select(Document).where(Document.project_id == proj.project_id, Document.doc_name == doc_name)
                        )
                    ).scalar_one_or_none()
                if doc is None:
                    continue
                if doc.doc_name not in pdf_cache:
                    try:
                        pdf_cache[doc.doc_name] = vault.decrypt_all(proj.project_id, proj.wrapped_dek, doc.source_file_uri)
                    except Exception:
                        continue
                try:
                    crop_png = render_pdf_evidence_png(
                        pdf_cache[doc.doc_name],
                        int(page_no),
                        bbox=ev.get("bbox"),
                        mode="crop",
                        dpi=110,
                    )
                    evidence_crops[str(f.finding_id)] = crop_png
                    break
                except Exception:
                    continue

    blob, media_type, fname = export_bundle(
        proj,
        completeness,
        findings,
        fmt,
        evidence_crops=evidence_crops,
        signoff_seal=seal,
    )
    await record_audit_event(
        db,
        project_id=proj.project_id,
        actor_id=user.user_id,
        action="EXPORT_GENERATED",
        resource_type="export",
        resource_id=fname,
        details={
            "format": fmt,
            "findings": len(findings),
            "embedded_crops": len(evidence_crops),
            "seal_state": seal["seal_state"],
            "seal_sha256": seal["seal_sha256"],
        },
    )
    return Response(
        content=blob,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{fname}"',
            "X-DPR-AuditAI-Seal": seal["seal_sha256"],
            "X-DPR-AuditAI-Seal-State": seal["seal_state"],
        },
    )
