"""Priority 4 regression tests: cross-document reconciliation, chapter checks, PDF drawings, and BOQ unit counts."""

from __future__ import annotations

from dpr_auditai.core.nirikshak_bridge import ensure_nirikshak_on_path
from dpr_auditai.engines.engine_a import run_engine_a
from dpr_auditai.engines.engine_b import run_engine_b
from dpr_auditai.extractors.boq import BoqAuditPayload
from dpr_auditai.extractors.reports import (
    extract_pdf_drawing_callouts,
    extract_traffic_and_pavement_facts,
)

ensure_nirikshak_on_path()
from nirikshak.extract.bundle import BundleFacts, RangeRow, RoadTable, Structure  # noqa: E402
from nirikshak.ingest.loader import Document, DocumentSet, Page  # noqa: E402
from nirikshak.models import SourceRef  # noqa: E402


def _sched_src(doc_name: str, page: int, row: int, quote: str) -> SourceRef:
    return SourceRef(doc_id=doc_name.lower().replace(" ", "_"), doc_name=doc_name, page=page, row=row, section="Structure Table", quote=quote)


def test_eng_a_xdoc_sched_manual_and_conflict() -> None:
    ds = DocumentSet(root=".", docs=[])
    sa = Structure(
        kind="MINOR_BRIDGE",
        chainage=121_300,
        basis="existing",
        source=_sched_src("Schedule A.pdf", 2, 1, "Minor Bridge @ 121+300"),
    )
    sb_conflict = Structure(
        kind="BOX_CULVERT",
        chainage=121_310,
        basis="design",
        source=_sched_src("Schedule B.pdf", 4, 1, "Box Culvert @ 121+310"),
    )
    sb_match = Structure(
        kind="MINOR_BRIDGE",
        chainage=121_300,
        basis="design",
        source=_sched_src("Schedule B.pdf", 4, 1, "Minor Bridge @ 121+300"),
    )

    # Case A: Appendix A-IV empty -> transparent manual-verification advisory + NOT VERIFIABLE
    outcomes_manual: dict[str, dict] = {}
    findings_manual = run_engine_a(
        BundleFacts(ds=ds, structures_existing=[sa], structures_design=[sb_conflict], appendix_a4_empty=True),
        outcomes_out=outcomes_manual,
    )
    xdoc_manual = [f for f in findings_manual if f.rule_id == "ENG-A-XDOC-SCHED-001"]
    assert len(xdoc_manual) == 1
    assert xdoc_manual[0].force_manual_verification is True
    assert len(xdoc_manual[0].evidence) == 2
    assert outcomes_manual["ENG-A-XDOC-SCHED-001"]["status"] == "NOT VERIFIABLE"

    # Case B: Appendix A-IV populated, incompatible types at same chainage -> FAIL with dual evidence
    outcomes_fail: dict[str, dict] = {}
    findings_fail = run_engine_a(
        BundleFacts(ds=ds, structures_existing=[sa], structures_design=[sb_conflict], appendix_a4_empty=False),
        outcomes_out=outcomes_fail,
    )
    xdoc_fail = [f for f in findings_fail if f.rule_id == "ENG-A-XDOC-SCHED-001"]
    assert len(xdoc_fail) == 1
    assert xdoc_fail[0].force_manual_verification is False
    assert {e.document_name for e in xdoc_fail[0].evidence} == {"Schedule A.pdf", "Schedule B.pdf"}
    assert outcomes_fail["ENG-A-XDOC-SCHED-001"]["status"] == "FAIL"

    # Case C: Matching structures -> PASS
    outcomes_pass: dict[str, dict] = {}
    findings_pass = run_engine_a(
        BundleFacts(ds=ds, structures_existing=[sa], structures_design=[sb_match], appendix_a4_empty=False),
        outcomes_out=outcomes_pass,
    )
    assert not [f for f in findings_pass if f.rule_id == "ENG-A-XDOC-SCHED-001"]
    assert outcomes_pass["ENG-A-XDOC-SCHED-001"]["status"] == "PASS"


