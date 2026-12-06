"""Export routes (/api/v1/projects/{pid}/exports/seal & /exports/{fmt})."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Response
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...db.models import AuditRun, CompletenessCheck, Document, Finding, Project
from ...export.exporter import compute_signoff_seal, export_bundle
from ...security import UserContext, VaultService, record_audit_event
from ...verifier.render import render_evidence_crop_for_finding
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
        doc_rows_cache: dict[str, Document] = dict(docs_by_name)
        all_docs_loaded = False

        async def _preload_all_docs() -> None:
            nonlocal all_docs_loaded
            if all_docs_loaded:
                return
            rows = (await db.execute(select(Document).where(Document.project_id == proj.project_id))).scalars().all()
            for row in rows:
                doc_rows_cache.setdefault(row.doc_name, row)
            all_docs_loaded = True

        for f in findings:
            if len(evidence_crops) >= _MAX_EMBEDDED_CROPS:
                break
            if any(
                str(ev.get("document_name") or "") not in doc_rows_cache
                for ev in (f.evidence_json or [])
                if str(ev.get("document_name") or "").lower().endswith(".pdf")
            ):
                await _preload_all_docs()

            def _load_pdf(doc_name: str) -> bytes | None:
                if doc_name in pdf_cache:
                    return pdf_cache[doc_name]
                doc = doc_rows_cache.get(doc_name)
                if doc is None:
                    return None
                try:
                    pdf_cache[doc_name] = vault.decrypt_all(proj.project_id, proj.wrapped_dek, doc.source_file_uri)
                    return pdf_cache[doc_name]
                except Exception:
                    return None

            crop_png = render_evidence_crop_for_finding(f.evidence_json or [], _load_pdf, dpi=110)
            if crop_png:
                evidence_crops[str(f.finding_id)] = crop_png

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
