"""Document registry: safe ZIP/file upload validation, revision parsing, and Vault encryption."""

from __future__ import annotations

import hashlib
import io
import mimetypes
import os
import re
import uuid
import zipfile
from datetime import date, datetime
from typing import Iterable, Optional

import pymupdf
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import Settings, get_settings
from ..core.nirikshak_bridge import ensure_nirikshak_on_path
from ..db.models import Document, DocumentRevision, Project
from ..security import VaultService, record_audit_event

ensure_nirikshak_on_path()
from nirikshak.ingest.loader import _safe_join  # noqa: E402

_ALLOWED_EXTS = (".pdf", ".xlsx", ".xlsm", ".pptx", ".kmz", ".dxf")

_DOC_TYPE_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\.kmz$", re.I), "kmz"),
    (re.compile(r"\.dxf$", re.I), "dxf"),
    (re.compile(r"schedule[\s\-_]+a(?![A-Za-z0-9])", re.I), "schedule_a"),
    (re.compile(r"schedule[\s\-_]+b(?![A-Za-z0-9])", re.I), "schedule_b"),
    (re.compile(r"schedule[\s\-_]+c(?![A-Za-z0-9])", re.I), "schedule_c"),
    (re.compile(r"schedule[\s\-_]+d(?![A-Za-z0-9])", re.I), "schedule_d"),
    (re.compile(r"tcs[\s\-_]*schedule", re.I), "tcs_schedule"),
    (re.compile(r"(?<![A-Za-z0-9])tcs(?![A-Za-z0-9])", re.I), "tcs_drawing"),
    (re.compile(r"cost[\s\-_]*estimate|recap|boq|abstract", re.I), "boq"),
    (re.compile(r"curve[\s\-_]*report|alignment|hcr|vcr", re.I), "alignment"),
    (re.compile(r"main[\s\-_]*report", re.I), "main_report"),
    (re.compile(r"traffic", re.I), "traffic_report"),
    (re.compile(r"pavement", re.I), "pavement_report"),
    (re.compile(r"plan[\s\-_]*(&|and)?[\s\-_]*profile", re.I), "plan_profile"),
    (re.compile(r"furniture|(?<![A-Za-z0-9])gad(?![A-Za-z0-9])", re.I), "road_furniture"),
    (re.compile(r"patsc|\.pptx$", re.I), "patsc_ppt"),
]

_REV_RX = re.compile(r"(?:^|[\s\-_(])R(\d{1,3})(?:$|[\s\-_).])", re.IGNORECASE)
_DATE_RX = re.compile(r"(\d{2})[.\-/](\d{2})[.\-/](\d{4})")


def classify_doc_type(filename: str) -> str:
    for rx, dtype in _DOC_TYPE_PATTERNS:
        if rx.search(filename):
            return dtype
    if filename.lower().endswith((".xlsx", ".xlsm")):
        return "boq"
    return "other"


def parse_revision_and_date(filename: str, text_head: str = "") -> tuple[str, int, Optional[date]]:
    """Extract revision label (e.g. R4), integer sequence, and issue date."""
    combined = f"{filename} {text_head[:1000]}"
    rev_num = "R0"
    rev_seq = 0
    m = _REV_RX.search(filename) or _REV_RX.search(text_head[:1000])
    if m:
        rev_seq = int(m.group(1))
        rev_num = f"R{rev_seq}"

    parsed_date: Optional[date] = None
    dm = _DATE_RX.search(combined)
    if dm:
        day, mon, yr = int(dm.group(1)), int(dm.group(2)), int(dm.group(3))
        try:
            parsed_date = datetime(yr, mon, day).date()
        except ValueError:
            parsed_date = None
    return rev_num, rev_seq, parsed_date


def _check_magic_and_pages(filename: str, data: bytes) -> tuple[bool, Optional[int], str]:
    low = filename.lower()
    if low.endswith(".pdf"):
        if not data.lstrip().startswith(b"%PDF-"):
            return False, 0, "Invalid PDF magic header"
        try:
            pdf = pymupdf.open(stream=data, filetype="pdf")
            n = pdf.page_count
            pdf.close()
            if n <= 0:
                return False, 0, "PDF has zero pages"
            return True, n, "ok"
        except Exception as exc:
            return False, 0, f"Unreadable PDF: {exc}"
    if low.endswith((".xlsx", ".xlsm", ".pptx", ".kmz")):
        if not data.startswith(b"PK"):
            return False, None, "Invalid ZIP-container Office/KMZ header"
        return True, None, "ok"
    return True, None, "ok"


