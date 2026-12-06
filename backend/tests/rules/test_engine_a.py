"""Tests for Engine A: cross-doc cost drift, contamination detection, and pre-link R008."""

from __future__ import annotations

from dpr_auditai.core.nirikshak_bridge import ensure_nirikshak_on_path
from dpr_auditai.engines.engine_a import run_engine_a
from dpr_auditai.extractors.reports import extract_report_cost_and_contamination

ensure_nirikshak_on_path()
from nirikshak.extract.bundle import BundleFacts  # noqa: E402
from nirikshak.ingest.loader import Document, DocumentSet, Page  # noqa: E402


def test_engine_a_xdoc_cost_drift_and_contamination() -> None:
    ds = DocumentSet(root=".", docs=[
        Document(doc_id="main", name="Main Report-R1.pdf", path="main.pdf", page_count=1,
                 pages={1: Page(number=1, text="Table 10-1 Total (A) Rs 840.43 Cr")}),
        Document(doc_id="tcs", name="TCS Schedule.pdf", path="tcs.pdf", page_count=1,
                 pages={1: Page(number=1, text="4-lane to 6-lane configuration in Odisha")}),
    ])
    rep = extract_report_cost_and_contamination(
        ds,
        expected_lane_upgrade="2_TO_4_LANE",
        project_code="NH-753B",
        aux_texts=[("PATSC.pptx", "Slide 1: Bijni to Mandi NH-20")],
    )
    assert rep["report_cost_inr"] == 8_404_300_000.0
    assert len(rep["contamination_hits"]) >= 3

    facts = BundleFacts(ds=ds)
    findings = run_engine_a(
        facts,
        prelink_duplicates=[{
            "structure_type": "VUP",
            "chainage_m": 121325,
            "chainage_basis": "design",
            "side": "LHS",
            "first": {"source": {"doc_name": "Schedule B.pdf", "page": 3, "row": 1}},
            "duplicate": {"source": {"doc_name": "Schedule B.pdf", "page": 3, "row": 2}},
        }],
        boq_total_a=8_403_532_682.16,
        report_cost_inr=rep["report_cost_inr"],
        report_cost_ref=rep["report_cost_ref"],
        contamination_hits=rep["contamination_hits"],
    )
    rule_ids = {f.rule_id for f in findings}
    assert "ENG-A-XDOC-COST-001" in rule_ids
    assert "ENG-A-CONTAM-001" in rule_ids
    assert "ENG-A-SCHED-003" in rule_ids
