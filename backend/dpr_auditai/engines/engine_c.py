"""Engine C — Practical IRC/MoRTH Rule Compliance (Improvement 6)."""

from __future__ import annotations

import uuid
from typing import Any

from ..core.nirikshak_bridge import ensure_nirikshak_on_path
from ..core.schemas import SevenPointEvidence
from ..core.spatial import overlap
from .engine_a import CandidateFinding

ensure_nirikshak_on_path()
from nirikshak.extract.bundle import BundleFacts, _criterion  # noqa: E402


def run_engine_c(
    facts: BundleFacts,
    *,
    curve_rows: list[dict[str, Any]] | None = None,
    curve_doc_name: str = "Curve Reports NH-753B.xlsx",
) -> list[CandidateFinding]:
    """Run verified IRC:SP:84-2019 geometry & alignment rules with full 7-point metadata."""
    findings: list[CandidateFinding] = []

    # IRC-SP84-HC-001 (Horizontal Curve Minimum Radius)
    curves_list = curve_rows if curve_rows is not None else [{"curve": c, "row": idx + 2, "sheet": "HCR Data", "start_m": None, "end_m": None} for idx, c in enumerate(facts.curves)]
    for item in curves_list:
        c = item["curve"]
        if c.radius_m is None or c.min_radius_m is None:
            continue
        if c.radius_m + 1e-6 < c.min_radius_m:
            findings.append(CandidateFinding(
                rule_id="IRC-SP84-HC-001",
                engine="C",
                severity="Critical",
                title="Horizontal curve radius is below the IRC minimum radius",
                finding_text=(
                    f"Curve {c.no} has radius {c.radius_m:.3f} m against IRC minimum "
                    f"{c.min_radius_m:.3f} m ({c.code_table or 'IRC:SP:84-2019'})."
                ),
                evidence=[SevenPointEvidence(
                    document_id=uuid.uuid5(uuid.NAMESPACE_DNS, curve_doc_name),
                    document_name=curve_doc_name,
                    page=None,
                    sheet_name=item.get("sheet", "HCR Data"),
                    row=item.get("row", 0),
                    value=c.radius_m,
                    table_or_element_ref=f"{item.get('sheet', 'HCR Data')} row {item.get('row', 0)}",
                    unit="m",
                    comparison_pair={"observed": c.radius_m, "expected_or_counterpart": c.min_radius_m},
                    tolerance={"abs_tol": 1e-6, "rule_operator": ">="},
                    verification_mode="numeric_match",
                    quote=f"Curve {c.no}: R={c.radius_m:.3f} m, IRC min={c.min_radius_m:.3f} m",
                )],
                chainage_m=item.get("start_m"),
                doc_type="alignment",
                code_ref=c.code_table or "IRC:SP:84-2019 §2.9.2 / Table 2.2",
                suggested_action="Increase curve radius or document formal speed relaxation.",
            ))

    # IRC-SP84-VC-001 (Vertical Curve K-Value)
    if facts.vcurves and facts.k_values:
        for idx, v in enumerate(facts.vcurves):
            speed = int(round(v.speed_kmh))
            table = facts.k_values.get(speed)
            if not table:
                continue
            crit = _criterion(v.ctype, v.sight)
            required = table.get(crit)
            if required is None:
                continue
            if v.k_value + 1e-6 < required:
                findings.append(CandidateFinding(
                    rule_id="IRC-SP84-VC-001",
                    engine="C",
                    severity="Major",
                    title=f"{v.ctype.title()} curve K value is below the IRC minimum",
                    finding_text=(
                        f"Vertical curve at {v.station} ({v.ctype}, {v.sight or 'SSD'}) has "
                        f"K = {v.k_value:.3f} at {speed} km/h vs IRC minimum {required:.3f} ({crit})."
                    ),
                    evidence=[SevenPointEvidence(
                        document_id=uuid.uuid5(uuid.NAMESPACE_DNS, curve_doc_name),
                        document_name=curve_doc_name,
                        page=None,
                        sheet_name="VCR",
                        row=idx + 2,
                        value=v.k_value,
                        table_or_element_ref=f"VCR row {idx + 2}",
                        unit="m/%",
                        comparison_pair={"observed": v.k_value, "expected_or_counterpart": required},
                        tolerance={"abs_tol": 1e-6, "rule_operator": ">="},
                        verification_mode="numeric_match",
                        quote=f"{v.station} {v.ctype} K={v.k_value:.3f} ({speed} km/h, min {required:.3f})",
                    )],
                    doc_type="alignment",
                    code_ref=f"IRC:SP:84-2019 §2.9.5 ({crit}, {speed} km/h)",
                    suggested_action="Lengthen vertical curve or reduce design speed locally.",
                ))

    # IRC-SP84-SC-001 (Sharp Curve >= 80 km/h with spatial overlap join)
    if facts.sharp_curves and curves_list:
        matched_slow: list[dict[str, Any]] = []
        any_curve_has_chainage = any(item.get("start_m") is not None and item.get("end_m") is not None for item in curves_list)
        for item in curves_list:
            c = item["curve"]
            if c.speed_kmh is None or c.speed_kmh >= 80.0:
                continue
            if any_curve_has_chainage and item.get("start_m") is not None and item.get("end_m") is not None:
                c_rng = (int(item["start_m"]), int(item["end_m"]))
                if any(overlap(c_rng, (sc.start, sc.end)) > 0 or abs(c_rng[0] - sc.start) <= 100 for sc in facts.sharp_curves):
                    matched_slow.append(item)
            elif not any_curve_has_chainage:
                matched_slow.append(item)

        if matched_slow:
            first = matched_slow[0]
            c0 = first["curve"]
            findings.append(CandidateFinding(
                rule_id="IRC-SP84-SC-001",
                engine="C",
                severity="Advisory",
                title="Sharp curve segment designed below 80 km/h",
                finding_text=(
                    f"{len(matched_slow)} sharp-curve alignment element(s) carry design speed < 80 km/h "
                    f"(e.g. Curve {c0.no} at {c0.speed_kmh:g} km/h)."
                ),
                evidence=[SevenPointEvidence(
                    document_id=uuid.uuid5(uuid.NAMESPACE_DNS, curve_doc_name),
                    document_name=curve_doc_name,
                    page=None,
                    sheet_name=first.get("sheet", "HCR Data"),
                    row=first.get("row", 0),
                    value=c0.speed_kmh,
                    table_or_element_ref=f"{first.get('sheet', 'HCR Data')} row {first.get('row', 0)}",
                    unit="km/h",
                    comparison_pair={"observed": c0.speed_kmh, "expected_or_counterpart": 80.0},
                    tolerance={"abs_tol": 0.0, "rule_operator": ">="},
                    verification_mode="cross_doc_comparison",
                    quote=f"Curve {c0.no}: speed {c0.speed_kmh:g} km/h (< 80 km/h)",
                )],
                chainage_m=first.get("start_m"),
                doc_type="alignment",
                code_ref="IRC:SP:84-2019 §2.9 / Schedule-B §2.3 (>= 80 km/h)",
                suggested_action="Confirm geometric improvement at sharp curve chainage or justify speed restriction.",
            ))

    return findings
