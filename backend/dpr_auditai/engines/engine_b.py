"""Engine B — Safer BOQ & Cost Integrity with mandatory 3-way classification (Improvement 5)."""

from __future__ import annotations

import uuid
from typing import Any, Optional

from ..core.nirikshak_bridge import ensure_nirikshak_on_path
from ..core.schemas import SevenPointEvidence
from ..extractors.boq import BoqAuditPayload
from .engine_a import CandidateFinding, _set_outcome

ensure_nirikshak_on_path()
from nirikshak.extract.bundle import BundleFacts  # noqa: E402


def run_engine_b(
    facts: BundleFacts,
    boq: BoqAuditPayload,
    *,
    cost_doc_name: str = "Cost Estimate.xlsx",
    formula_errors: Optional[list[dict[str, Any]]] = None,
    has_workbooks: Optional[bool] = None,
    outcomes_out: Optional[dict[str, dict[str, Any]]] = None,
) -> list[CandidateFinding]:
    """Run BOQ arithmetic, cess/GST with Utility Shifting in (A), formula errors, duplicates, and unit mismatches."""
    findings: list[CandidateFinding] = []
    sheet = boq.recap_sheet or "RECAP"

    # 1. R003 / ENG-B-ARITH-001: Sub-estimates sum == stated_total_civil
    if boq.sub_estimates and boq.stated_total_civil is not None:
        summed = sum(v for _, v in boq.sub_estimates)
        diff = summed - boq.stated_total_civil
        if abs(diff) > 1.0:
            findings.append(CandidateFinding(
                rule_id="ENG-B-ARITH-001",
                engine="B",
                severity="Critical",
                boq_classification="Confirmed arithmetic error",
                title="Sub-estimate total does not equal stated civil cost",
                finding_text=f"{len(boq.sub_estimates)} sub-estimates sum to Rs {summed:,.2f} vs stated Rs {boq.stated_total_civil:,.2f}.",
                evidence=[SevenPointEvidence(
                    document_id=uuid.uuid5(uuid.NAMESPACE_DNS, cost_doc_name),
                    document_name=cost_doc_name,
                    page=None,
                    sheet_name=sheet,
                    row=0,
                    value=summed,
                    table_or_element_ref=sheet,
                    unit="INR",
                    comparison_pair={"observed": summed, "expected_or_counterpart": boq.stated_total_civil},
                    tolerance={"abs_tol": 1.0, "rule_operator": "=="},
                    verification_mode="numeric_match",
                    quote=f"Sum={summed:,.2f} vs Stated={boq.stated_total_civil:,.2f}",
                )],
                doc_type="boq",
                suggested_action="Reconcile recapitulation sub-estimate sums.",
            ))
            _set_outcome(outcomes_out, "ENG-B-ARITH-001", "FAIL", checked=len(boq.sub_estimates), observations_count=1)
        else:
            _set_outcome(outcomes_out, "ENG-B-ARITH-001", "PASS", checked=len(boq.sub_estimates))
    else:
        _set_outcome(outcomes_out, "ENG-B-ARITH-001", "NOT VERIFIABLE", checked=0, reason="Recap sub-estimates or stated civil cost unavailable")

    # 2. R004 / ENG-B-ARITH-002: Labour Cess == 1% of stated_total_civil
    if boq.labour_cess is not None and boq.stated_total_civil is not None:
        expected_cess = boq.stated_total_civil * 0.01
        if abs(boq.labour_cess - expected_cess) > max(1.0, expected_cess * 0.001):
            findings.append(CandidateFinding(
                rule_id="ENG-B-ARITH-002",
                engine="B",
                severity="Major",
                boq_classification="Confirmed arithmetic error",
                title="Labour cess is not 1.00% of civil cost",
                finding_text=f"Stated labour cess Rs {boq.labour_cess:,.2f} vs expected 1% (Rs {expected_cess:,.2f}).",
                evidence=[SevenPointEvidence(
                    document_id=uuid.uuid5(uuid.NAMESPACE_DNS, cost_doc_name),
                    document_name=cost_doc_name,
                    page=None,
                    sheet_name=sheet,
                    row=0,
                    value=boq.labour_cess,
                    table_or_element_ref=sheet,
                    unit="INR",
                    comparison_pair={"observed": boq.labour_cess, "expected_or_counterpart": expected_cess},
                    tolerance={"rel_tol": 0.001, "rule_operator": "=="},
                    verification_mode="numeric_match",
                    quote=f"Labour Cess={boq.labour_cess:,.2f} vs expected 1%={expected_cess:,.2f}",
                )],
                doc_type="boq",
                suggested_action="Recompute Labour Cess at 1% of civil cost.",
            ))
            _set_outcome(outcomes_out, "ENG-B-ARITH-002", "FAIL", checked=1, observations_count=1)
        else:
            _set_outcome(outcomes_out, "ENG-B-ARITH-002", "PASS", checked=1)
    else:
        _set_outcome(outcomes_out, "ENG-B-ARITH-002", "NOT VERIFIABLE", checked=0, reason="Labour cess or civil cost unavailable")

    # 3. R005 / ENG-B-ARITH-003: GST == 18% of (Civil + Cess + Utility Shifting Excl GST)
    gst_checked = False
    gst_failed = False
    if boq.gst is not None:
        base_a = boq.total_a
        if base_a is None and boq.stated_total_civil is not None and boq.labour_cess is not None:
            base_a = boq.stated_total_civil + boq.labour_cess + (boq.utility_shifting or 0.0)
        if base_a is not None:
            gst_checked = True
            expected_gst = base_a * 0.18
            if abs(boq.gst - expected_gst) > max(1.0, expected_gst * 0.001):
                gst_failed = True
                findings.append(CandidateFinding(
                    rule_id="ENG-B-ARITH-003",
                    engine="B",
                    severity="Major",
                    boq_classification="Confirmed arithmetic error",
                    title="GST is not 18.00% of base (A)",
                    finding_text=f"Stated GST Rs {boq.gst:,.2f} vs 18% of (A) Rs {base_a:,.2f} (expected Rs {expected_gst:,.2f}).",
                    evidence=[SevenPointEvidence(
                        document_id=uuid.uuid5(uuid.NAMESPACE_DNS, cost_doc_name),
                        document_name=cost_doc_name,
                        page=None,
                        sheet_name=sheet,
                        row=0,
                        value=boq.gst,
                        table_or_element_ref=sheet,
                        unit="INR",
                        comparison_pair={"observed": boq.gst, "expected_or_counterpart": expected_gst},
                        tolerance={"rel_tol": 0.001, "rule_operator": "=="},
                        verification_mode="numeric_match",
                        quote=f"GST={boq.gst:,.2f} vs 18% of {base_a:,.2f}={expected_gst:,.2f}",
                    )],
                    doc_type="boq",
                    suggested_action="Recompute GST at 18% on cess- and utility-inclusive base (A).",
                ))
    if gst_checked:
        _set_outcome(outcomes_out, "ENG-B-ARITH-003", "FAIL" if gst_failed else "PASS", checked=1, observations_count=1 if gst_failed else 0)
    else:
        _set_outcome(outcomes_out, "ENG-B-ARITH-003", "NOT VERIFIABLE", checked=0, reason="GST or cost base (A) unavailable")

    # 4. R017 / ENG-B-ARITH-004: Road length tables
    road_checked = 0
    road_failed = 0
    for kind, rt in facts.road_tables.items():
        if rt.stated_total is not None and rt.rows:
            road_checked += 1
            if abs(rt.summed_total - rt.stated_total) > 0.5:
                road_failed += 1
                r0 = rt.rows[0].source
                findings.append(CandidateFinding(
                    rule_id="ENG-B-ARITH-004",
                    engine="B",
                    severity="Critical",
                    boq_classification="Confirmed arithmetic error",
                    title=f"{kind.replace('_', ' ').title()} lengths do not sum to stated total",
                    finding_text=f"Summed {rt.summed_total:,.2f} m vs stated {rt.stated_total:,.2f} m.",
                    evidence=[SevenPointEvidence(
                        document_id=uuid.uuid5(uuid.NAMESPACE_DNS, r0.doc_name if r0 else "Schedule B"),
                        document_name=r0.doc_name if r0 else "Schedule B",
                        page=r0.page if r0 else 1,
                        row=r0.row if r0 else 0,
                        value=rt.summed_total,
                        table_or_element_ref=(r0.table if r0 and r0.table else kind),
                        unit="m",
                        comparison_pair={"observed": rt.summed_total, "expected_or_counterpart": rt.stated_total},
                        tolerance={"abs_tol": 0.5, "rule_operator": "=="},
                        verification_mode="numeric_match",
                        bbox=tuple(r0.bbox) if r0 and r0.bbox else None,
                        quote=f"{kind}: summed={rt.summed_total:,.2f} vs stated={rt.stated_total:,.2f}",
                    )],
                    doc_type="schedule_b",
                    suggested_action="Correct road length table entries or stated total.",
                ))
    if road_checked > 0:
        _set_outcome(outcomes_out, "ENG-B-ARITH-004", "FAIL" if road_failed else "PASS", checked=road_checked, observations_count=road_failed)
    else:
        _set_outcome(outcomes_out, "ENG-B-ARITH-004", "NOT VERIFIABLE", checked=0, reason="Schedule-B road length tables with stated totals unavailable")

    # 5. Excel formula errors (#REF!, #DIV/0!, #VALUE!, #N/A) & Qty*Rate != Amount
    formula_failed = 0
    for ferr in (formula_errors or []):
        formula_failed += 1
        findings.append(CandidateFinding(
            rule_id="ENG-B-FORMULA-001",
            engine="B",
            severity="Critical",
            boq_classification="Confirmed arithmetic error",
            title=f"Broken formula token ({ferr['error']}) in {ferr['sheet']}",
            finding_text=f"Cell at row {ferr['row']}, col {ferr['col_idx'] + 1} in '{ferr['sheet']}' evaluates to {ferr['error']}.",
            evidence=[SevenPointEvidence(
                document_id=uuid.uuid5(uuid.NAMESPACE_DNS, ferr["workbook"]),
                document_name=ferr["workbook"],
                page=None,
                sheet_name=ferr["sheet"],
                row=ferr["row"],
                value=ferr["error"],
                table_or_element_ref=f"{ferr['sheet']}!R{ferr['row']}C{ferr['col_idx'] + 1}",
                unit="code",
                comparison_pair={"observed": ferr["error"], "expected_or_counterpart": "valid numeric formula"},
                tolerance={"rule_operator": "absent"},
                verification_mode="numeric_match",
                quote=f"{ferr['sheet']} row {ferr['row']}: {ferr['error']}",
            )],
            doc_type="boq",
            suggested_action="Fix the broken Excel formula reference before cost lock.",
        ))

    line_checked = 0
    for item in boq.line_items:
        qty, rate, amt = item.get("qty"), item.get("rate"), item.get("amount")
        if qty is not None and rate is not None and amt is not None:
            line_checked += 1
            expected = qty * rate
            if abs(expected - amt) > max(1.0, 0.001 * abs(expected)):
                formula_failed += 1
                findings.append(CandidateFinding(
                    rule_id="ENG-B-FORMULA-001",
                    engine="B",
                    severity="Critical",
                    boq_classification="Confirmed arithmetic error",
                    title=f"BOQ arithmetic mismatch on '{item['desc'][:60]}'",
                    finding_text=f"Qty ({qty}) x Rate ({rate}) = Rs {expected:,.2f}, but stated Amount is Rs {amt:,.2f}.",
                    evidence=[SevenPointEvidence(
                        document_id=uuid.uuid5(uuid.NAMESPACE_DNS, cost_doc_name),
                        document_name=cost_doc_name,
                        page=None,
                        sheet_name=item["sheet"],
                        row=item["row"],
                        value=amt,
                        table_or_element_ref=f"{item['sheet']} row {item['row']}",
                        unit="INR",
                        comparison_pair={"observed": amt, "expected_or_counterpart": expected},
                        tolerance={"rel_tol": 0.001, "rule_operator": "=="},
                        verification_mode="numeric_match",
                        quote=f"{item['desc']}: {qty} x {rate} != {amt}",
                    )],
                    doc_type="boq",
                    suggested_action="Correct the line-item product formula.",
                ))

    workbook_present = bool(has_workbooks) if has_workbooks is not None else bool(boq.recap_sheet or boq.line_items or formula_errors)
    if line_checked > 0 or formula_failed > 0 or workbook_present:
        _set_outcome(
            outcomes_out,
            "ENG-B-FORMULA-001",
            "FAIL" if formula_failed else "PASS",
            checked=max(line_checked, formula_failed, 1),
            observations_count=formula_failed,
        )
    else:
        _set_outcome(outcomes_out, "ENG-B-FORMULA-001", "NOT VERIFIABLE", checked=0, reason="No Excel BOQ workbook or line items loaded")

    # 6. Potential duplicate sheets / BOQ items (ENG-B-DUP-001)
    for s1, s2 in boq.duplicate_sheet_pairs:
        findings.append(CandidateFinding(
            rule_id="ENG-B-DUP-001",
            engine="B",
            severity="Major",
            boq_classification="Potential duplicate",
            title=f"Potential duplicate BOQ sheets: '{s1}' and '{s2}'",
            finding_text=f"Workbook contains paired sheets '{s1}' and '{s2}' — verify only one contributes to Recap.",
            evidence=[SevenPointEvidence(
                document_id=uuid.uuid5(uuid.NAMESPACE_DNS, cost_doc_name),
                document_name=cost_doc_name,
                page=None,
                sheet_name=s2,
                row=0,
                value=s2,
                table_or_element_ref=f"{s1} vs {s2}",
                unit="count",
                comparison_pair={"observed": s2, "expected_or_counterpart": s1},
                tolerance={"rule_operator": "!="},
                verification_mode="cross_doc_comparison",
                quote=f"Paired BOQ sheets: {s1} & {s2}",
            )],
            doc_type="boq",
            suggested_action="Confirm whether the '(2)' sheet is a backup draft or legitimately distinct road section.",
        ))
    if boq.duplicate_sheet_pairs:
        _set_outcome(outcomes_out, "ENG-B-DUP-001", "FAIL", checked=len(boq.duplicate_sheet_pairs), observations_count=len(boq.duplicate_sheet_pairs))
    elif workbook_present or bool(boq.duplicate_sheet_pairs):
        _set_outcome(outcomes_out, "ENG-B-DUP-001", "PASS", checked=1)
    else:
        _set_outcome(outcomes_out, "ENG-B-DUP-001", "NOT VERIFIABLE", checked=0, reason="No Excel workbook loaded for duplicate-sheet check")

    # 7. Unit / quantity mismatch between Schedule road tables & structure inventories and BOQ line items (ENG-B-UNIT-001)
    road_match_specs: tuple[tuple[str, str, str], ...] = (
        ("service road", "SERVICE_ROAD", "Service road"),
        ("slip road", "SLIP_ROAD", "Slip road"),
        ("separator", "SEPARATOR", "Separator"),
    )
    struct_count_specs: tuple[tuple[tuple[str, ...], str, str, str], ...] = (
        (("vehicular underpass", "vup"), "VUP", "design", "VUP"),
        (("light vehicular underpass", "lvup"), "LVUP", "design", "LVUP"),
        (("small vehicular underpass", "svup"), "SVUP", "design", "SVUP"),
        (("pedestrian underpass", "cattle underpass", "pup"), "PUP", "design", "PUP"),
        (("flyover", "fly over"), "FLYOVER", "design", "Flyover"),
        (("minor bridge",), "MINOR_BRIDGE", "existing", "Minor Bridge"),
        (("major bridge",), "MAJOR_BRIDGE", "existing", "Major Bridge"),
        (("box culvert",), "BOX_CULVERT", "existing", "Box Culvert"),
        (("pipe culvert",), "PIPE_CULVERT", "existing", "Pipe Culvert"),
    )

    unit_checked = 0
    unit_failed = 0
    for item in boq.line_items:
        desc_low = item["desc"].lower()
        unit_low = item.get("unit", "").strip().lower()
        qty = item.get("qty")

        matched_road = False
        for needle, rt_key, label in road_match_specs:
            if needle in desc_low and rt_key in facts.road_tables and (unit_low in ("km", "m", "rm", "rmt") or "km" in unit_low):
                matched_road = True
                rt = facts.road_tables[rt_key]
                sched_m = rt.summed_total
                if qty is not None and sched_m > 100:
                    unit_checked += 1
                    boq_m = qty * 1000.0 if "km" in unit_low else qty
                    if abs(boq_m - sched_m) > 50.0:
                        unit_failed += 1
                        r0 = rt.rows[0].source if rt.rows else None
                        evs = [
                            SevenPointEvidence(
                                document_id=uuid.uuid5(uuid.NAMESPACE_DNS, cost_doc_name),
                                document_name=cost_doc_name,
                                page=None,
                                sheet_name=item["sheet"],
                                row=item["row"],
                                value=qty,
                                table_or_element_ref=f"{item['sheet']} row {item['row']}",
                                unit=item["unit"] or "km",
                                comparison_pair={"observed": boq_m, "expected_or_counterpart": sched_m},
                                tolerance={"abs_tol": 50.0, "rule_operator": "=="},
                                verification_mode="cross_doc_comparison",
                                quote=f"BOQ {label} {qty} {item['unit']} vs Schedule-B {sched_m:.1f} m",
                            ),
                            SevenPointEvidence(
                                document_id=uuid.uuid5(uuid.NAMESPACE_DNS, r0.doc_name if r0 else "Schedule B"),
                                document_name=r0.doc_name if r0 else "Schedule B",
                                page=r0.page if r0 else 1,
                                row=r0.row if r0 else None,
                                value=sched_m,
                                table_or_element_ref=(r0.table if r0 and r0.table else rt_key),
                                unit="m",
                                comparison_pair={"observed": sched_m, "expected_or_counterpart": boq_m},
                                tolerance={"abs_tol": 50.0, "rule_operator": "=="},
                                verification_mode="cross_doc_comparison",
                                bbox=tuple(r0.bbox) if (r0 and r0.bbox) else None,
                                quote=(r0.quote if r0 and r0.quote else f"{rt_key}: {sched_m:.1f} m")[:300],
                            ),
                        ]
                        findings.append(CandidateFinding(
                            rule_id="ENG-B-UNIT-001",
                            engine="B",
                            severity="Major",
                            boq_classification="Unit/quantity mismatch",
                            title=f"{label} quantity/unit mismatches Schedule-B",
                            finding_text=f"BOQ states {qty} {item['unit']} ({boq_m:.1f} m) vs Schedule-B {sched_m:.1f} m.",
                            evidence=evs,
                            doc_type="boq",
                            suggested_action=f"Reconcile BOQ {label.lower()} unit and quantity against Schedule-B.",
                        ))
                break

        if matched_road:
            continue

        if unit_low in ("nos", "no", "no.", "each", "unit", "units") and qty is not None and qty >= 1 and abs(qty - round(qty)) < 1e-6:
            for needles, st_kind, basis_pref, label in struct_count_specs:
                if any(n in desc_low for n in needles):
                    pool = facts.design_structures_of(st_kind) if basis_pref == "design" else [
                        s for s in facts.structures_existing if s.kind == st_kind
                    ]
                    if not pool:
                        break
                    unit_checked += 1
                    sched_cnt = len(pool)
                    if int(round(qty)) != sched_cnt:
                        unit_failed += 1
                        s0 = pool[0].source
                        evs = [
                            SevenPointEvidence(
                                document_id=uuid.uuid5(uuid.NAMESPACE_DNS, cost_doc_name),
                                document_name=cost_doc_name,
                                page=None,
                                sheet_name=item["sheet"],
                                row=item["row"],
                                value=int(round(qty)),
                                table_or_element_ref=f"{item['sheet']} row {item['row']}",
                                unit=item["unit"] or "Nos",
                                comparison_pair={"observed": int(round(qty)), "expected_or_counterpart": sched_cnt},
                                tolerance={"abs_tol": 0, "rule_operator": "=="},
                                verification_mode="cross_doc_comparison",
                                quote=f"BOQ {label}: {int(round(qty))} {item['unit']} vs Schedule {sched_cnt} Nos",
                            ),
                            SevenPointEvidence(
                                document_id=uuid.uuid5(uuid.NAMESPACE_DNS, s0.doc_name if s0 else "Schedule"),
                                document_name=s0.doc_name if s0 else ("Schedule B" if basis_pref == "design" else "Schedule A"),
                                page=s0.page if s0 else 1,
                                row=s0.row if s0 else None,
                                value=sched_cnt,
                                table_or_element_ref=(s0.table or s0.section) if s0 else st_kind,
                                unit="Nos",
                                comparison_pair={"observed": sched_cnt, "expected_or_counterpart": int(round(qty))},
                                tolerance={"abs_tol": 0, "rule_operator": "=="},
                                verification_mode="cross_doc_comparison",
                                bbox=tuple(s0.bbox) if (s0 and s0.bbox) else None,
                                quote=(s0.quote if s0 and s0.quote else f"{st_kind}: {sched_cnt} structures")[:300],
                            ),
                        ]
                        findings.append(CandidateFinding(
                            rule_id="ENG-B-UNIT-001",
                            engine="B",
                            severity="Major",
                            boq_classification="Unit/quantity mismatch",
                            title=f"BOQ {label} count mismatches Schedule inventory",
                            finding_text=f"BOQ states {int(round(qty))} {item['unit']} for {label}, while Schedule lists {sched_cnt} structure(s).",
                            evidence=evs,
                            doc_type="boq",
                            suggested_action=f"Reconcile BOQ {label} structure count with Schedule inventory.",
                        ))
                    break

    if unit_checked > 0:
        _set_outcome(outcomes_out, "ENG-B-UNIT-001", "FAIL" if unit_failed else "PASS", checked=unit_checked, observations_count=unit_failed)
    else:
        _set_outcome(
            outcomes_out,
            "ENG-B-UNIT-001",
            "NOT VERIFIABLE",
            checked=0,
            reason="No comparable Schedule-to-BOQ length or structure-count line items found",
        )

    return findings
