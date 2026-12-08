"""Main Report cost summary & cross-document contamination token extractor."""

from __future__ import annotations

import re
from typing import Any, Optional

from ..core.nirikshak_bridge import ensure_nirikshak_on_path
from ..core.spatial import parse_all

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


_CHAPTER_LEN_RX = re.compile(r"(?:project\s*length|total\s*length|length\s*of\s*(?:the\s*)?(?:highway|road|corridor))\D{0,20}(\d+(?:\.\d+)?)\s*km", re.IGNORECASE)
_CHAPTER_SPEED_RX = re.compile(r"design\s*speed\D{0,20}(\d{2,3})\s*km/?h", re.IGNORECASE)
_CHAPTER_MSA_RX = re.compile(r"(?:design\s*traffic|cumulative\s*standard\s*axles?)\D{0,25}(\d+(?:\.\d+)?)\s*msa", re.IGNORECASE)
_CHAPTER_CBR_RX = re.compile(r"(?:subgrade\s*cbr|soaked\s*cbr|\bcbr\b)\D{0,15}(\d+(?:\.\d+)?)\s*%", re.IGNORECASE)

_PDF_STRUCT_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bLVUP\b", re.I), "LVUP"),
    (re.compile(r"\bSVUP\b", re.I), "SVUP"),
    (re.compile(r"\bVUP\b", re.I), "VUP"),
    (re.compile(r"\bPUP\b", re.I), "PUP"),
    (re.compile(r"\bFLY\s*OVER\b|\bFLYOVER\b", re.I), "FLYOVER"),
    (re.compile(r"\bR\.?O\.?B\.?\b", re.I), "ROB"),
    (re.compile(r"MAJOR\s*BRIDGE", re.I), "MAJOR_BRIDGE"),
    (re.compile(r"MINOR\s*BRIDGE", re.I), "MINOR_BRIDGE"),
]


def _find_block_bbox(page: Any, snippet: str) -> Optional[tuple[float, float, float, float]]:
    needle = snippet.lower()[:30].strip()
    for b in getattr(page, "blocks", []) or []:
        if needle and needle in str(b.get("text") or "").lower():
            bb = b.get("bbox")
            if isinstance(bb, (list, tuple)) and len(bb) == 4:
                return (float(bb[0]), float(bb[1]), float(bb[2]), float(bb[3]))
    return None


def extract_traffic_and_pavement_facts(ds: DocumentSet) -> dict[str, Any]:
    """Conservatively extract stated corridor length, speed, lane config, MSA, and CBR from Traffic/Pavement PDFs."""
    records: list[dict[str, Any]] = []
    unparsed_docs: list[dict[str, Any]] = []

    for doc in ds:
        low = doc.name.lower()
        if "traffic" not in low and "pavement" not in low:
            continue
        chapter_kind = "traffic_report" if "traffic" in low else "pavement_report"
        found_for_doc: list[dict[str, Any]] = []

        for pno in sorted(doc.pages):
            pg = doc.page(pno)
            txt = pg.text or ""
            for m in _CHAPTER_LEN_RX.finditer(txt):
                found_for_doc.append({
                    "doc_name": doc.name,
                    "doc_type": chapter_kind,
                    "page": pno,
                    "param": "length_km",
                    "value": float(m.group(1)),
                    "unit": "km",
                    "quote": m.group(0)[:200],
                    "bbox": _find_block_bbox(pg, m.group(0)),
                })
                break
            for m in _CHAPTER_SPEED_RX.finditer(txt):
                found_for_doc.append({
                    "doc_name": doc.name,
                    "doc_type": chapter_kind,
                    "page": pno,
                    "param": "design_speed_kmh",
                    "value": float(m.group(1)),
                    "unit": "km/h",
                    "quote": m.group(0)[:200],
                    "bbox": _find_block_bbox(pg, m.group(0)),
                })
                break
            if re.search(r"2[\s\-]*lane\s*to\s*4[\s\-]*lane|four[\s\-]*lan", txt, re.I):
                found_for_doc.append({
                    "doc_name": doc.name,
                    "doc_type": chapter_kind,
                    "page": pno,
                    "param": "lane_upgrade",
                    "value": "2_TO_4_LANE",
                    "unit": "config",
                    "quote": "2-lane to 4-lane",
                    "bbox": _find_block_bbox(pg, "4-lane"),
                })
            elif re.search(r"4[\s\-]*lane\s*to\s*6[\s\-]*lane|six[\s\-]*lan", txt, re.I):
                found_for_doc.append({
                    "doc_name": doc.name,
                    "doc_type": chapter_kind,
                    "page": pno,
                    "param": "lane_upgrade",
                    "value": "4_TO_6_LANE",
                    "unit": "config",
                    "quote": "4-lane to 6-lane",
                    "bbox": _find_block_bbox(pg, "6-lane"),
                })
            for m in _CHAPTER_MSA_RX.finditer(txt):
                found_for_doc.append({
                    "doc_name": doc.name,
                    "doc_type": chapter_kind,
                    "page": pno,
                    "param": "design_msa",
                    "value": float(m.group(1)),
                    "unit": "MSA",
                    "quote": m.group(0)[:200],
                    "bbox": _find_block_bbox(pg, m.group(0)),
                })
                break
            for m in _CHAPTER_CBR_RX.finditer(txt):
                found_for_doc.append({
                    "doc_name": doc.name,
                    "doc_type": chapter_kind,
                    "page": pno,
                    "param": "subgrade_cbr_pct",
                    "value": float(m.group(1)),
                    "unit": "%",
                    "quote": m.group(0)[:200],
                    "bbox": _find_block_bbox(pg, m.group(0)),
                })
                break

        if found_for_doc:
            records.extend(found_for_doc)
        elif doc.kind != "unreadable":
            unparsed_docs.append({"doc_name": doc.name, "doc_type": chapter_kind, "page_count": doc.page_count})

    return {"records": records, "unparsed_docs": unparsed_docs}