def test_eng_a_xdoc_chap_mismatch_clean_and_unparseable() -> None:
    # Mismatch length + lane config
    ds_dirty = DocumentSet(root=".", docs=[
        Document(
            doc_id="traf",
            name="Traffic Survey Report.pdf",
            path="traf.pdf",
            page_count=1,
            pages={1: Page(number=1, text="Total length of the highway is 45.20 km. Proposed 4-lane to 6-lane.")},
        )
    ])
    chap_dirty = extract_traffic_and_pavement_facts(ds_dirty)
    outcomes_fail: dict[str, dict] = {}
    findings_fail = run_engine_a(
        BundleFacts(ds=ds_dirty, design_length_km=28.5),
        chapter_facts=chap_dirty,
        expected_lane_upgrade="2_TO_4_LANE",
        outcomes_out=outcomes_fail,
    )
    chap_findings = [f for f in findings_fail if f.rule_id == "ENG-A-XDOC-CHAP-001"]
    assert len(chap_findings) == 2
    assert outcomes_fail["ENG-A-XDOC-CHAP-001"]["status"] == "FAIL"

    # Clean match
    ds_clean = DocumentSet(root=".", docs=[
        Document(
            doc_id="pav",
            name="Pavement Design Report.pdf",
            path="pav.pdf",
            page_count=1,
            pages={1: Page(number=1, text="Project length 28.40 km. Proposed 2-lane to 4-lane with Subgrade CBR 8%.")},
        )
    ])
    chap_clean = extract_traffic_and_pavement_facts(ds_clean)
    outcomes_pass: dict[str, dict] = {}
    findings_pass = run_engine_a(
        BundleFacts(ds=ds_clean, design_length_km=28.5),
        chapter_facts=chap_clean,
        expected_lane_upgrade="2_TO_4_LANE",
        outcomes_out=outcomes_pass,
    )
    assert not [f for f in findings_pass if f.rule_id == "ENG-A-XDOC-CHAP-001"]
    assert outcomes_pass["ENG-A-XDOC-CHAP-001"]["status"] == "PASS"

    # Unparseable readable PDF -> force_manual_verification & NOT VERIFIABLE
    ds_unparsed = DocumentSet(root=".", docs=[
        Document(
            doc_id="pav_scan",
            name="Pavement Design Report.pdf",
            path="pav_scan.pdf",
            page_count=5,
            kind="text",
            pages={1: Page(number=1, text="General introductory notes without numeric chapter summary.")},
        )
    ])
    chap_unparsed = extract_traffic_and_pavement_facts(ds_unparsed)
    outcomes_manual: dict[str, dict] = {}
    findings_manual = run_engine_a(
        BundleFacts(ds=ds_unparsed, design_length_km=28.5),
        chapter_facts=chap_unparsed,
        outcomes_out=outcomes_manual,
    )
    chap_man = [f for f in findings_manual if f.rule_id == "ENG-A-XDOC-CHAP-001"]
    assert len(chap_man) == 1
    assert chap_man[0].force_manual_verification is True
    assert outcomes_manual["ENG-A-XDOC-CHAP-001"]["status"] == "NOT VERIFIABLE"


