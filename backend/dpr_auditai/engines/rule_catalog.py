"""Canonical RuleMetadata catalog across Engines A, B, and C (Improvement 6)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.schemas import RuleMetadata
from ..db.models import RuleDefinition

RULE_CATALOG: list[RuleMetadata] = [
    RuleMetadata(rule_id="ENG-A-COMP-001", legacy_rule_id="R001", engine="A", title="Chainage correspondence appendix is empty", irc_morth_document="NHAI Model Concession Agreement", exact_clause="Schedule-A Annex-III / Appendix A-IV", edition="2019", unit="presence", threshold={"expected_rows_min": 1}, severity="Major"),
    RuleMetadata(rule_id="ENG-A-COMP-002", legacy_rule_id="R002", engine="A", title="Required schedule set is incomplete", irc_morth_document="NHAI Model Concession Agreement", exact_clause="Schedules A, B, C, D", edition="2019", unit="count", threshold={"required_count": 4}, severity="Major"),
    RuleMetadata(rule_id="ENG-A-COMP-003", legacy_rule_id="R016", engine="A", title="Clearance requirement omits a built structure class", irc_morth_document="Schedule-B", exact_clause="§2.6.2", edition="DPR", unit="m", threshold={"spec_required": True}, severity="Major"),
    RuleMetadata(rule_id="ENG-A-SCHED-001", legacy_rule_id="R006", engine="A", title="Structure inventory does not match stated count", irc_morth_document="Schedule-A", exact_clause="Annex-I Summary vs Inventory", edition="DPR", unit="count", threshold={"abs_tol": 0}, severity="Major"),
    RuleMetadata(rule_id="ENG-A-SCHED-002", legacy_rule_id="R007", engine="A", title="Structure lies outside project extent", irc_morth_document="Schedule-A / Schedule-B", exact_clause="§1.1 Project Extent", edition="DPR", unit="m", threshold={"inside_extent": True}, severity="Major"),
    RuleMetadata(rule_id="ENG-A-SCHED-003", legacy_rule_id="R008", engine="A", title="Duplicate structure chainage within a schedule", irc_morth_document="Schedule-A / Schedule-B", exact_clause="Structure Inventory", edition="DPR", unit="count", threshold={"max_per_chainage_side": 1}, severity="Major"),
    RuleMetadata(rule_id="ENG-A-SCHED-004", legacy_rule_id="R009", engine="A", title="Underpass clearance or span below stated requirement", irc_morth_document="Schedule-B", exact_clause="§2.6.2", edition="DPR", unit="m", threshold={"min_clearance": "spec"}, severity="Major"),
    RuleMetadata(rule_id="ENG-A-SCHED-005", legacy_rule_id="R010", engine="A", title="Span arrangement does not equal stated total length", irc_morth_document="Schedule-B", exact_clause="§2.6.6 Flyovers", edition="DPR", unit="m", threshold={"abs_tol": 0.5}, severity="Critical"),
    RuleMetadata(rule_id="ENG-A-CONS-001", legacy_rule_id="R012", engine="A", title="Two-laning manual cited for a four-laning project", irc_morth_document="IRC:SP:84-2019 vs IRC:SP:73-2018", exact_clause="Schedule-D Clause 2(a)", edition="2019", unit="code", threshold={"expected_manual": "IRC:SP:84-2019"}, severity="Major"),
    RuleMetadata(rule_id="ENG-A-CONS-002", legacy_rule_id="R013", engine="A", title="Design and existing lengths are not reconciled", irc_morth_document="Schedule-A / Schedule-B", exact_clause="Annex-I §1", edition="DPR", unit="km", threshold={"abs_tol_km": 0.005}, severity="Advisory"),
    RuleMetadata(rule_id="ENG-A-CONS-003", legacy_rule_id="R014", engine="A", title="Same structure class has unexplained width variation", irc_morth_document="Schedule-B", exact_clause="§2.6.5 Underpass Widths", edition="DPR", unit="m", threshold={"max_spread_m": 10.0}, severity="Minor"),
    RuleMetadata(rule_id="ENG-A-CONS-004", legacy_rule_id="R018", engine="A", title="TCS schedule does not cover the full project extent", irc_morth_document="Schedule-B / TCS Schedule", exact_clause="§1.1 Typical Cross Section", edition="DPR", unit="m", threshold={"uncovered_gap_m": 0}, severity="Major"),
    RuleMetadata(rule_id="ENG-A-XDOC-COST-001", legacy_rule_id=None, engine="A", title="Main Report cost disagrees with Cost Estimate Recap", irc_morth_document="Main DPR Report vs Cost Estimate", exact_clause="Table 10-1 vs Recap (A)", edition="DPR", unit="INR", threshold={"rel_tol": 0.0001}, severity="Major"),
    RuleMetadata(rule_id="ENG-A-CONTAM-001", legacy_rule_id=None, engine="A", title="Stale project/corridor or lane-config contamination detected", irc_morth_document="DPR Bundle Cross-Doc Consistency", exact_clause="Project Identity / Lane Config", edition="DPR", unit="presence", threshold={"contamination_hits": 0}, severity="Major"),
    RuleMetadata(rule_id="ENG-A-CAD-001", legacy_rule_id=None, engine="A", title="CAD / PDF drawing structure annotations mismatch Schedule-A/B", irc_morth_document="Schedule-A/B vs Uploaded DXF / PDF GAD", exact_clause="Drawing & Schedule Correspondence", edition="DPR", unit="count", threshold={"tolerance_m": 250}, severity="Major"),
    RuleMetadata(rule_id="ENG-A-XDOC-SCHED-001", legacy_rule_id=None, engine="A", title="Schedule-A existing vs Schedule-B design structure reconciliation", irc_morth_document="Schedule-A vs Schedule-B", exact_clause="Existing vs Design Structure Inventory", edition="DPR", unit="count", threshold={"tolerance_m": 50}, severity="Major"),
    RuleMetadata(rule_id="ENG-A-XDOC-CHAP-001", legacy_rule_id=None, engine="A", title="Technical schedule vs Traffic / Pavement design chapter consistency", irc_morth_document="Schedule-A/B vs Traffic & Pavement Reports", exact_clause="Project Length & Lane Configuration Consistency", edition="DPR", unit="km", threshold={"abs_tol_km": 0.5}, severity="Major"),
    RuleMetadata(rule_id="ENG-B-ARITH-001", legacy_rule_id="R003", engine="B", title="Cost sub-estimates do not sum to stated civil cost", irc_morth_document="MoRTH Standard Cost Estimate", exact_clause="Recapitulation Civil Cost", edition="2024", unit="INR", threshold={"abs_tol": 1.0}, severity="Critical"),
    RuleMetadata(rule_id="ENG-B-ARITH-002", legacy_rule_id="R004", engine="B", title="Labour cess is not 1.00% of civil cost", irc_morth_document="Building & Other Construction Workers Cess", exact_clause="Recapitulation Cess @ 1%", edition="2024", unit="INR", threshold={"rate": 0.01, "rel_tol": 0.001}, severity="Major"),
    RuleMetadata(rule_id="ENG-B-ARITH-003", legacy_rule_id="R005", engine="B", title="GST is not 18.00% of cess-inclusive & utility base (A)", irc_morth_document="CGST/SGST Highway Works Rate", exact_clause="Recapitulation GST @ 18%", edition="2024", unit="INR", threshold={"rate": 0.18, "rel_tol": 0.001}, severity="Major"),
    RuleMetadata(rule_id="ENG-B-ARITH-004", legacy_rule_id="R017", engine="B", title="Road length table does not sum to stated total", irc_morth_document="Schedule-B", exact_clause="§2.7 Service/Slip/Separator", edition="DPR", unit="m", threshold={"abs_tol": 0.5}, severity="Critical"),
    RuleMetadata(rule_id="ENG-B-FORMULA-001", legacy_rule_id=None, engine="B", title="Cost workbook contains broken Excel formula errors or Qty*Rate mismatch", irc_morth_document="MoRTH BOQ Abstract Integrity", exact_clause="Workbook Formula & Arithmetic Check", edition="2024", unit="INR", threshold={"formula_errors": 0, "rel_tol": 0.001}, severity="Critical"),
    RuleMetadata(rule_id="ENG-B-DUP-001", legacy_rule_id=None, engine="B", title="Potential duplicate BOQ sheet or line item", irc_morth_document="MoRTH BOQ Abstract Integrity", exact_clause="Sheet & Line-Item Deduplication", edition="2024", unit="count", threshold={"duplicate_candidates": 0}, severity="Major"),
    RuleMetadata(rule_id="ENG-B-UNIT-001", legacy_rule_id=None, engine="B", title="BOQ unit or quantity mismatches technical schedule", irc_morth_document="Schedule vs BOQ Abstract", exact_clause="Quantity & Unit Reconciliation", edition="2024", unit="count", threshold={"abs_tol": 0}, severity="Major"),
    RuleMetadata(
        rule_id="IRC-SP84-HC-001",
        legacy_rule_id="R011",
        engine="C",
        title="Horizontal curve radius below IRC minimum",
        irc_morth_document="IRC:SP:84-2019",
        exact_clause="Clause 2.9.4 / Table 2.6 & Clause 2.2 / Table 2.1",
        edition="2019",
        applicability_conditions={
            "lane_upgrade": ["2_TO_4_LANE", "4_TO_6_LANE"],
            "speeds_kmh": [40, 60, 80, 100],
            "terrain_classes": ["plain_rolling", "mountainous_steep"],
        },
        unit="m",
        threshold={
            "operator": ">=",
            "table_min_radius_m": {"100": 400.0, "80": 250.0, "60": 150.0, "40": 75.0},
            "unit": "m",
        },
        severity="Critical",
    ),
    RuleMetadata(
        rule_id="IRC-SP84-VC-001",
        legacy_rule_id="R015",
        engine="C",
        title="Vertical curve K value below IRC minimum",
        irc_morth_document="IRC:SP:84-2019 & IRC:SP:23-1983",
        exact_clause="IRC:SP:84-2019 Clause 2.9.5 / Table 2.7 & IRC:SP:23 Crest/Sag Formula",
        edition="2019 / 1983",
        applicability_conditions={
            "lane_upgrade": ["2_TO_4_LANE", "4_TO_6_LANE"],
            "speeds_kmh": [40, 60, 80, 100],
            "curve_types": ["crest", "sag"],
            "sight_criteria": ["SSD", "ISD"],
        },
        unit="m/%",
        threshold={
            "operator": ">=",
            "ssd_table_m": {"100": 180.0, "80": 130.0, "60": 90.0, "40": 45.0},
            "isd_table_m": {"100": 360.0, "80": 260.0, "60": 180.0, "40": 90.0},
            "crest_ssd_formula": "S^2 / 440",
            "crest_isd_formula": "S^2 / 960",
            "sag_hsd_formula": "S^2 / (150 + 3.5*S)",
            "unit": "m/%",
        },
        severity="Major",
    ),
    RuleMetadata(
        rule_id="IRC-SP84-SC-001",
        legacy_rule_id="R019",
        engine="C",
        title="Sharp curve not demonstrably improved to >= 80 km/h",
        irc_morth_document="IRC:SP:84-2019",
        exact_clause="Clause 2.2 / Table 2.1 (Min Design Speed) & Schedule-B §2.3",
        edition="2019",
        applicability_conditions={
            "terrain": "plain_rolling",
            "lane_upgrade": ["2_TO_4_LANE", "4_TO_6_LANE"],
            "requires_sharp_curve_schedule": True,
        },
        unit="km/h",
        threshold={"operator": ">=", "min_speed_kmh": 80.0, "unit": "km/h"},
        severity="Advisory",
    ),
]

BY_ID: dict[str, RuleMetadata] = {r.rule_id: r for r in RULE_CATALOG}
LEGACY_TO_CANONICAL: dict[str, str] = {r.legacy_rule_id: r.rule_id for r in RULE_CATALOG if r.legacy_rule_id}


async def seed_rule_definitions(db: AsyncSession) -> None:
    existing = {
        r.rule_id: r
        for r in (await db.execute(select(RuleDefinition))).scalars().all()
    }
    for meta in RULE_CATALOG:
        if meta.rule_id in existing:
            continue
        db.add(RuleDefinition(
            rule_id=meta.rule_id,
            legacy_rule_id=meta.legacy_rule_id,
            engine=meta.engine,
            title=meta.title,
            irc_morth_document=meta.irc_morth_document,
            exact_clause=meta.exact_clause,
            edition=meta.edition,
            applicability_conditions=meta.applicability_conditions,
            unit=meta.unit,
            threshold=meta.threshold,
            severity=meta.severity,
            expert_verification_status=meta.expert_verification_status,
        ))
    await db.flush()
