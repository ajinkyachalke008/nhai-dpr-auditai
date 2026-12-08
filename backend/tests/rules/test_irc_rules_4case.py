"""Mandatory 4-case test matrix (pass, violate, boundary, missing_input) + applicability/units for Engine C."""

from __future__ import annotations

from dpr_auditai.core.nirikshak_bridge import ensure_nirikshak_on_path
from dpr_auditai.engines.engine_c import (
    IRC_SP84_TABLE_2_6_RADIUS_M,
    authoritative_min_k_value,
    run_engine_c,
)
from dpr_auditai.engines.rule_catalog import BY_ID
from dpr_auditai.extractors.alignment import extract_alignment_curves

ensure_nirikshak_on_path()
from nirikshak.extract.bundle import BundleFacts, Curve, RangeRow, VerticalCurve  # noqa: E402
from nirikshak.ingest.loader import DocumentSet  # noqa: E402


def _empty_facts() -> BundleFacts:
    return BundleFacts(ds=DocumentSet(root=".", docs=[]))


def test_irc_sp84_hc_001_four_cases() -> None:
    assert BY_ID["IRC-SP84-HC-001"].exact_clause == "Clause 2.9.4 / Table 2.6 & Clause 2.2 / Table 2.1"
    assert IRC_SP84_TABLE_2_6_RADIUS_M[100] == 400.0
    assert IRC_SP84_TABLE_2_6_RADIUS_M[80] == 250.0

    # 1. Pass
    f_pass = _empty_facts()
    f_pass.curves = [Curve("C1", "Curve", 450.0, 400.0, "IRC:SP:84-2019", 200.0, 100.0)]
    out_p: dict = {}
    assert run_engine_c(f_pass, outcomes_out=out_p) == []
    assert out_p["IRC-SP84-HC-001"]["status"] == "PASS"

    # 2. Boundary (exact equality 400.0 == 400.0 passes)
    f_bound = _empty_facts()
    f_bound.curves = [Curve("C1", "Curve", 400.0, 400.0, "IRC:SP:84-2019", 200.0, 100.0)]
    assert run_engine_c(f_bound) == []

    # 3. Violate (even if workbook under-states min_radius_m=250.0 at 100 km/h, authoritative 400.0 m catches it)
    f_viol = _empty_facts()
    f_viol.curves = [Curve("C1", "Curve", 350.0, 250.0, "Fake Workbook Table", 200.0, 100.0)]
    out_v: dict = {}
    res = run_engine_c(f_viol, outcomes_out=out_v)
    assert len(res) == 1 and res[0].rule_id == "IRC-SP84-HC-001"
    assert out_v["IRC-SP84-HC-001"]["status"] == "FAIL"

    # 4. Missing input / unverified speed -> NOT VERIFIABLE
    f_miss = _empty_facts()
    f_miss.curves = [Curve("C1", "Curve", None, 400.0, "IRC:SP:84-2019", 200.0, 100.0)]
    out_m: dict = {}
    assert run_engine_c(f_miss, outcomes_out=out_m) == []
    assert out_m["IRC-SP84-HC-001"]["status"] == "NOT VERIFIABLE"

    # 5. Unit validation rejects non-SI units (ft/mph) and converts km -> m
    al = extract_alignment_curves({
        "Curves.xlsx::HCR Data": [
            ["No.", "Type", "Design Speed", "Radius", "Minimum Radius"],
            ["C-FT", "Curve", "100 km/h", "500 ft", "400 m"],
            ["C-KM", "Curve", "100 km/h", "0.5 km", "400 m"],
        ]
    })
    assert al["curves"][0]["unit_valid"] is False
    assert al["curves"][1]["unit_valid"] is True
    assert al["curves"][1]["curve"].radius_m == 500.0


