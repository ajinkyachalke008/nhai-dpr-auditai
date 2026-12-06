"""Findings query, Finding Lifecycle transitions, and Evidence PNG/bbox render routes."""

from __future__ import annotations

import io
import uuid
from typing import Optional

import pymupdf
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from PIL import Image, ImageDraw
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.schemas import FindingRead, FindingTransitionRequest
from ...db.models import Document, Finding, Project
from ...lifecycle.state_machine import transition_finding
from ...security import UserContext, VaultService
from ..deps import get_project_scope, get_vault

router = APIRouter(prefix="/projects/{pid}", tags=["findings"])


@router.get("/findings", response_model=list[FindingRead])
async def list_findings(
    engine: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    rule_id: Optional[str] = Query(default=None),
    boq_classification: Optional[str] = Query(default=None),
    ctx: tuple[AsyncSession, Project, str, UserContext] = Depends(get_project_scope),
) -> list[Finding]:
    db, proj, _role, _user = ctx
    stmt = select(Finding).where(
        Finding.project_id == proj.project_id,
        Finding.status.notin_(("superseded", "resolved_by_revision")),
    )
    if engine:
        stmt = stmt.where(Finding.engine == engine.upper())
    if severity:
        stmt = stmt.where(Finding.severity == severity)
    if status_filter:
        stmt = stmt.where(Finding.status == status_filter)
    if rule_id:
        stmt = stmt.where(Finding.rule_id == rule_id)
    if boq_classification:
        stmt = stmt.where(Finding.boq_classification == boq_classification)
    stmt = stmt.order_by(desc(Finding.created_at))
    return list((await db.execute(stmt)).scalars().all())


@router.patch("/findings/{fid}/status", response_model=FindingRead)
async def patch_finding_status(
    fid: uuid.UUID,
    body: FindingTransitionRequest,
    ctx: tuple[AsyncSession, Project, str, UserContext] = Depends(get_project_scope),
) -> Finding:
    db, proj, role, user = ctx
    finding = (
        await db.execute(select(Finding).where(Finding.project_id == proj.project_id, Finding.finding_id == fid))
    ).scalar_one_or_none()
    if finding is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Finding not found")

    await transition_finding(
        db,
        finding,
        to_status=body.to_status,
        actor_id=user.user_id,
        actor_role=role,
        rationale=body.rationale,
    )
    return finding


@router.get("/evidence/{eid}/render")
async def render_evidence(
    eid: str,
    idx: int = Query(default=0, ge=0),
    mode: str = Query(default="page", pattern="^(page|crop|bbox)$"),
    dpi: int = Query(default=140, ge=72, le=300),
    ctx: tuple[AsyncSession, Project, str, UserContext] = Depends(get_project_scope),
    vault: VaultService = Depends(get_vault),
) -> Response:
    """Render highlighted PNG or normalized PDF.js bbox JSON for finding {eid}."""
    db, proj, _role, _user = ctx
    try:
        fid = uuid.UUID(eid)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid finding id") from exc

    finding = (
        await db.execute(select(Finding).where(Finding.project_id == proj.project_id, Finding.finding_id == fid))
    ).scalar_one_or_none()
    if finding is None or idx >= len(finding.evidence_json or []):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evidence item not found")

    ev = finding.evidence_json[idx]
    doc_name = ev.get("document_name", "")
    page_no = ev.get("page")
    bbox = ev.get("bbox")
    doc = (
        await db.execute(select(Document).where(Document.project_id == proj.project_id, Document.doc_name == doc_name))
    ).scalar_one_or_none()

    if mode == "bbox":
        return Response(
            content=f'{{"document_id": "{doc.document_id if doc else ""}", "page": {page_no or 1}, "bbox": {list(bbox) if bbox else "null"}}}',
            media_type="application/json",
        )

    if doc is None or not doc.doc_name.lower().endswith(".pdf") or not page_no:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No renderable PDF page for this evidence")

    pdf_bytes = vault.decrypt_all(proj.project_id, proj.wrapped_dek, doc.source_file_uri)
    pdf = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        if page_no < 1 or page_no > pdf.page_count:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Page out of bounds")
        pg = pdf[page_no - 1]
        scale = dpi / 72.0
        pix = pg.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    finally:
        pdf.close()

    if bbox and len(bbox) == 4:
        draw = ImageDraw.Draw(img, "RGBA")
        x0, y0, x1, y1 = [v * scale for v in bbox]
        draw.rectangle([x0 - 4, y0 - 4, x1 + 4, y1 + 4], fill=(255, 214, 0, 75), outline=(200, 30, 30, 255), width=3)
        if mode == "crop":
            cx0 = max(0, int(x0 - 120))
            cy0 = max(0, int(y0 - 90))
            cx1 = min(img.width, int(x1 + 120))
            cy1 = min(img.height, int(y1 + 90))
            img = img.crop((cx0, cy0, cx1, cy1))

    out = io.BytesIO()
    img.save(out, format="PNG")
    return Response(content=out.getvalue(), media_type="image/png")
