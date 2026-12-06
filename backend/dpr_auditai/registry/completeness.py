"""Project-configurable Document Completeness Matrix (Improvement 4)."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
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


async def evaluate_completeness(
    db: AsyncSession,
    project: Project,
    docs: Iterable[Document],
    audit_run_id: uuid.UUID,
    extracted_signals: Optional[dict[str, dict[str, Any]]] = None,
) -> list[CompletenessCheck]:
    """Classify each template requirement as Found | Not verified | Missing | Unreadable."""
    signals = extracted_signals or {}
    docs_list = list(docs)
    # Prefer authoritative documents first
    docs_sorted = sorted(docs_list, key=lambda d: (d.is_authoritative, d.revision_seq), reverse=True)
    checks: list[CompletenessCheck] = []

    for item in template_for_project(project.project_type, project.lane_upgrade):
        matches = [d for d in docs_sorted if d.doc_type in item.doc_types]
        if not matches:
            state = "Missing"
            reason = f"No uploaded document matched {item.key}"
            matched_id = None
        else:
            doc = matches[0]
            matched_id = doc.document_id
            sig = signals.get(str(doc.document_id), {})
            unreadable = sig.get("unreadable", False) or (doc.doc_name.lower().endswith(".pdf") and (doc.page_count or 0) == 0)
            if unreadable:
                state = "Unreadable"
                reason = sig.get("error", "File failed magic-byte/page validation")
            else:
                fact_count = sig.get("fact_count", 1)
                ocr_conf = sig.get("mean_ocr_conf")
                partial_note = sig.get("not_verified_reason")
                if partial_note:
                    state = "Not verified"
                    reason = partial_note
                elif ocr_conf is not None and ocr_conf < 0.80:
                    state = "Not verified"
                    reason = f"Mean OCR confidence {ocr_conf:.2f} below 0.80 verification threshold"
                elif fact_count == 0 or doc.doc_type in ("kmz", "patsc_ppt"):
                    state = "Not verified"
                    reason = "Document readable but no verified domain tables extracted"
                else:
                    state = "Found"
                    reason = f"Authoritative {doc.revision_number} ({doc.status}) indexed with {fact_count} extracted items"

        chk = CompletenessCheck(
            project_id=project.project_id,
            audit_run_id=audit_run_id,
            required_item_key=item.key,
            display_name=item.display_name,
            is_conditional=item.is_conditional,
            state=state,
            matched_document_id=matched_id,
            reason=reason,
        )
        db.add(chk)
        checks.append(chk)

    await db.flush()
    return checks
