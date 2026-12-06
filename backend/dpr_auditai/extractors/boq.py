"""BOQ and Cost Estimate extractor supporting 74-sheet HAM/EPC workbooks & 3-way audit data."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Optional

from ..core.nirikshak_bridge import ensure_nirikshak_on_path

ensure_nirikshak_on_path()


@dataclass
class BoqAuditPayload:
    recap_sheet: str = ""
    sub_estimates: list[tuple[str, float]] = field(default_factory=list)
    stated_total_civil: Optional[float] = None
    labour_cess: Optional[float] = None
    utility_shifting: Optional[float] = None
    total_a: Optional[float] = None
    gst: Optional[float] = None
    line_items: list[dict[str, Any]] = field(default_factory=list)
    duplicate_sheet_pairs: list[tuple[str, str]] = field(default_factory=list)


def _to_float(val: Any) -> Optional[float]:
    if isinstance(val, (int, float)):
        return float(val)
    if val is None:
        return None
    s = str(val).strip().replace(",", "")
    if not s or s.startswith("#"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _select_recap_sheet(sheets: dict[str, Any], project_type: str) -> Optional[str]:
    want = project_type.lower()
    for k in sheets:
        sname = k.split("::")[-1].strip().lower()
        if "recap" in sname and want in sname:
            return k
    for k in sheets:
        sname = k.split("::")[-1].strip().lower()
        if "recap" in sname:
            return k
    return None


def extract_boq_payload(sheets: dict[str, Any], project_type: str = "HAM") -> BoqAuditPayload:
    payload = BoqAuditPayload()
    sheet_key = _select_recap_sheet(sheets, project_type)
    if sheet_key:
        rows = sheets[sheet_key]
        payload.recap_sheet = sheet_key.split("::")[-1].strip()
        # Detect active amount column (prefer current amount over 'Old Amount' / 'Diff')
        amount_col: Optional[int] = None
        for r in rows[:10]:
            cells = [str(c).strip().lower() for c in r]
            for j, c in enumerate(cells):
                if ("amount" in c or "cost" in c or "rs" in c) and "old" not in c and "diff" not in c:
                    amount_col = j
                    break
            if amount_col is not None:
                break
        if amount_col is None:
            amount_col = 2

        for r in rows:
            if not r:
                continue
            c0 = str(r[0]).strip() if len(r) > 0 else ""
            c1 = str(r[1]).strip() if len(r) > 1 else ""
            # Locate description text across early columns in wide 18-col recaps
            desc = c1 or c0
            if len(r) > 2 and (not desc or desc.isdigit()):
                for c in r[1:4]:
                    sc = str(c).strip()
                    if sc and not sc.replace(".", "").isdigit():
                        desc = sc
                        break
            label = f"{c0} {desc}".strip().lower()

            amt = _to_float(r[amount_col] if amount_col < len(r) else None)
            if amt is None:
                for c in reversed(r[2:]):
                    v = _to_float(c)
                    if v is not None:
                        amt = v
                        break
            if amt is None or amt <= 0:
                continue

            if (c0.isdigit() or re.match(r"^\d+\.?$", c0)) and ("sub" in label or "estimate" in label or "highway" in label or "structure" in label):
                payload.sub_estimates.append((desc, amt))
                continue

            if c0.lower().startswith("(a)") or ("total civil cost" in label and "incl" in label):
                if payload.total_a is None:
                    payload.total_a = amt
            elif "labour cess" in label:
                if payload.labour_cess is None:
                    payload.labour_cess = amt
            elif "utility shifting" in label and "incl" not in label:
                if payload.utility_shifting is None:
                    payload.utility_shifting = amt
            elif "gst" in label:
                if payload.gst is None:
                    payload.gst = amt
            elif "total civil cost" in label and "incl" not in label:
                if payload.stated_total_civil is None:
                    payload.stated_total_civil = amt

    # Scan Abstract / Measurement sheets for Qty * Rate != Amount & duplicate sheet names
    by_base_name: dict[str, list[str]] = {}
    for k, rows in sheets.items():
        sname = k.split("::")[-1].strip()
        norm_base = re.sub(r"\s*\(\d+\)\s*$", "", sname).strip().lower()
        by_base_name.setdefault(norm_base, []).append(sname)

        low = sname.lower()
        if not any(tok in low for tok in ("abs", "mes", "boq")):
            continue
        hdr_idx = None
        colmap: dict[str, int] = {}
        for i, row in enumerate(rows[:10]):
            cells = [str(c).strip().lower() for c in row]
            if any("qty" in c or "quantity" in c for c in cells) and any("rate" in c for c in cells):
                hdr_idx = i
                for j, c in enumerate(cells):
                    if "desc" in c or "item" in c:
                        colmap.setdefault("desc", j)
                    elif "unit" in c:
                        colmap.setdefault("unit", j)
                    elif "qty" in c or "quantity" in c:
                        colmap.setdefault("qty", j)
                    elif "rate" in c:
                        colmap.setdefault("rate", j)
                    elif "amount" in c:
                        colmap.setdefault("amount", j)
                break
        if hdr_idx is None:
            continue
        for r_idx, row in enumerate(rows[hdr_idx + 1 :], start=hdr_idx + 2):
            qty = _to_float(row[colmap["qty"]] if "qty" in colmap and colmap["qty"] < len(row) else None)
            rate = _to_float(row[colmap["rate"]] if "rate" in colmap and colmap["rate"] < len(row) else None)
            amount = _to_float(row[colmap["amount"]] if "amount" in colmap and colmap["amount"] < len(row) else None)
            desc = str(row[colmap["desc"]]).strip() if "desc" in colmap and colmap["desc"] < len(row) else ""
            unit = str(row[colmap["unit"]]).strip() if "unit" in colmap and colmap["unit"] < len(row) else ""
            if desc and (qty is not None or amount is not None):
                payload.line_items.append({
                    "sheet": sname,
                    "row": r_idx,
                    "desc": desc,
                    "unit": unit,
                    "qty": qty,
                    "rate": rate,
                    "amount": amount,
                })

    for _base, names in by_base_name.items():
        if len(names) > 1:
            payload.duplicate_sheet_pairs.append((names[0], names[1]))

    return payload
