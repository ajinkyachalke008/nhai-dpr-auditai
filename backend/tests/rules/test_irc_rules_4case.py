"""Mandatory 4-case test matrix (pass, violate, boundary, missing_input) for Engine C IRC rules."""

from __future__ import annotations

from dpr_auditai.core.nirikshak_bridge import ensure_nirikshak_on_path
from dpr_auditai.engines.engine_c import run_engine_c
from dpr_auditai.engines.rule_catalog import BY_ID

ensure_nirikshak_on_path()
from nirikshak.extract.bundle import BundleFacts, Curve, RangeRow, VerticalCurve  # noqa: E402
from nirikshak.ingest.loader import DocumentSet  # noqa: E402


def _empty_facts() -> BundleFacts:
    return BundleFacts(ds=DocumentSet(root=".", docs=[]))


def test_irc_sp84_hc_001_four_cases() -> None:
    assert BY_ID["IRC-SP84-HC-001"].exact_clause == "§2.9.2 / Table 2.2"
    # 1. Pass
    f_pass = _empty_facts()
    f_pass.curves = [Curve("C1", "Curve", 450.0, 400.0, "IRC:SP:84-2019", 200.0, 100.0)]
    assert run_engine_c(f_pass) == []
    # 2. Boundary (exact equality 400.0 == 400.0 passes)
    f_bound = _empty_facts()
    f_bound.curves = [Curve("C1", "Curve", 400.0, 400.0, "IRC:SP:84-2019", 200.0, 100.0)]
    assert run_engine_c(f_bound) == []
    # 3. Violate
    f_viol = _empty_facts()
    f_viol.curves = [Curve("C1", "Curve", 350.0, 400.0, "IRC:SP:84-2019", 200.0, 100.0)]
    res = run_engine_c(f_viol)
    assert len(res) == 1 and res[0].rule_id == "IRC-SP84-HC-001"
    # 4. Missing input
    f_miss = _empty_facts()
    f_miss.curves = [Curve("C1", "Curve", None, 400.0, "IRC:SP:84-2019", 200.0, 100.0)]
    assert run_engine_c(f_miss) == []


def test_irc_sp84_vc_001_four_cases() -> None:
    assert BY_ID["IRC-SP84-VC-001"].exact_clause == "§2.9.5"
    k_tbl = {100: {"stopping": 45.0, "valley": 35.0}}
    # 1. Pass
    f_pass = _empty_facts()
    f_pass.k_values = k_tbl
    f_pass.vcurves = [VerticalCurve("120+000", "crest", 55.0, 100.0, "SSD")]
    assert run_engine_c(f_pass) == []
    # 2. Boundary (exact 45.0 == 45.0 passes)
    f_bound = _empty_facts()
    f_bound.k_values = k_tbl
    f_bound.vcurves = [VerticalCurve("120+000", "crest", 45.0, 100.0, "SSD")]
    assert run_engine_c(f_bound) == []
    # 3. Violate
    f_viol = _empty_facts()
    f_viol.k_values = k_tbl
    f_viol.vcurves = [VerticalCurve("120+000", "crest", 30.0, 100.0, "SSD")]
    res = run_engine_c(f_viol)
    assert len(res) == 1 and res[0].rule_id == "IRC-SP84-VC-001"
    # 4. Missing input (no k_values)
    f_miss = _empty_facts()
    f_miss.vcurves = [VerticalCurve("120+000", "crest", 30.0, 100.0, "SSD")]
    assert run_engine_c(f_miss) == []


def test_irc_sp84_sc_001_four_cases() -> None:
    assert BY_ID["IRC-SP84-SC-001"].threshold["min_speed_kmh"] == 80.0
    sharp = [RangeRow(start=131200, end=131600, length_m=400.0, width="", total_m=None, remark="")]
    # 1. Pass (>= 80 km/h)
    f_pass = _empty_facts()
    f_pass.sharp_curves = sharp
    rows_pass = [{"curve": Curve("SC1", "Curve", 400.0, 300.0, "", 200.0, 85.0), "row": 2, "sheet": "HCR Data", "start_m": 131250, "end_m": 131550}]
    assert run_engine_c(f_pass, curve_rows=rows_pass) == []
    # 2. Boundary (exact 80.0 km/h passes)
    rows_bound = [{"curve": Curve("SC1", "Curve", 400.0, 300.0, "", 200.0, 80.0), "row": 2, "sheet": "HCR Data", "start_m": 131250, "end_m": 131550}]
    assert run_engine_c(f_pass, curve_rows=rows_bound) == []
    # 3. Violate (overlapping sharp curve at 65 km/h)
    rows_viol = [{"curve": Curve("SC1", "Curve", 400.0, 300.0, "", 200.0, 65.0), "row": 2, "sheet": "HCR Data", "start_m": 131250, "end_m": 131550}]
    res = run_engine_c(f_pass, curve_rows=rows_viol)
    assert len(res) == 1 and res[0].rule_id == "IRC-SP84-SC-001"
    # 4. Missing input (no sharp curves)
    f_miss = _empty_facts()
    assert run_engine_c(f_miss, curve_rows=rows_viol) == []
