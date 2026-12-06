"""Main Report cost summary & cross-document contamination token extractor."""

from __future__ import annotations

import re
from typing import Any, Optional

from ..core.nirikshak_bridge import ensure_nirikshak_on_path

ensure_nirikshak_on_path()
from nirikshak.ingest.loader import DocumentSet  # noqa: E402

_COST_RX = re.compile(
    r"(?:Total\s*Civil\s*Cost|Total\s*\(A\)|Project\s*Cost)\D{0,25}([\d,]+(?:\.\d+)?)\s*(Cr|Crore|Lakhs?|Rs)?",
    re.IGNORECASE,
)

_FOREIGN_CORRIDOR_TOKENS = (
    "Capital Region Ring Road",
    "Bijni to Mandi",
    "Odisha",
    "NH-20",
)


def extract_report_cost_and_contamination(
    ds: DocumentSet,
    *,
    expected_lane_upgrade: str = "2_TO_4_LANE",
    project_code: str = "NH-753B",
    aux_texts: Optional[list[tuple[str, str]]] = None,
) -> dict[str, Any]:
    """Extract Main Report stated cost (for ENG-A-XDOC-COST-001) and stale tokens (ENG-A-CONTAM-001)."""
    report_cost_inr: Optional[float] = None
    report_cost_ref: Optional[dict[str, Any]] = None

    main_doc = ds.by_name("Main Report")
    if main_doc:
        for pno in sorted(main_doc.pages):
            txt = main_doc.page(pno).text
            for m in _COST_RX.finditer(txt):
                raw_num = m.group(1).replace(",", "")
                try:
                    val = float(raw_num)
                except ValueError:
                    continue
                unit = (m.group(2) or "").lower()
                if "cr" in unit:
                    val = round(val * 1e7, 2)
                elif "lakh" in unit:
                    val = round(val * 1e5, 2)
                if val > 1e6:
                    report_cost_inr = val
                    report_cost_ref = {
                        "doc_id": main_doc.doc_id,
                        "doc_name": main_doc.name,
                        "page": pno,
                        "quote": m.group(0)[:250],
                    }
                    break
            if report_cost_inr is not None:
                break

    contamination_hits: list[dict[str, Any]] = []
    sources: list[tuple[str, str, int | None]] = []
    for doc in ds:
        for pno in sorted(doc.pages):
            sources.append((doc.name, doc.page(pno).text, pno))
    for name, txt in aux_texts or []:
        sources.append((name, txt, None))

    for src_name, txt, pno in sources:
        for tok in _FOREIGN_CORRIDOR_TOKENS:
            if tok.lower() in txt.lower() and tok.lower() not in project_code.lower():
                contamination_hits.append({
                    "source": src_name,
                    "page": pno,
                    "token": tok,
                    "reason": "foreign_corridor_or_template_token",
                })
        if expected_lane_upgrade == "2_TO_4_LANE" and re.search(r"4-lane\s*to\s*6-lane|six[\s\-]laning", txt, re.I):
            contamination_hits.append({
                "source": src_name,
                "page": pno,
                "token": "4-lane to 6-lane",
                "reason": "lane_upgrade_contradiction",
            })

    return {
        "report_cost_inr": report_cost_inr,
        "report_cost_ref": report_cost_ref,
        "contamination_hits": contamination_hits,
    }
