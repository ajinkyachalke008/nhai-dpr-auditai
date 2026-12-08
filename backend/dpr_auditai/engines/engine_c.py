"""Engine C — Authoritative IRC:SP:84-2019 & IRC:SP:23-1983 Geometric Compliance."""

from __future__ import annotations

import uuid
from typing import Any, Optional

from ..core.nirikshak_bridge import ensure_nirikshak_on_path
from ..core.schemas import SevenPointEvidence
from ..core.spatial import overlap
from .engine_a import CandidateFinding, _set_outcome

ensure_nirikshak_on_path()
from nirikshak.extract.bundle import BundleFacts, _criterion  # noqa: E402

# Verified IRC:SP:84-2019 Clause 2.9.4 / Table 2.6 & Clause 2.2 / Table 2.1
# Maps design speed (km/h) -> minimum horizontal curve radius (m)
IRC_SP84_TABLE_2_6_RADIUS_M: dict[int, float] = {
    100: 400.0,  # Plain/Rolling Ruling (Desirable Minimum)
    80: 250.0,   # Plain/Rolling Minimum (Absolute Minimum)
    60: 150.0,   # Mountainous/Steep Ruling (Desirable Minimum)
    40: 75.0,    # Mountainous/Steep Minimum (Absolute Minimum)
}

# Verified IRC:SP:84-2019 Clause 2.9.5 / Table 2.7 Safe Sight Distance (m)
IRC_SP84_TABLE_2_7_SSD_M: dict[int, float] = {
    100: 180.0,
    80: 130.0,
    60: 90.0,
    40: 45.0,
}

IRC_SP84_TABLE_2_7_ISD_M: dict[int, float] = {
    100: 360.0,
    80: 260.0,
    60: 180.0,
    40: 90.0,
}


def authoritative_min_k_value(speed_kmh: int, ctype: str, sight: str) -> tuple[Optional[float], str]:
    """Compute IRC:SP:23-1983 minimum vertical curve K-value (m/%) from IRC:SP:84-2019 Table 2.7 sight distance."""
    crit = _criterion(ctype, sight)
    if crit == "valley":
        ssd = IRC_SP84_TABLE_2_7_SSD_M.get(speed_kmh)
        if ssd is None:
            return None, "unverified_speed"
        # IRC:SP:23 valley curve (headlight height 0.75 m, beam angle 1 deg): L = N*S^2 / (1.50 + 0.035*S)
        return round((ssd * ssd) / (150.0 + 3.5 * ssd), 2), "IRC:SP:84-2019 Table 2.7 SSD + IRC:SP:23 Valley HSD"

    if crit in ("intermediate", "overtaking"):
        isd = IRC_SP84_TABLE_2_7_ISD_M.get(speed_kmh)
        if isd is None:
            return None, "unverified_speed"
        # IRC:SP:23 summit curve (h1=h2=1.2 m): L = N*S^2 / 9.6 -> K = S^2 / 960
        return round((isd * isd) / 960.0, 2), "IRC:SP:84-2019 Table 2.7 ISD + IRC:SP:23 Summit"

    ssd = IRC_SP84_TABLE_2_7_SSD_M.get(speed_kmh)
    if ssd is None:
        return None, "unverified_speed"
    # IRC:SP:23 summit curve SSD (h1=1.2 m, h2=0.15 m): L = N*S^2 / 4.4 -> K = S^2 / 440
    return round((ssd * ssd) / 440.0, 2), "IRC:SP:84-2019 Table 2.7 SSD + IRC:SP:23 Summit"


def _infer_terrain(facts: BundleFacts, explicit_terrain: Optional[str]) -> str:
    if explicit_terrain:
        return explicit_terrain.lower()
    terrains = [str(getattr(t, "terrain", "") or "").lower() for t in (getattr(facts, "tcs_entries", []) or [])]
    if any("mount" in t or "steep" in t for t in terrains):
        return "mountainous_steep"
    return "plain_rolling"


