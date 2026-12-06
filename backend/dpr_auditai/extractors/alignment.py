"""Alignment & Curve Reports extractor supporting stripped sheet names and 116+670.00m."""

from __future__ import annotations

from typing import Any

from ..core.nirikshak_bridge import ensure_nirikshak_on_path
from ..core.spatial import parse_chainage

ensure_nirikshak_on_path()
from nirikshak.extract import tables as T  # noqa: E402
from nirikshak.extract.bundle import Curve, VerticalCurve, _cell, _sheet_header  # noqa: E402


def extract_alignment_curves(sheets: dict[str, Any]) -> dict[str, Any]:
    curves: list[dict[str, Any]] = []
    vcurves: list[VerticalCurve] = []
    k_values: dict[int, dict[str, float]] = {}

    hkey = next((k for k in sheets if "hcr data" in k.split("::")[-1].strip().lower()), None)
    if hkey:
        rows = sheets[hkey]
        hdr, idx = _sheet_header(rows, ("type", "radius"))
        if hdr is not None:
            for r_idx, row in enumerate(rows[hdr + 1 :], start=hdr + 2):
                if not row:
                    continue
                ctype = str(_cell(row, idx, "type") or "").strip()
                if ctype.lower() not in ("curve", "spiral-curve-spiral"):
                    continue
                radius = T.numeric_with_unit(_cell(row, idx, "radius"))
                if radius is None:
                    continue
                minr = T.numeric_with_unit(_cell(row, idx, "minimum radius"))
                start_ch = parse_chainage(str(_cell(row, idx, "start", "from", "chainage") or ""))
                end_ch = parse_chainage(str(_cell(row, idx, "end", "to") or ""))
                curve_obj = Curve(
                    no=str(_cell(row, idx, "no.") or ""),
                    ctype=ctype,
                    radius_m=radius,
                    min_radius_m=minr,
                    code_table=str(_cell(row, idx, "minimum radius table") or ""),
                    length_m=T.numeric_with_unit(_cell(row, idx, "length")),
                    speed_kmh=T.numeric_with_unit(_cell(row, idx, "design speed")),
                )
                curves.append({
                    "curve": curve_obj,
                    "row": r_idx,
                    "sheet": hkey.split("::")[-1].strip(),
                    "start_m": start_ch,
                    "end_m": end_ch,
                })

    kkey = next((k for k in sheets if "k values" in k.split("::")[-1].strip().lower()), None)
    if kkey:
        krows = sheets[kkey]
        khdr, kidx = _sheet_header(krows, ("design speed",))
        if khdr is not None:
            roles = ("stopping", "intermediate", "overtaking", "valley")
            colmap: dict[str, int] = {}
            for header, j in kidx.items():
                for role in roles:
                    if role in header and role not in colmap:
                        colmap[role] = j
            if len(colmap) >= 3:
                for row in krows[khdr + 1 :]:
                    speed = T.numeric_with_unit(row[0] if row else None)
                    if speed is None:
                        continue
                    table: dict[str, float] = {}
                    for role, j in colmap.items():
                        if j < len(row):
                            v = T.numeric_with_unit(row[j])
                            if v is not None:
                                table[role] = v
                    if table:
                        k_values[int(round(speed))] = table

    vkey = next(
        (k for k in sheets if "vcr" in k.split("::")[-1].strip().lower() and "data" not in k.split("::")[-1].strip().lower()),
        None,
    )
    if vkey:
        vrows = sheets[vkey]
        vhdr, vidx = _sheet_header(vrows, ("k value", "profile curve type"))
        if vhdr is not None:
            for row in vrows[vhdr + 1 :]:
                if not row:
                    continue
                ctype = str(_cell(row, vidx, "profile curve type") or "").strip().lower()
                if ctype not in ("crest", "sag"):
                    continue
                k = T.numeric_with_unit(_cell(row, vidx, "k value"))
                speed = T.numeric_with_unit(_cell(row, vidx, "design speed"))
                if k is None or speed is None:
                    continue
                sight = str(_cell(row, vidx, "sight distance") or "").strip().upper()
                vcurves.append(VerticalCurve(
                    station=str(_cell(row, vidx, "pvi station") or ""),
                    ctype=ctype,
                    k_value=k,
                    speed_kmh=speed,
                    sight=sight,
                    length_m=T.numeric_with_unit(_cell(row, vidx, "profile curve len")),
                ))

    return {"curves": curves, "vcurves": vcurves, "k_values": k_values}
