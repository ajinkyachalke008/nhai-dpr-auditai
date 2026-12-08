"""Findings query, Finding Lifecycle transitions, and Evidence PNG/bbox render routes."""

from __future__ import annotations

import io
import uuid
from typing import Any, Literal, Optional

import openpyxl
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.schemas import FindingRead, FindingTransitionRequest, FindingUpdateRequest
from ...db.models import Document, Finding, Project
from ...intel.router import extract_dxf_conditional
from ...lifecycle.state_machine import edit_finding_observation, transition_finding
from ...security import UserContext, VaultService
from ...verifier.render import render_pdf_evidence_png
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


@router.patch("/findings/{fid}", response_model=FindingRead)
async def patch_finding_observation(
    fid: uuid.UUID,
    body: FindingUpdateRequest,
    ctx: tuple[AsyncSession, Project, str, UserContext] = Depends(get_project_scope),
) -> Finding:
    """Allow reviewing officers to refine observation wording while keeping evidence_json and audit history intact."""
    db, proj, role, user = ctx
    finding = (
        await db.execute(select(Finding).where(Finding.project_id == proj.project_id, Finding.finding_id == fid))
    ).scalar_one_or_none()
    if finding is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Finding not found")

    return await edit_finding_observation(
        db,
        finding,
        actor_id=user.user_id,
        actor_role=role,
        rationale=body.rationale,
        title=body.title,
        finding_text=body.finding_text,
        severity=body.severity,
        suggested_action=body.suggested_action,
    )


@router.get("/evidence/{eid}/render")
async def render_evidence(
    eid: str,
    idx: int = Query(default=0, ge=0),
    mode: Literal["page", "crop", "bbox"] = Query(default="page"),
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
    render_mode: Literal["page", "crop"] = "crop" if mode == "crop" else "page"
    try:
        png_bytes = render_pdf_evidence_png(
            pdf_bytes,
            int(page_no),
            bbox=bbox,
            mode=render_mode,
            dpi=dpi,
        )
    except IndexError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Page out of bounds") from exc

    return Response(content=png_bytes, media_type="image/png")


def _extract_xlsx_window(
    data: bytes,
    target_sheet: Optional[str],
    target_row: Optional[int],
) -> dict[str, Any]:
    wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    try:
        available_sheets = [s.strip() for s in wb.sheetnames]
        raw_sheet = wb.sheetnames[0] if wb.sheetnames else None
        if target_sheet:
            ts_low = target_sheet.strip().lower()
            for raw_name in wb.sheetnames:
                if raw_name.strip().lower() == ts_low:
                    raw_sheet = raw_name
                    break
        if raw_sheet is None:
            return {"sheet_name": target_sheet or "", "available_sheets": [], "rows": []}

        ws = wb[raw_sheet]
        row_anchor = max(1, int(target_row or 1))
        win_start = max(1, row_anchor - 8)
        win_end = row_anchor + 15
        rows: list[dict[str, Any]] = []
        for r_idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
            if r_idx > win_end and r_idx > 3:
                break
            include_header = r_idx <= 3 and win_start > 3
            if include_header or (win_start <= r_idx <= win_end):
                cells = [("" if v is None else str(v)) for v in row[:14]]
                while cells and cells[-1].strip() == "":
                    cells.pop()
                if cells or r_idx == row_anchor:
                    rows.append({"row_num": r_idx, "cells": cells, "is_header": include_header})
        return {
            "sheet_name": raw_sheet.strip(),
            "available_sheets": available_sheets,
            "rows": rows,
        }
    finally:
        wb.close()


@router.get("/evidence/{eid}/inspect")
async def inspect_evidence(
    eid: str,
    idx: int = Query(default=0, ge=0),
    ctx: tuple[AsyncSession, Project, str, UserContext] = Depends(get_project_scope),
    vault: VaultService = Depends(get_vault),
) -> dict[str, Any]:
    """Return structured XLSX table snippet, DXF vector payload, or metadata for inspecting evidence item {idx}."""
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
    doc_name = str(ev.get("document_name") or "")
    doc = (
        await db.execute(select(Document).where(Document.project_id == proj.project_id, Document.doc_name == doc_name))
    ).scalar_one_or_none()
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source document not found in project")

    low = doc.doc_name.lower()
    raw_bytes = vault.decrypt_all(proj.project_id, proj.wrapped_dek, doc.source_file_uri)

    if low.endswith((".xlsx", ".xlsm")):
        snippet = _extract_xlsx_window(raw_bytes, ev.get("sheet_name"), ev.get("row"))
        return {
            "kind": "xlsx",
            "document_id": str(doc.document_id),
            "document_name": doc.doc_name,
            "sheet_name": snippet["sheet_name"],
            "available_sheets": snippet["available_sheets"],
            "target_row": ev.get("row"),
            "target_ref": ev.get("table_or_element_ref"),
            "rows": snippet["rows"],
        }

    if low.endswith(".dxf"):
        drawing = extract_dxf_conditional(doc.doc_name, raw_bytes)
        return {
            "kind": "dxf",
            "document_id": str(doc.document_id),
            "document_name": doc.doc_name,
            "target_chainage_m": finding.chainage_m,
            "target_ref": ev.get("table_or_element_ref"),
            "target_value": str(ev.get("value", "")),
            "drawing": drawing,
        }

    return {
        "kind": "pdf" if low.endswith(".pdf") else "other",
        "document_id": str(doc.document_id),
        "document_name": doc.doc_name,
        "page": ev.get("page"),
        "target_ref": ev.get("table_or_element_ref"),
        "quote": ev.get("quote"),
    }
