"""Project-configurable Document Completeness Matrix (Improvement 4 & Remediation)."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Iterable, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from ..db.models import CompletenessCheck, Document, Project


@dataclass(frozen=True)
class CompletenessTemplateItem:
    key: str
    display_name: str
    doc_types: tuple[str, ...]
    is_conditional: bool = False


_BASE_ITEMS: tuple[CompletenessTemplateItem, ...] = (
    CompletenessTemplateItem("schedule_a", "Schedule-A (Site of Project)", ("schedule_a",)),
    CompletenessTemplateItem("schedule_b", "Schedule-B (Development of Project)", ("schedule_b",)),
    CompletenessTemplateItem("schedule_c", "Schedule-C (Project Facilities)", ("schedule_c",)),
    CompletenessTemplateItem("schedule_d", "Schedule-D (Specifications & Standards)", ("schedule_d",)),
    CompletenessTemplateItem("boq", "Cost Estimate / BOQ Workbook", ("boq",)),
    CompletenessTemplateItem("alignment", "Alignment & Curve Design Reports", ("alignment",)),
    CompletenessTemplateItem("tcs_schedule", "Typical Cross Section (TCS) Schedule", ("tcs_schedule", "boq")),
    CompletenessTemplateItem("main_report", "Main DPR Report", ("main_report",), is_conditional=True),
    CompletenessTemplateItem("traffic_report", "Traffic Survey Report", ("traffic_report",), is_conditional=True),
    CompletenessTemplateItem("pavement_report", "Pavement Design Report", ("pavement_report",), is_conditional=True),
    CompletenessTemplateItem("plan_profile", "Plan & Profile / GAD Drawings", ("plan_profile", "road_furniture"), is_conditional=True),
)


def template_for_project(project_type: str, lane_upgrade: str) -> list[CompletenessTemplateItem]:
    items = list(_BASE_ITEMS)
    if project_type == "EPC":
        # EPC projects require explicit TCS drawing verification alongside schedules
        items.append(CompletenessTemplateItem("tcs_drawing", "TCS Engineering Drawings", ("tcs_drawing",)))
    if lane_upgrade == "GREENFIELD":
        items.append(CompletenessTemplateItem("kmz", "Corridor Alignment KMZ/KML", ("kmz",), is_conditional=True))
    return items


def classify_document_completeness(
    item: CompletenessTemplateItem,
    docs_sorted: list[Document],
    signals: dict[str, dict[str, Any]],
    *,
    default_unprocessed: bool = False,
) -> tuple[str, Optional[uuid.UUID], str]:
    """Classify a single completeness template requirement into one of the 6 canonical states."""
    matches = [d for d in docs_sorted if d.doc_type in item.doc_types]
    if not matches:
        return "Missing", None, f"No uploaded document matched {item.key}"

    doc = matches[0]
    matched_id = doc.document_id
    sig = signals.get(str(doc.document_id), {})

    if sig.get("processing_failed"):
        return "Processing failed", matched_id, sig.get("error", "Document processing raised an unexpected error")

    unreadable = sig.get("unreadable", False) or (doc.doc_name.lower().endswith(".pdf") and (doc.page_count or 0) == 0)
    if unreadable:
        return "Unreadable", matched_id, sig.get("error", "File failed magic-byte/page validation")

    if sig.get("uploaded_not_processed") or (default_unprocessed and str(doc.document_id) not in signals):
        return "Uploaded but not processed", matched_id, (
            f"Uploaded {doc.revision_number} ({doc.status}); awaiting audit pipeline execution"
        )

    fact_count = int(sig.get("fact_count", 0) or 0)
    ocr_conf = sig.get("mean_ocr_conf")
    partial_note = sig.get("not_verified_reason")
    if partial_note:
        return "Present but not verified", matched_id, str(partial_note)
    if ocr_conf is not None and ocr_conf < 0.80:
        return "Present but not verified", matched_id, (
            f"Mean OCR confidence {ocr_conf:.2f} below 0.80 verification threshold"
        )
    if fact_count <= 0 or doc.doc_type in ("kmz", "patsc_ppt"):
        return "Present but not verified", matched_id, (
            "Document readable, but 0 verified domain facts were extracted"
        )

    return "Found and successfully processed", matched_id, (
        f"Authoritative {doc.revision_number} ({doc.status}) processed with {fact_count} extracted fact(s)"
    )


async def evaluate_completeness(
    db: Optional[AsyncSession],
    project: Project,
    docs: Iterable[Document],
    audit_run_id: uuid.UUID,
    extracted_signals: Optional[dict[str, dict[str, Any]]] = None,
    *,
    persist: bool = True,
    default_unprocessed: bool = False,
) -> list[CompletenessCheck]:
    """Classify each template requirement across all 6 canonical completeness states."""
    signals = extracted_signals or {}
    docs_list = list(docs)
    # Prefer authoritative documents first
    docs_sorted = sorted(docs_list, key=lambda d: (d.is_authoritative, d.revision_seq), reverse=True)
    checks: list[CompletenessCheck] = []
    now = datetime.now(timezone.utc)

    for item in template_for_project(project.project_type, project.lane_upgrade):
        state, matched_id, reason = classify_document_completeness(
            item,
            docs_sorted,
            signals,
            default_unprocessed=default_unprocessed,
        )
        chk = CompletenessCheck(
            check_id=uuid.uuid4(),
            project_id=project.project_id,
            audit_run_id=audit_run_id,
            required_item_key=item.key,
            display_name=item.display_name,
            is_conditional=item.is_conditional,
            state=state,
            matched_document_id=matched_id,
            reason=reason,
            checked_at=now,
        )
        if persist and db is not None:
            db.add(chk)
        checks.append(chk)

    if persist and db is not None:
        await db.flush()
    return checks