def test_irc_sp84_vc_001_four_cases() -> None:
    assert "Table 2.7" in BY_ID["IRC-SP84-VC-001"].exact_clause
    req_k, _ = authoritative_min_k_value(100, "crest", "SSD")
    assert req_k == 73.64  # 180^2 / 440 per IRC:SP:84-2019 Table 2.7 + IRC:SP:23

    # 1. Pass (independent of workbook k_values sheet)
    f_pass = _empty_facts()
    f_pass.vcurves = [VerticalCurve("120+000", "crest", 80.0, 100.0, "SSD")]
    out_p: dict = {}
    assert run_engine_c(f_pass, outcomes_out=out_p) == []
    assert out_p["IRC-SP84-VC-001"]["status"] == "PASS"

    # 2. Boundary (exact 73.64 == 73.64 passes)
    f_bound = _empty_facts()
    f_bound.vcurves = [VerticalCurve("120+000", "crest", 73.64, 100.0, "SSD")]
    assert run_engine_c(f_bound) == []

    # 3. Violate (55.0 fails authoritative 73.64 even if workbook k_values claims 45.0)
    f_viol = _empty_facts()
    f_viol.k_values = {100: {"stopping": 45.0, "valley": 35.0}}
    f_viol.vcurves = [VerticalCurve("120+000", "crest", 55.0, 100.0, "SSD")]
    out_v: dict = {}
    res = run_engine_c(f_viol, outcomes_out=out_v)
    assert len(res) == 1 and res[0].rule_id == "IRC-SP84-VC-001"
    assert out_v["IRC-SP84-VC-001"]["status"] == "FAIL"

    # 4. Missing input / unverified speed -> NOT VERIFIABLE
    f_miss = _empty_facts()
    f_miss.vcurves = [VerticalCurve("120+000", "crest", 55.0, 115.0, "SSD")]
    out_m: dict = {}
    assert run_engine_c(f_miss, outcomes_out=out_m) == []
    assert out_m["IRC-SP84-VC-001"]["status"] == "NOT VERIFIABLE"


def test_irc_sp84_sc_001_four_cases() -> None:
    assert BY_ID["IRC-SP84-SC-001"].threshold["min_speed_kmh"] == 80.0
    sharp = [RangeRow(start=131200, end=131600, length_m=400.0, width="", total_m=None, remark="")]

    # 1. Pass (>= 80 km/h)
    f_pass = _empty_facts()
    f_pass.sharp_curves = sharp
    rows_pass = [{"curve": Curve("SC1", "Curve", 400.0, 300.0, "", 200.0, 85.0), "row": 2, "sheet": "HCR Data", "start_m": 131250, "end_m": 131550}]
    out_p: dict = {}
    assert run_engine_c(f_pass, curve_rows=rows_pass, outcomes_out=out_p) == []
    assert out_p["IRC-SP84-SC-001"]["status"] == "PASS"

    # 2. Boundary (exact 80.0 km/h passes)
    rows_bound = [{"curve": Curve("SC1", "Curve", 400.0, 300.0, "", 200.0, 80.0), "row": 2, "sheet": "HCR Data", "start_m": 131250, "end_m": 131550}]
    assert run_engine_c(f_pass, curve_rows=rows_bound) == []

    # 3. Violate (overlapping sharp curve at 65 km/h)
    rows_viol = [{"curve": Curve("SC1", "Curve", 400.0, 300.0, "", 200.0, 65.0), "row": 2, "sheet": "HCR Data", "start_m": 131250, "end_m": 131550}]
    out_v: dict = {}
    res = run_engine_c(f_pass, curve_rows=rows_viol, outcomes_out=out_v)
    assert len(res) == 1 and res[0].rule_id == "IRC-SP84-SC-001"
    assert out_v["IRC-SP84-SC-001"]["status"] == "FAIL"

    # 4. Missing input & terrain applicability check -> NOT VERIFIABLE
    f_miss = _empty_facts()
    out_m: dict = {}
    assert run_engine_c(f_miss, curve_rows=rows_viol, outcomes_out=out_m) == []
    assert out_m["IRC-SP84-SC-001"]["status"] == "NOT VERIFIABLE"

    out_terr: dict = {}
    assert run_engine_c(f_pass, curve_rows=rows_viol, terrain="mountainous_steep", outcomes_out=out_terr) == []
    assert out_terr["IRC-SP84-SC-001"]["status"] == "NOT VERIFIABLE"