def test_eng_a_pdf_drawing_callouts_and_lazy_manual_fallback() -> None:
    sched_struct = Structure(
        kind="VUP",
        chainage=120_500,
        basis="design",
        source=_sched_src("Schedule B.pdf", 3, 1, "VUP @ 120+500"),
    )

    # Vector drawing with unscheduled structure callout @ 124+500 -> FAIL
    ds_mismatch = DocumentSet(root=".", docs=[
        Document(
            doc_id="drw1",
            name="Plan_Profile_Sheet.pdf",
            path="pp.pdf",
            page_count=2,
            kind="drawing",
            pages={
                1: Page(
                    number=1,
                    text="Proposed VUP at Km 124+500",
                    blocks=[{"text": "Proposed VUP at Km 124+500", "bbox": [10.0, 20.0, 110.0, 40.0]}],
                )
            },
        )
    ])
    pdr_mismatch = extract_pdf_drawing_callouts(ds_mismatch)
    out_fail: dict[str, dict] = {}
    f_fail = run_engine_a(
        BundleFacts(ds=ds_mismatch, structures_design=[sched_struct]),
        pdf_drawing_results=pdr_mismatch,
        outcomes_out=out_fail,
    )
    cad_fail = [f for f in f_fail if f.rule_id == "ENG-A-CAD-001"]
    assert len(cad_fail) == 1
    assert cad_fail[0].chainage_m == 124_500
    assert cad_fail[0].evidence[0].bbox == (10.0, 20.0, 110.0, 40.0)
    assert out_fail["ENG-A-CAD-001"]["status"] == "FAIL"

    # Vector drawing matching Schedule within 250 m -> PASS
    ds_match = DocumentSet(root=".", docs=[
        Document(
            doc_id="drw2",
            name="Plan_Profile_Sheet.pdf",
            path="pp.pdf",
            page_count=2,
            kind="drawing",
            pages={
                1: Page(
                    number=1,
                    text="Proposed VUP at Km 120+520",
                    blocks=[{"text": "Proposed VUP at Km 120+520", "bbox": [12.0, 24.0, 120.0, 42.0]}],
                )
            },
        )
    ])
    pdr_match = extract_pdf_drawing_callouts(ds_match)
    out_pass: dict[str, dict] = {}
    f_pass = run_engine_a(
        BundleFacts(ds=ds_match, structures_design=[sched_struct]),
        pdf_drawing_results=pdr_match,
        outcomes_out=out_pass,
    )
    assert not [f for f in f_pass if f.rule_id == "ENG-A-CAD-001"]
    assert out_pass["ENG-A-CAD-001"]["status"] == "PASS"

    # Large lazy drawing -> force_manual_verification + NOT VERIFIABLE
    class _Meta:
        large_drawing_lazy = True

    pdr_lazy = extract_pdf_drawing_callouts(ds_mismatch, pdf_metas={"drw1": _Meta()})
    out_lazy: dict[str, dict] = {}
    f_lazy = run_engine_a(
        BundleFacts(ds=ds_mismatch, structures_design=[sched_struct]),
        pdf_drawing_results=pdr_lazy,
        outcomes_out=out_lazy,
    )
    cad_lazy = [f for f in f_lazy if f.rule_id == "ENG-A-CAD-001"]
    assert len(cad_lazy) == 1
    assert cad_lazy[0].force_manual_verification is True
    assert out_lazy["ENG-A-CAD-001"]["status"] == "NOT VERIFIABLE"


def test_eng_b_boq_structure_count_and_slip_road_reconciliation() -> None:
    ds = DocumentSet(root=".", docs=[])
    vups = [
        Structure(kind="VUP", chainage=110_000 + i * 5000, basis="design", source=_sched_src("Schedule B.pdf", 5, i + 1, f"VUP #{i+1}"))
        for i in range(3)
    ]
    facts = BundleFacts(
        ds=ds,
        structures_design=vups,
        road_tables={
            "SLIP_ROAD": RoadTable(
                name="SLIP_ROAD",
                rows=[RangeRow(start=110000, end=112000, length_m=2000.0, width="7.0", total_m=2000.0, remark="")],
                stated_total=2000.0,
                source_page=7,
            )
        },
    )
    boq = BoqAuditPayload(
        recap_sheet="RECAP (HAM)",
        sub_estimates=[("Sub 1", 100.0)],
        stated_total_civil=100.0,
        labour_cess=1.0,
        utility_shifting=0.0,
        total_a=101.0,
        gst=18.18,
        line_items=[
            {"sheet": "Abs-VUP", "row": 12, "desc": "Construction of Vehicular Underpass (VUP)", "unit": "Nos", "qty": 2.0, "rate": 50.0, "amount": 100.0},
            {"sheet": "Abs-SR", "row": 4, "desc": "Slip Road Construction", "unit": "km", "qty": 4.5, "rate": 10.0, "amount": 45.0},
        ],
    )
    outcomes: dict[str, dict] = {}
    findings = run_engine_b(facts, boq, cost_doc_name="Cost_Estimate.xlsx", outcomes_out=outcomes)
    unit_findings = [f for f in findings if f.rule_id == "ENG-B-UNIT-001"]
    assert len(unit_findings) == 2
    assert all(len(f.evidence) == 2 for f in unit_findings)
    assert any("VUP" in f.title for f in unit_findings)
    assert any("Slip road" in f.title for f in unit_findings)
    assert outcomes["ENG-B-UNIT-001"]["status"] == "FAIL"
