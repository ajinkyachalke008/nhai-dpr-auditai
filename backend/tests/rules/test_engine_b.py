"""Tests for Engine B: HAM/EPC utility shifting GST formula & 3-way BOQ classification."""

from __future__ import annotations

from dpr_auditai.core.nirikshak_bridge import ensure_nirikshak_on_path
from dpr_auditai.engines.engine_b import run_engine_b
from dpr_auditai.extractors.boq import BoqAuditPayload

ensure_nirikshak_on_path()
from nirikshak.extract.bundle import BundleFacts, RoadTable, RangeRow  # noqa: E402
from nirikshak.ingest.loader import DocumentSet  # noqa: E402


def test_engine_b_ham_epc_utility_gst_and_three_way_classification() -> None:
    facts = BundleFacts(
        ds=DocumentSet(root=".", docs=[]),
        road_tables={
            "SERVICE_ROAD": RoadTable(
                name="SERVICE_ROAD",
                rows=[RangeRow(start=120000, end=125000, length_m=5000.0, width="7.5", total_m=5000.0, remark="")],
                stated_total=5000.0,
                source_page=6,
            )
        },
    )
    # Clean passing base: Civil=1000, Cess=10 (1%), Utility=200 -> (A)=1210 -> GST=217.80 (18%)
    clean_boq = BoqAuditPayload(
        recap_sheet="RECAP (HAM)",
        sub_estimates=[("Sub 1", 600.0), ("Sub 2", 400.0)],
        stated_total_civil=1000.0,
        labour_cess=10.0,
        utility_shifting=200.0,
        total_a=1210.0,
        gst=217.80,
    )
    assert run_engine_b(facts, clean_boq) == []

    # Trigger all 3 BOQ classifications simultaneously
    dirty_boq = BoqAuditPayload(
        recap_sheet="RECAP (EPC)",
        sub_estimates=[("Sub 1", 600.0), ("Sub 2", 400.0)],
        stated_total_civil=1000.0,
        labour_cess=10.0,
        utility_shifting=200.0,
        total_a=1210.0,
        gst=150.0,  # Wrong GST -> Confirmed arithmetic error
        line_items=[
            {"sheet": "Abs-SR", "row": 4, "desc": "Service Road Construction", "unit": "km", "qty": 12.0, "rate": 100.0, "amount": 1200.0},
            {"sheet": "Abs-Earth", "row": 5, "desc": "Earthwork", "unit": "cum", "qty": 10.0, "rate": 50.0, "amount": 900.0},
        ],
        duplicate_sheet_pairs=[("Minor Bridge", "Minor Bridge (2)")],
    )
    findings = run_engine_b(
        facts,
        dirty_boq,
        formula_errors=[{"workbook": "Cost.xlsx", "sheet": "Abs-Culvert", "row": 8, "col_idx": 4, "error": "#REF!"}],
    )
    classes = {f.boq_classification for f in findings}
    assert classes == {
        "Confirmed arithmetic error",
        "Potential duplicate",
        "Unit/quantity mismatch",
    }
