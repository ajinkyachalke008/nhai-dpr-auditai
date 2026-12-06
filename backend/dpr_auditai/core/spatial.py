"""Spatial normalisation wrapping nirikshak.ingest.chainage with side & direction."""

from __future__ import annotations

import re
from typing import Literal, Optional

from .nirikshak_bridge import ensure_nirikshak_on_path

ensure_nirikshak_on_path()

from nirikshak.ingest.chainage import (  # noqa: E402
    contains,
    fmt,
    fmt_km,
    nearest,
    overlap,
    parse_all,
    parse_chainage,
    parse_range,
)

SideLiteral = Literal["LHS", "RHS", "BHS", "MEDIAN", "UNKNOWN"]
DirectionLiteral = Literal["INCREASING", "DECREASING", "BOTH", "UNKNOWN"]


def normalise_side(raw: Optional[str]) -> SideLiteral:
    if not raw:
        return "UNKNOWN"
    s = re.sub(r"[^a-z]", "", raw.lower())
    if any(tok in s for tok in ("both", "bhs", "either")):
        return "BHS"
    if "median" in s or "centre" in s or "center" in s:
        return "MEDIAN"
    if "lhs" in s or s == "left" or "leftside" in s:
        return "LHS"
    if "rhs" in s or s == "right" or "rightside" in s:
        return "RHS"
    return "UNKNOWN"


def normalise_direction(raw: Optional[str]) -> DirectionLiteral:
    if not raw:
        return "UNKNOWN"
    s = raw.lower()
    if "both" in s or "bi-directional" in s or "bidirectional" in s:
        return "BOTH"
    if any(tok in s for tok in ("increas", "up", "lhs->rhs", "forward")):
        return "INCREASING"
    if any(tok in s for tok in ("decreas", "down", "reverse", "return")):
        return "DECREASING"
    return "UNKNOWN"


def make_canonical_key(
    project_code: str,
    chainage_basis: str,
    structure_type: str,
    chainage_m: int,
    side: str = "UNKNOWN",
) -> str:
    return f"{project_code.upper()}:{chainage_basis.upper()}:{structure_type.upper()}:{chainage_m}:{normalise_side(side)}"


__all__ = [
    "DirectionLiteral",
    "SideLiteral",
    "contains",
    "fmt",
    "fmt_km",
    "make_canonical_key",
    "nearest",
    "normalise_direction",
    "normalise_side",
    "overlap",
    "parse_all",
    "parse_chainage",
    "parse_range",
]