def run_engine_c(
    facts: BundleFacts,
    *,
    curve_rows: list[dict[str, Any]] | None = None,
    curve_doc_name: str = "Curve Reports NH-753B.xlsx",
    lane_upgrade: str = "2_TO_4_LANE",
    terrain: Optional[str] = None,
    outcomes_out: Optional[dict[str, dict[str, Any]]] = None,
) -> list[CandidateFinding]:
    """Run verified IRC:SP:84-2019 & IRC:SP:23-1983 alignment rules with independent code tables."""
    findings: list[CandidateFinding] = []
    four_lane_applicable = lane_upgrade in ("2_TO_4_LANE", "4_TO_6_LANE")
    resolved_terrain = _infer_terrain(facts, terrain)

    # 1. IRC-SP84-HC-001 (Horizontal Curve Minimum Radius per IRC:SP:84-2019 Table 2.6)
    curves_list = (
        curve_rows
        if curve_rows is not None
        else [
            {"curve": c, "row": idx + 2, "sheet": "HCR Data", "start_m": None, "end_m": None, "unit_valid": True}
            for idx, c in enumerate(facts.curves)
        ]
    )
    hc_checked = 0
    hc_failed = 0
    hc_unverified_reasons: list[str] = []

    if not four_lane_applicable:
        _set_outcome(
            outcomes_out,
            "IRC-SP84-HC-001",
            "NOT VERIFIABLE",
            checked=0,
            reason=f"IRC:SP:84-2019 Table 2.6 applicability not verified for lane_upgrade={lane_upgrade}",
        )
    else:
        for item in curves_list:
            c = item["curve"]
            if not item.get("unit_valid", True):
                hc_unverified_reasons.append(f"Curve {c.no}: invalid/non-SI unit")
                continue
            if c.radius_m is None or c.radius_m <= 0:
                hc_unverified_reasons.append(f"Curve {c.no}: missing or non-positive radius")
                continue
            if c.speed_kmh is None:
                hc_unverified_reasons.append(f"Curve {c.no}: missing design speed for Table 2.6 lookup")
                continue
            speed_int = int(round(c.speed_kmh))
            irc_min_r = IRC_SP84_TABLE_2_6_RADIUS_M.get(speed_int)
            if irc_min_r is None:
                hc_unverified_reasons.append(f"Curve {c.no}: speed {speed_int} km/h outside verified Table 2.6 set (40/60/80/100)")
                continue

            hc_checked += 1
            workbook_min_mismatch = c.min_radius_m is not None and (c.min_radius_m + 1e-6 < irc_min_r)
            if c.radius_m + 1e-6 < irc_min_r or workbook_min_mismatch:
                hc_failed += 1
                wb_note = (
                    f" (workbook claimed min {c.min_radius_m:.3f} m)"
                    if c.min_radius_m is not None and abs(c.min_radius_m - irc_min_r) > 1e-3
                    else ""
                )
                findings.append(CandidateFinding(
                    rule_id="IRC-SP84-HC-001",
                    engine="C",
                    severity="Critical",
                    title="Horizontal curve radius is below the IRC:SP:84-2019 minimum radius",
                    finding_text=(
                        f"Curve {c.no} at {speed_int} km/h has design radius {c.radius_m:.3f} m against "
                        f"authoritative IRC:SP:84-2019 Table 2.6 minimum {irc_min_r:.3f} m{wb_note}."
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
                        comparison_pair={
                            "observed": c.radius_m,
                            "expected_or_counterpart": irc_min_r,
                            "workbook_stated_min_m": c.min_radius_m,
                            "speed_kmh": speed_int,
                        },
                        tolerance={"abs_tol": 1e-6, "rule_operator": ">="},
                        verification_mode="numeric_match",
                        quote=f"Curve {c.no}: R={c.radius_m:.3f} m @ {speed_int} km/h (IRC Table 2.6 min={irc_min_r:.3f} m)",
                    )],
                    chainage_m=item.get("start_m"),
                    doc_type="alignment",
                    code_ref="IRC:SP:84-2019 Clause 2.9.4 / Table 2.6",
                    suggested_action="Increase curve radius to satisfy IRC:SP:84-2019 Table 2.6 or record formal relaxation.",
                ))

        if hc_checked > 0:
            _set_outcome(
                outcomes_out,
                "IRC-SP84-HC-001",
                "FAIL" if hc_failed else "PASS",
                checked=hc_checked,
                observations_count=hc_failed,
            )
        else:
            reason = hc_unverified_reasons[0] if hc_unverified_reasons else "Horizontal curve radii or design speeds unavailable"
            _set_outcome(outcomes_out, "IRC-SP84-HC-001", "NOT VERIFIABLE", checked=0, reason=reason)

    # 2. IRC-SP84-VC-001 (Vertical Curve K-Value per IRC:SP:84-2019 Table 2.7 + IRC:SP:23-1983)
    vc_checked = 0
    vc_failed = 0
    vc_unverified_reasons: list[str] = []

    if not four_lane_applicable:
        _set_outcome(
            outcomes_out,
            "IRC-SP84-VC-001",
            "NOT VERIFIABLE",
            checked=0,
            reason=f"IRC:SP:84-2019 vertical sight distance applicability not verified for lane_upgrade={lane_upgrade}",
        )
    else:
        for idx, v in enumerate(facts.vcurves or []):
            if v.k_value is None or v.k_value <= 0 or v.speed_kmh is None or v.speed_kmh <= 0:
                vc_unverified_reasons.append(f"PVI {v.station}: non-positive K or speed")
                continue
            speed = int(round(v.speed_kmh))
            required, basis_ref = authoritative_min_k_value(speed, v.ctype, v.sight)
            if required is None:
                vc_unverified_reasons.append(f"PVI {v.station}: speed {speed} km/h outside IRC:SP:84-2019 Table 2.7 (40/60/80/100)")
                continue

            vc_checked += 1
            if v.k_value + 1e-6 < required:
                vc_failed += 1
                findings.append(CandidateFinding(
                    rule_id="IRC-SP84-VC-001",
                    engine="C",
                    severity="Major",
                    title=f"{v.ctype.title()} curve K value is below the IRC minimum",
                    finding_text=(
                        f"Vertical curve at {v.station} ({v.ctype}, {v.sight or 'SSD'}) has "
                        f"K = {v.k_value:.3f} m/% at {speed} km/h vs authoritative minimum {required:.2f} m/% "
                        f"({basis_ref})."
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
                        comparison_pair={
                            "observed": v.k_value,
                            "expected_or_counterpart": required,
                            "speed_kmh": speed,
                            "criterion": _criterion(v.ctype, v.sight),
                        },
                        tolerance={"abs_tol": 1e-6, "rule_operator": ">="},
                        verification_mode="numeric_match",
                        quote=f"{v.station} {v.ctype} K={v.k_value:.3f} ({speed} km/h, IRC min {required:.2f})",
                    )],
                    doc_type="alignment",
                    code_ref=f"{basis_ref} ({speed} km/h)",
                    suggested_action="Lengthen vertical curve to achieve Table 2.7 stopping/intermediate sight distance.",
                ))
        if vc_checked > 0:
            _set_outcome(
                outcomes_out,
                "IRC-SP84-VC-001",
                "FAIL" if vc_failed else "PASS",
                checked=vc_checked,
                observations_count=vc_failed,
            )
        else:
            reason = vc_unverified_reasons[0] if vc_unverified_reasons else "Vertical curve K-values or speeds unavailable"
            _set_outcome(outcomes_out, "IRC-SP84-VC-001", "NOT VERIFIABLE", checked=0, reason=reason)

    # 3. IRC-SP84-SC-001 (Sharp Curve >= 80 km/h for Plain/Rolling Terrain per Table 2.1 & Schedule-B §2.3)
    sc_checked = 0
    sc_failed = 0
    if resolved_terrain != "plain_rolling":
        _set_outcome(
            outcomes_out,
            "IRC-SP84-SC-001",
            "NOT VERIFIABLE",
            checked=0,
            reason=f"80 km/h minimum speed applies to Plain/Rolling terrain (detected terrain: {resolved_terrain})",
        )
    elif facts.sharp_curves and curves_list:
        matched_slow: list[dict[str, Any]] = []
        any_curve_has_chainage = any(item.get("start_m") is not None and item.get("end_m") is not None for item in curves_list)
        for item in curves_list:
            c = item["curve"]
            if not item.get("unit_valid", True) or c.speed_kmh is None:
                continue
            sc_checked += 1
            if c.speed_kmh >= 80.0:
                continue
            if any_curve_has_chainage and item.get("start_m") is not None and item.get("end_m") is not None:
                c_rng = (int(item["start_m"]), int(item["end_m"]))
                if any(overlap(c_rng, (sc.start, sc.end)) > 0 or abs(c_rng[0] - sc.start) <= 100 for sc in facts.sharp_curves):
                    matched_slow.append(item)
            elif not any_curve_has_chainage:
                matched_slow.append(item)

        if matched_slow:
            sc_failed = 1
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
                code_ref="IRC:SP:84-2019 Clause 2.2 / Table 2.1 & Schedule-B §2.3 (>= 80 km/h)",
                suggested_action="Confirm geometric improvement at sharp curve chainage or justify speed restriction.",
            ))

        if sc_checked > 0:
            _set_outcome(
                outcomes_out,
                "IRC-SP84-SC-001",
                "FAIL" if sc_failed else "PASS",
                checked=sc_checked,
                observations_count=sc_failed,
            )
        else:
            _set_outcome(
                outcomes_out,
                "IRC-SP84-SC-001",
                "NOT VERIFIABLE",
                checked=0,
                reason="Alignment curves lack valid km/h design speeds",
            )
    else:
        _set_outcome(
            outcomes_out,
            "IRC-SP84-SC-001",
            "NOT VERIFIABLE",
            checked=0,
            reason="Schedule-B sharp curve list or alignment curve speeds unavailable",
        )

    return findings