def _expand_uploads(
    files: Iterable[tuple[str, bytes]],
    settings: Settings,
) -> list[tuple[str, bytes]]:
    expanded: list[tuple[str, bytes]] = []
    for raw_name, data in files:
        name = os.path.basename((raw_name or "").strip())
        if not name:
            continue
        low = name.lower()
        if low.endswith(".zip"):
            if len(data) > settings.max_zip_compressed_bytes:
                raise ValueError(f"ZIP {name} exceeds {settings.max_zip_compressed_bytes} bytes limit")
            try:
                zf = zipfile.ZipFile(io.BytesIO(data))
            except zipfile.BadZipFile as exc:
                raise ValueError(f"Invalid ZIP archive: {name}") from exc
            with zf:
                total_uncomp = 0
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    safe_dest = _safe_join("/vault_stage", info.filename)
                    if safe_dest is None:
                        raise ValueError(f"Unsafe path in ZIP archive: {info.filename}")
                    total_uncomp += info.file_size
                    if total_uncomp > settings.max_zip_uncompressed_bytes:
                        raise ValueError(f"ZIP {name} exceeds uncompressed limit")
                    if len(data) > 0 and (total_uncomp / max(len(data), 1)) > settings.max_zip_ratio and total_uncomp > 10 * 1024 * 1024:
                        raise ValueError(f"ZIP {name} exceeds compression ratio guard ({settings.max_zip_ratio}:1)")
                    inner_name = os.path.basename(info.filename)
                    if not inner_name.lower().endswith(_ALLOWED_EXTS):
                        continue
                    blob = zf.read(info)
                    if len(blob) > settings.max_single_file_bytes:
                        raise ValueError(f"Member {inner_name} exceeds single-file limit")
                    expanded.append((inner_name, blob))
                    if len(expanded) > settings.max_file_count:
                        raise ValueError(f"Exceeded max file count ({settings.max_file_count})")
        elif low.endswith(_ALLOWED_EXTS):
            if len(data) > settings.max_single_file_bytes:
                raise ValueError(f"File {name} exceeds single-file limit")
            expanded.append((name, data))
            if len(expanded) > settings.max_file_count:
                raise ValueError(f"Exceeded max file count ({settings.max_file_count})")
    if not expanded:
        raise ValueError("No supported DPR files (.pdf, .xlsx, .xlsm, .pptx, .kmz, .dxf) found")
    return expanded


async def stage_and_register_upload(
    db: AsyncSession,
    project: Project,
    actor_id: uuid.UUID,
    files: Iterable[tuple[str, bytes]],
    *,
    status: str = "submitted",
    road_section: Optional[str] = None,
    package_name: Optional[str] = None,
    vault: Optional[VaultService] = None,
    settings: Optional[Settings] = None,
) -> list[Document]:
    cfg = settings or get_settings()
    vsvc = vault or VaultService(vault_root=cfg.vault_root, kek=cfg.kek_bytes())
    items = _expand_uploads(files, cfg)
    registered: list[Document] = []

    for filename, data in items:
        doc_id = uuid.uuid4()
        sha = hashlib.sha256(data).hexdigest()
        ok, page_count, _msg = _check_magic_and_pages(filename, data)
        text_head = ""
        if ok and filename.lower().endswith(".pdf"):
            try:
                pdf = pymupdf.open(stream=data, filetype="pdf")
                text_head = pdf[0].get_text("text") if pdf.page_count else ""
                pdf.close()
            except Exception:
                text_head = ""
        rev_num, rev_seq, issue_dt = parse_revision_and_date(filename, text_head)
        dtype = classify_doc_type(filename)
        uri = vsvc.encrypt_blob(project.project_id, project.wrapped_dek, doc_id, data)
        mime = mimetypes.guess_type(filename)[0] or "application/octet-stream"

        doc = Document(
            document_id=doc_id,
            project_id=project.project_id,
            doc_name=filename,
            doc_type=dtype,
            revision_number=rev_num,
            revision_seq=rev_seq,
            issue_date=issue_dt,
            status=status,
            road_section=road_section,
            package_name=package_name,
            source_file_uri=uri,
            sha256=sha,
            mime_type=mime,
            byte_size=len(data),
            page_count=page_count if ok else 0,
            is_authoritative=False,
            page_refs=[],
        )
        db.add(doc)
        await db.flush()

        db.add(DocumentRevision(
            document_id=doc.document_id,
            project_id=project.project_id,
            revision_number=rev_num,
            revision_seq=rev_seq,
            issue_date=issue_dt,
            status=status,
            authority_reason="uploaded",
            recorded_by=actor_id,
        ))
        await record_audit_event(
            db,
            project_id=project.project_id,
            actor_id=actor_id,
            action="DOCUMENT_UPLOADED",
            resource_type="document",
            resource_id=str(doc.document_id),
            details={"doc_name": filename, "doc_type": dtype, "sha256": sha, "revision": rev_num},
        )
        registered.append(doc)

    return registered