def extract_pdf_drawing_callouts(
    ds: DocumentSet,
    pdf_metas: Optional[dict[str, Any]] = None,
) -> list[dict[str, Any]]:
    """Extract lightweight vector chainage & structure callouts from PDF Plan&Profile / GAD / TCS drawings."""
    results: list[dict[str, Any]] = []
    metas = pdf_metas or {}
    for doc in ds:
        low = doc.name.lower()
        is_drawing = doc.kind == "drawing" or ("tcs" in low and "schedule" not in low)
        if not is_drawing or doc.kind == "unreadable":
            continue
        meta = metas.get(doc.doc_id)
        lazy = bool(getattr(meta, "large_drawing_lazy", False))
        callouts: list[dict[str, Any]] = []
        detected_chainages: set[int] = set()

        for pno in sorted(doc.pages):
            pg = doc.page(pno)
            blocks = getattr(pg, "blocks", []) or []
            if blocks:
                for b in blocks:
                    txt = str(b.get("text") or "").strip()
                    if not txt:
                        continue
                    chs = parse_all(txt)
                    hint = next((lbl for rx, lbl in _PDF_STRUCT_PATTERNS if rx.search(txt)), None)
                    for ch in chs:
                        detected_chainages.add(ch)
                    if chs or hint:
                        bb = b.get("bbox")
                        callouts.append({
                            "page": pno,
                            "text": txt[:160],
                            "chainage_m": chs[0] if chs else None,
                            "structure_hint": hint,
                            "bbox": tuple(bb) if isinstance(bb, (list, tuple)) and len(bb) == 4 else None,
                        })
            else:
                for line in (pg.text or "").splitlines():
                    chs = parse_all(line)
                    hint = next((lbl for rx, lbl in _PDF_STRUCT_PATTERNS if rx.search(line)), None)
                    for ch in chs:
                        detected_chainages.add(ch)
                    if (chs or hint) and len(callouts) < 200:
                        callouts.append({
                            "page": pno,
                            "text": line.strip()[:160],
                            "chainage_m": chs[0] if chs else None,
                            "structure_hint": hint,
                            "bbox": None,
                        })

        results.append({
            "filename": doc.name,
            "doc_id": doc.doc_id,
            "page_count": doc.page_count,
            "large_drawing_lazy": lazy,
            "detected_chainages_m": sorted(detected_chainages)[:200],
            "callouts": callouts[:200],
        })
    return results
