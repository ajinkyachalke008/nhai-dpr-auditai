"""Schedule extractor wrapping nirikshak.extract.bundle with page discovery & side/direction."""

from __future__ import annotations

import re
from typing import Any

from ..core.nirikshak_bridge import ensure_nirikshak_on_path
from ..core.spatial import normalise_direction, normalise_side

ensure_nirikshak_on_path()
from nirikshak.extract.bundle import BundleFacts, build_facts  # noqa: E402
from nirikshak.ingest.loader import DocumentSet  # noqa: E402


def find_section_page(ds: DocumentSet, doc_needle: str, pattern: str, default: int = 1) -> int:
    doc = ds.by_name(doc_needle)
    if not doc:
        return default
    rx = re.compile(pattern, re.IGNORECASE)
    for pno in sorted(doc.pages):
        if rx.search(doc.page(pno).text):
            return pno
    return default


def extract_schedule_bundle_facts(ds: DocumentSet, sheets: dict[str, Any]) -> dict[str, Any]:
    """Run deterministic nirikshak fact extraction plus side/direction enrichment & dynamic pages."""
    facts: BundleFacts = build_facts(ds, sheets)
    raw_structures: list[dict[str, Any]] = []
    for st in facts.structures_existing + facts.structures_design:
        remark_and_quote = f"{st.remark} {(st.source.quote if st.source else '') or ''}"
        raw_structures.append({
            "structure_type": st.kind,
            "chainage_m": st.chainage,
            "chainage_basis": st.basis,
            "side": normalise_side(remark_and_quote),
            "direction": normalise_direction(remark_and_quote),
            "engineering_details": {
                "span_arr": st.span_arr,
                "spans": st.spans,
                "span_m": st.span_m,
                "total_len_m": st.total_len_m,
                "stated_len_m": st.stated_len_m,
                "width_m": st.width_m,
                "clearance_m": st.clearance_m,
                "remark": st.remark,
            },
            "source": st.source.to_dict() if st.source else None,
        })

    return {
        "facts": facts,
        "raw_structures": raw_structures,
        "appendix_a4_page": find_section_page(ds, "Schedule A", r"Appendix\s*A-IV|Corresponding to Existing Chainage", 1),
        "clearance_spec_page": find_section_page(ds, "Schedule B", r"2\.6\.2|Type of Underpass|vertical and horizontal clearance", 1),
    }
