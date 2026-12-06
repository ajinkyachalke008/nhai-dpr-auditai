"""Document upload, listing, HTTP 206 byte-range streaming, and authority override routes."""

from __future__ import annotations

import re
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Response, UploadFile, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...config import Settings
from ...core.schemas import AuthorityOverrideRequest, DocumentRead
from ...db.models import Document, Project
from ...registry.document_registry import stage_and_register_upload
from ...registry.precedence import override_document_authority, resolve_authority_precedence
from ...security import UserContext, VaultService, require_role
from ..deps import get_app_settings, get_project_scope, get_vault

router = APIRouter(prefix="/projects/{pid}/documents", tags=["documents"])

_RANGE_RX = re.compile(r"bytes=(\d+)-(\d*)")


@router.get("", response_model=list[DocumentRead])
async def list_documents(
    ctx: tuple[AsyncSession, Project, str, UserContext] = Depends(get_project_scope),
) -> list[Document]:
    db, proj, _role, _user = ctx
    res = await db.execute(
        select(Document).where(Document.project_id == proj.project_id).order_by(desc(Document.created_at))
    )
    return list(res.scalars().all())


@router.post("/upload", response_model=list[DocumentRead], status_code=status.HTTP_201_CREATED)
async def upload_documents(
    files: list[UploadFile] = File(...),
    doc_status: str = Form("submitted"),
    road_section: Optional[str] = Form(None),
    package_name: Optional[str] = Form(None),
    ctx: tuple[AsyncSession, Project, str, UserContext] = Depends(get_project_scope),
    vault: VaultService = Depends(get_vault),
    settings: Settings = Depends(get_app_settings),
) -> list[Document]:
    db, proj, role, user = ctx
    require_role(role, ("reviewer", "reviewing_officer", "admin"))
    payloads = [(uf.filename or "upload.bin", await uf.read()) for uf in files]
    try:
        docs = await stage_and_register_upload(
            db,
            proj,
            user.user_id,
            payloads,
            status=doc_status,
            road_section=road_section,
            package_name=package_name,
            vault=vault,
            settings=settings,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    await resolve_authority_precedence(db, proj.project_id, actor_id=user.user_id)
    return docs


@router.get("/{did}/file")
async def stream_document_file(
    did: uuid.UUID,
    range_header: Optional[str] = Header(default=None, alias="Range"),
    ctx: tuple[AsyncSession, Project, str, UserContext] = Depends(get_project_scope),
    vault: VaultService = Depends(get_vault),
) -> Response:
    db, proj, _role, _user = ctx
    doc = (
        await db.execute(select(Document).where(Document.project_id == proj.project_id, Document.document_id == did))
    ).scalar_one_or_none()
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    total_size = vault.plaintext_size(doc.source_file_uri)
    base_headers = {
        "Accept-Ranges": "bytes",
        "Content-Disposition": f'inline; filename="{doc.doc_name}"',
    }

    if range_header:
        m = _RANGE_RX.match(range_header.strip())
        if not m:
            raise HTTPException(status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE, detail="Malformed Range header")
        start = int(m.group(1))
        end = int(m.group(2)) if m.group(2) else min(total_size - 1, start + 1024 * 1024 - 1)
        if start >= total_size or end < start or end >= total_size:
            raise HTTPException(status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE, detail="Byte range out of bounds")
        chunk = vault.stream_range(proj.project_id, proj.wrapped_dek, doc.source_file_uri, start, end)
        headers = {
            **base_headers,
            "Content-Range": f"bytes {start}-{end}/{total_size}",
            "Content-Length": str(len(chunk)),
        }
        return Response(content=chunk, status_code=status.HTTP_206_PARTIAL_CONTENT, media_type=doc.mime_type, headers=headers)

    data = vault.decrypt_all(proj.project_id, proj.wrapped_dek, doc.source_file_uri)
    return Response(content=data, status_code=status.HTTP_200_OK, media_type=doc.mime_type, headers=base_headers)


@router.patch("/{did}/authority", response_model=DocumentRead)
async def patch_document_authority(
    did: uuid.UUID,
    body: AuthorityOverrideRequest,
    ctx: tuple[AsyncSession, Project, str, UserContext] = Depends(get_project_scope),
) -> Document:
    db, proj, role, user = ctx
    require_role(role, ("reviewing_officer", "admin"))
    doc = (
        await db.execute(select(Document).where(Document.project_id == proj.project_id, Document.document_id == did))
    ).scalar_one_or_none()
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return await override_document_authority(
        db,
        proj.project_id,
        doc,
        status=body.status,
        is_authoritative=body.is_authoritative,
        reason=body.reason,
        actor_id=user.user_id,
    )
