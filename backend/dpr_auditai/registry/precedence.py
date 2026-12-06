"""Document authority precedence resolver (Improvement 1)."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.models import Document, DocumentRevision
from ..security import record_audit_event

STATUS_RANK = {
    "approved": 3,
    "submitted": 2,
    "draft": 1,
    "superseded": 0,
}


def _authority_sort_key(doc: Document) -> tuple:
    return (
        STATUS_RANK.get(doc.status, 0),
        doc.issue_date or date.min,
        doc.revision_seq,
        doc.created_at or datetime.min.replace(tzinfo=timezone.utc),
    )


async def resolve_authority_precedence(
    db: AsyncSession,
    project_id: uuid.UUID,
    actor_id: Optional[uuid.UUID] = None,
) -> list[Document]:
    """Group documents by (doc_type, road_section, package_name) and mark one authoritative per group."""
    res = await db.execute(select(Document).where(Document.project_id == project_id))
    docs = list(res.scalars().all())

    groups: dict[tuple[str, str, str], list[Document]] = {}
    for d in docs:
        key = (d.doc_type, d.road_section or "", d.package_name or "")
        groups.setdefault(key, []).append(d)

    for _key, members in groups.items():
        # If an officer explicitly pinned one document as authoritative & approved/submitted, preserve if unique
        ranked = sorted(members, key=_authority_sort_key, reverse=True)
        winner = ranked[0]
        for d in ranked:
            is_win = d.document_id == winner.document_id
            d.is_authoritative = is_win
            if not is_win:
                d.supersedes_document_id = None
                if d.status == "superseded" or STATUS_RANK.get(d.status, 0) < STATUS_RANK.get(winner.status, 0) or d.revision_seq < winner.revision_seq:
                    winner.supersedes_document_id = d.document_id
        db.add(DocumentRevision(
            document_id=winner.document_id,
            project_id=project_id,
            revision_number=winner.revision_number,
            revision_seq=winner.revision_seq,
            issue_date=winner.issue_date,
            status=winner.status,
            authority_reason=f"precedence_winner:status={winner.status},rev={winner.revision_seq}",
            recorded_by=actor_id,
        ))
    await db.flush()
    return docs


async def override_document_authority(
    db: AsyncSession,
    project_id: uuid.UUID,
    doc: Document,
    *,
    status: str,
    is_authoritative: bool,
    reason: str,
    actor_id: uuid.UUID,
) -> Document:
    if is_authoritative:
        res = await db.execute(
            select(Document).where(
                Document.project_id == project_id,
                Document.doc_type == doc.doc_type,
                Document.document_id != doc.document_id,
            )
        )
        for peer in res.scalars().all():
            if (peer.road_section or "") == (doc.road_section or "") and (peer.package_name or "") == (doc.package_name or ""):
                peer.is_authoritative = False
    doc.status = status
    doc.is_authoritative = is_authoritative
    db.add(DocumentRevision(
        document_id=doc.document_id,
        project_id=project_id,
        revision_number=doc.revision_number,
        revision_seq=doc.revision_seq,
        issue_date=doc.issue_date,
        status=status,
        authority_reason=f"officer_override:{reason}",
        recorded_by=actor_id,
    ))
    await record_audit_event(
        db,
        project_id=project_id,
        actor_id=actor_id,
        action="DOCUMENT_AUTHORITY_OVERRIDDEN",
        resource_type="document",
        resource_id=str(doc.document_id),
        details={"status": status, "is_authoritative": is_authoritative, "reason": reason},
    )
    await db.flush()
    return doc
