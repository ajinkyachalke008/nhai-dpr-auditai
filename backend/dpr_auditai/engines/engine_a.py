"""Engine A — Technical Schedules, Cross-Document Cost Drift & Contamination Checks."""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass
from typing import Any, Optional

from ..core.nirikshak_bridge import ensure_nirikshak_on_path
from ..core.schemas import SevenPointEvidence
from ..core.spatial import fmt, parse_chainage
from .rule_catalog import LEGACY_TO_CANONICAL

ensure_nirikshak_on_path()
from nirikshak.extract.bundle import BundleFacts  # noqa: E402
from nirikshak.rules.engine import run_audit  # noqa: E402

_ENGINE_A_LEGACY_IDS = {"R001", "R002", "R006", "R007", "R008", "R009", "R010", "R012", "R013", "R014", "R016", "R018"}


@dataclass
class CandidateFinding:
    rule_id: str
    engine: str
    severity: str
    title: str
    finding_text: str
    evidence: list[SevenPointEvidence]
    chainage_m: Optional[int] = None
    doc_type: Optional[str] = None
    boq_classification: Optional[str] = None
    code_ref: Optional[str] = None
    suggested_action: Optional[str] = None
    fingerprint: str = ""
    force_manual_verification: bool = False

    def __post_init__(self) -> None:
        if not self.fingerprint:
            payload = json.dumps(
                [self.rule_id, self.title, self.chainage_m, [e.quote for e in self.evidence]],
                sort_keys=True,
            )
            self.fingerprint = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def _extract_r018_ranges(gaps: Any) -> list[list[int]]:
    ranges: list[list[int]] = []
    if not isinstance(gaps, list):
        return ranges
    for g in gaps:
        if not isinstance(g, (list, tuple)):
            continue
        if len(g) >= 3 and isinstance(g[0], str) and isinstance(g[1], (int, float)) and isinstance(g[2], (int, float)):
            ranges.append([int(g[1]), int(g[2])])
        elif len(g) >= 2 and isinstance(g[0], (int, float)) and isinstance(g[1], (int, float)):
            ranges.append([int(g[0]), int(g[1])])
    return ranges


def _resolve_observation_chainage(ob: Any, facts: BundleFacts) -> Optional[int]:
    """Derive a primary chainage anchor (metres) for corridor SLD pinning."""
    vals = getattr(ob, "values", {}) or {}
    if isinstance(vals.get("chainage"), int):
        return vals["chainage"]
    if ob.rule_id == "R018":
        ranges = _extract_r018_ranges(vals.get("gaps"))
        if ranges:
            return ranges[0][0]
    if ob.rule_id in ("R014", "R016"):
        kind = str(vals.get("kind") or "PUP")
        items = facts.design_structures_of(kind)
        if items:
            return int(items[0].chainage)
    if ob.rule_id in ("R009", "R010") and getattr(ob, "finding", None):
        parsed = parse_chainage(str(ob.finding))
        if parsed is not None:
            return parsed
    if ob.rule_id == "R013" and facts.design_extent:
        return int(facts.design_extent[0])
    return None


def _extract_observation_span_meta(ob: Any, facts: BundleFacts) -> dict[str, Any]:
    """Extract multi-point chainages or intervals for range-spanning findings."""
    vals = getattr(ob, "values", {}) or {}
    extra: dict[str, Any] = {}
    if ob.rule_id == "R018":
        ranges = _extract_r018_ranges(vals.get("gaps"))
        if ranges:
            extra["affected_ranges"] = ranges
    elif ob.rule_id in ("R014", "R016"):
        kind = str(vals.get("kind") or "PUP")
        items = facts.design_structures_of(kind)
        if items:
            extra["affected_chainages"] = [int(s.chainage) for s in items[:50]]
    elif ob.rule_id == "R013" and facts.design_extent:
        extra["affected_ranges"] = [[int(facts.design_extent[0]), int(facts.design_extent[1])]]
    return extra


def _convert_nirikshak_evidence(
    ob_ev: Any,
    rule_id: str,
    values: dict[str, Any],
    span_meta: Optional[dict[str, Any]] = None,
) -> SevenPointEvidence:
    if rule_id in ("R001", "R002", "R016"):
        mode = "absence_check"
        unit = "presence"
        val: Any = "ABSENT"
    elif rule_id == "R012":
        mode = "citation_check"
        unit = "code"
        val = values.get("cited", ob_ev.quote or "IRC:SP:73-2018")
    else:
        mode = "cross_doc_comparison"
        unit = "m"
        val = values.get("actual") or values.get("stated") or values.get("min") or ob_ev.quote or "extracted"

    comp_pair: dict[str, Any] = {
        "observed": val,
        "expected_or_counterpart": values,
        "source_a": ob_ev.doc_name,
    }
    if span_meta:
        comp_pair.update(span_meta)

    return SevenPointEvidence(
        document_id=uuid.uuid5(uuid.NAMESPACE_DNS, ob_ev.doc_name or "doc"),
        document_name=ob_ev.doc_name,
        page=ob_ev.page,
        row=ob_ev.row,
        col=ob_ev.col,
        value=val,
        table_or_element_ref=ob_ev.table or ob_ev.section or f"page {ob_ev.page or 1}",
        unit=unit,
        comparison_pair=comp_pair,
        tolerance={"rule_operator": "mismatch" if mode == "citation_check" else "=="},
        verification_mode=mode,  # type: ignore[arg-type]
        bbox=tuple(ob_ev.bbox) if ob_ev.bbox else None,
        quote=(ob_ev.quote or ob_ev.section or ob_ev.doc_name)[:300],
    )


def _set_outcome(
    outcomes_out: Optional[dict[str, dict[str, Any]]],
    rule_id: str,
    status: str,
    *,
    checked: int = 0,
    reason: Optional[str] = None,
    observations_count: int = 0,
) -> None:
    if outcomes_out is None:
        return
    outcomes_out[rule_id] = {
        "status": status,
        "checked": checked,
        "reason": reason,
        "observations_count": observations_count,
    }


def run_engine_a(
    facts: BundleFacts,
    *,
    prelink_duplicates: Optional[list[dict[str, Any]]] = None,
    boq_total_a: Optional[float] = None,
    boq_recap_doc_name: str = "Cost Estimate.xlsx",
    boq_recap_sheet: str = "RECAP (HAM)",
    report_cost_inr: Optional[float] = None,
    report_cost_ref: Optional[dict[str, Any]] = None,
    contamination_hits: Optional[list[dict[str, Any]]] = None,
    dxf_results: Optional[list[dict[str, Any]]] = None,
    pdf_drawing_results: Optional[list[dict[str, Any]]] = None,
    chapter_facts: Optional[dict[str, Any]] = None,
    expected_lane_upgrade: str = "2_TO_4_LANE",
    outcomes_out: Optional[dict[str, dict[str, Any]]] = None,
) -> list[CandidateFinding]:
    """Run Engine A checks over Schedule facts, pre-link R008, cost drift, contamination, and CAD DXF cross-checks."""
    findings: list[CandidateFinding] = []
    audit = run_audit(facts)

    for res in audit.outcomes:
        if res.rule_id not in _ENGINE_A_LEGACY_IDS:
            continue
        canon_id = LEGACY_TO_CANONICAL.get(res.rule_id, res.rule_id)
        if res.rule_id == "R008" and prelink_duplicates is not None:
            continue
        if not res.ran:
            _set_outcome(outcomes_out, canon_id, "NOT VERIFIABLE", checked=0, reason=res.skipped_reason or "Required inputs unavailable")
            continue
        if res.rule_id == "R001" and facts.ds.by_name("Schedule A") is None:
            _set_outcome(outcomes_out, canon_id, "NOT VERIFIABLE", checked=0, reason="Schedule-A document not available")
            continue
        if res.rule_id == "R002" and len(facts.ds.docs) == 0:
            _set_outcome(outcomes_out, canon_id, "NOT VERIFIABLE", checked=0, reason="No PDF documents in bundle")
            continue
        if res.rule_id == "R012" and (not facts.standards_citations or facts.ds.by_name("Schedule B") is None):
            _set_outcome(outcomes_out, canon_id, "NOT VERIFIABLE", checked=0, reason="Schedule-D citations or Schedule-B unavailable")
            continue
        if res.rule_id == "R016" and not facts.structures_design:
            _set_outcome(outcomes_out, canon_id, "NOT VERIFIABLE", checked=0, reason="No design structures extracted from Schedule-B")
            continue
        if res.checked == 0 and not res.observations:
            _set_outcome(outcomes_out, canon_id, "NOT VERIFIABLE", checked=0, reason=f"No comparable inputs extracted for {canon_id}")
            continue
        _set_outcome(
            outcomes_out,
            canon_id,
            "FAIL" if res.observations else "PASS",
            checked=res.checked,
            observations_count=len(res.observations),
        )

    for ob in audit.observations:
        if ob.rule_id not in _ENGINE_A_LEGACY_IDS:
            continue
        # If prelink_duplicates was supplied explicitly, skip duplicate R008 emission from legacy run_audit
        if ob.rule_id == "R008" and prelink_duplicates is not None:
            continue
        canon_id = LEGACY_TO_CANONICAL.get(ob.rule_id, ob.rule_id)
        span_meta = _extract_observation_span_meta(ob, facts)
        evs = [
            _convert_nirikshak_evidence(e, ob.rule_id, ob.values, span_meta if idx == 0 else None)
            for idx, e in enumerate(ob.evidence)
        ]
        findings.append(CandidateFinding(
            rule_id=canon_id,
            engine="A",
            severity=ob.severity,
            title=ob.title,
            finding_text=ob.finding,
            evidence=evs,
            chainage_m=_resolve_observation_chainage(ob, facts),
            code_ref=ob.code_ref,
            suggested_action=ob.suggested_action,
            fingerprint=ob.fingerprint(),
        ))

    # Pre-link R008 check on raw per-document structures (before canonical structure linking)
    if prelink_duplicates is not None:
        if prelink_duplicates:
            _set_outcome(
                outcomes_out,
                "ENG-A-SCHED-003",
                "FAIL",
                checked=max(len(facts.all_structures), len(prelink_duplicates)),
                observations_count=len(prelink_duplicates),
            )
        elif len(facts.all_structures) > 0:
            _set_outcome(outcomes_out, "ENG-A-SCHED-003", "PASS", checked=len(facts.all_structures))
        else:
            _set_outcome(
                outcomes_out,
                "ENG-A-SCHED-003",
                "NOT VERIFIABLE",
                checked=0,
                reason="No structures extracted to check duplicate chainages",
            )
    if prelink_duplicates:
        for dup in prelink_duplicates:
            src1 = dup["first"].get("source") or {}
            src2 = dup["duplicate"].get("source") or {}
            ch = int(dup["chainage_m"])
            evs = [
                SevenPointEvidence(
                    document_id=uuid.uuid5(uuid.NAMESPACE_DNS, src.get("doc_name", "Schedule")),
                    document_name=src.get("doc_name", "Schedule"),
                    page=src.get("page") or 1,
                    row=src.get("row"),
                    value=fmt(ch),
                    table_or_element_ref=src.get("table") or src.get("section") or "Inventory",
                    unit="m",
                    comparison_pair={"observed": fmt(ch), "expected_or_counterpart": "unique per chainage+side"},
                    tolerance={"rule_operator": "<="},
                    verification_mode="numeric_match",
                    bbox=tuple(src["bbox"]) if src.get("bbox") else None,
                    quote=(src.get("quote") or f"{dup['structure_type']} at {fmt(ch)}")[:300],
                )
                for src in (src1, src2)
            ]
            findings.append(CandidateFinding(
                rule_id="ENG-A-SCHED-003",
                engine="A",
                severity="Major",
                title="Two structures of the same type share a chainage",
                finding_text=f"{dup['structure_type']} ({dup['chainage_basis']}, {dup['side']}) appears twice at {fmt(ch)}.",
                evidence=evs,
                chainage_m=ch,
                suggested_action="Confirm whether these are distinct carriageway structures or a duplicated schedule row.",
            ))

    # ENG-A-XDOC-COST-001: Main Report cost summary vs Cost Estimate Recap (A)
    if report_cost_inr is not None and boq_total_a is not None and boq_total_a > 0:
        diff = abs(report_cost_inr - boq_total_a)
        if diff > max(10_000.0, 0.00005 * boq_total_a):
            ref = report_cost_ref or {}
            findings.append(CandidateFinding(
                rule_id="ENG-A-XDOC-COST-001",
                engine="A",
                severity="Major",
                title="Main Report project cost disagrees with Cost Estimate Recap",
                finding_text=(
                    f"Main Report states Rs {report_cost_inr:,.2f}, while {boq_recap_sheet} "
                    f"states (A) Rs {boq_total_a:,.2f} (drift of Rs {diff:,.2f})."
                ),
                evidence=[
                    SevenPointEvidence(
                        document_id=uuid.uuid5(uuid.NAMESPACE_DNS, ref.get("doc_name", "Main Report")),
                        document_name=ref.get("doc_name", "Main Report"),
                        page=ref.get("page") or 1,
                        row=None,
                        value=report_cost_inr,
                        table_or_element_ref="Main Report Cost Summary",
                        unit="INR",
                        comparison_pair={"observed": report_cost_inr, "expected_or_counterpart": boq_total_a, "source_a": ref.get("doc_name", "Main Report"), "source_b": boq_recap_doc_name},
                        tolerance={"rel_tol": 0.0001, "rule_operator": "=="},
                        verification_mode="cross_doc_comparison",
                        quote=(ref.get("quote") or f"Main Report Cost: {report_cost_inr:,.2f}")[:300],
                    ),
                    SevenPointEvidence(
                        document_id=uuid.uuid5(uuid.NAMESPACE_DNS, boq_recap_doc_name),
                        document_name=boq_recap_doc_name,
                        page=None,
                        sheet_name=boq_recap_sheet,
                        row=0,
                        value=boq_total_a,
                        table_or_element_ref=boq_recap_sheet,
                        unit="INR",
                        comparison_pair={"observed": boq_total_a, "expected_or_counterpart": report_cost_inr},
                        tolerance={"rel_tol": 0.0001, "rule_operator": "=="},
                        verification_mode="cross_doc_comparison",
                        quote=f"{boq_recap_sheet} (A) = {boq_total_a:,.2f}",
                    ),
                ],
                doc_type="main_report",
                code_ref="Main DPR Report vs Cost Estimate Recap",
                suggested_action="Reconcile Main Report cost table with the authoritative Cost Estimate recapitulation.",
            ))
            _set_outcome(outcomes_out, "ENG-A-XDOC-COST-001", "FAIL", checked=1, observations_count=1)
        else:
            _set_outcome(outcomes_out, "ENG-A-XDOC-COST-001", "PASS", checked=1)
    else:
        _set_outcome(
            outcomes_out,
            "ENG-A-XDOC-COST-001",
            "NOT VERIFIABLE",
            checked=0,
            reason="Main Report civil cost or BOQ Recap Total (A) unavailable",
        )

    # ENG-A-CONTAM-001: Cross-document stale project / lane-upgrade contamination
    if contamination_hits:
        _set_outcome(
            outcomes_out,
            "ENG-A-CONTAM-001",
            "FAIL",
            checked=max(1, len(facts.ds.docs)),
            observations_count=min(5, len(contamination_hits)),
        )
    elif len(facts.ds.docs) > 0:
        _set_outcome(outcomes_out, "ENG-A-CONTAM-001", "PASS", checked=len(facts.ds.docs))
    else:
        _set_outcome(
            outcomes_out,
            "ENG-A-CONTAM-001",
            "NOT VERIFIABLE",
            checked=0,
            reason="No readable text documents available for contamination scan",
        )
    for hit in (contamination_hits or [])[:5]:
        src_name = hit["source"]
        is_xlsx = src_name.lower().endswith((".xlsx", ".xlsm"))
        findings.append(CandidateFinding(
            rule_id="ENG-A-CONTAM-001",
            engine="A",
            severity="Major",
            title=f"Stale project or lane-config contamination ('{hit['token']}')",
            finding_text=f"Found unexpected token '{hit['token']}' ({hit['reason']}) in {src_name}.",
            evidence=[
                SevenPointEvidence(
                    document_id=uuid.uuid5(uuid.NAMESPACE_DNS, src_name),
                    document_name=src_name,
                    page=None if is_xlsx else (hit.get("page") or 1),
                    sheet_name=src_name if is_xlsx else None,
                    row=0 if is_xlsx else None,
                    value=hit["token"],
                    table_or_element_ref=f"page {hit.get('page') or 1}" if not is_xlsx else src_name,
                    unit="presence",
                    comparison_pair={"observed": hit["token"], "expected_or_counterpart": "consistent project metadata"},
                    tolerance={"rule_operator": "absent"},
                    verification_mode="citation_check",
                    quote=f"Contamination token: {hit['token']} in {src_name}"[:300],
                )
            ],
            suggested_action="Remove copy-pasted references from prior projects or mismatched lane templates.",
        ))

    # ENG-A-CAD-001: Uploaded DXF CAD drawing chainage/structure cross-check vs Schedule-A/B
    cad_emitted = 0
    cad_checked = False
    if dxf_results:
        all_dxf_chainages: list[int] = []
        primary_dxf = dxf_results[0]
        for dr in dxf_results:
            all_dxf_chainages.extend(int(c) for c in (dr.get("detected_chainages_m") or []))

        if all_dxf_chainages and facts.all_structures:
            cad_checked = True
            design_major = [
                s
                for s in facts.structures_design
                if s.kind in ("VUP", "LVUP", "SVUP", "FLYOVER", "MAJOR_BRIDGE", "ROB")
            ]
            missing_in_cad = [
                s
                for s in design_major
                if not any(abs(s.chainage - dc) <= 250 for dc in all_dxf_chainages)
            ]
            if missing_in_cad:
                cad_emitted += 1
                sample = missing_in_cad[0]
                src = sample.source
                cad_filename = str(primary_dxf.get("filename") or "alignment.dxf")
                findings.append(CandidateFinding(
                    rule_id="ENG-A-CAD-001",
                    engine="A",
                    severity="Major",
                    title="Design structure chainage not annotated in uploaded DXF CAD drawing",
                    finding_text=(
                        f"{len(missing_in_cad)} major design structure(s) (e.g. {sample.kind} @ {fmt(sample.chainage)}) "
                        f"lack matching chainage callouts within +/-250 m in {cad_filename} "
                        f"({len(all_dxf_chainages)} CAD chainage label(s) parsed)."
                    ),
                    evidence=[
                        SevenPointEvidence(
                            document_id=uuid.uuid5(uuid.NAMESPACE_DNS, src.doc_name if src else "Schedule B"),
                            document_name=src.doc_name if src else "Schedule B",
                            page=(src.page if src else 1) or 1,
                            row=None,
                            value=fmt(sample.chainage),
                            table_or_element_ref=(src.table or src.section) if src else f"Schedule {sample.kind}",
                            unit="m",
                            comparison_pair={
                                "observed": fmt(sample.chainage),
                                "expected_or_counterpart": f"{len(all_dxf_chainages)} DXF callouts",
                                "affected_chainages": [int(s.chainage) for s in missing_in_cad[:30]],
                            },
                            tolerance={"abs_tol_m": 250, "rule_operator": "<="},
                            verification_mode="cross_doc_comparison",
                            bbox=tuple(src.bbox) if (src and src.bbox) else None,
                            quote=((src.quote if src else None) or f"{sample.kind} at {fmt(sample.chainage)}")[:300],
                        ),
                        SevenPointEvidence(
                            document_id=uuid.uuid5(uuid.NAMESPACE_DNS, cad_filename),
                            document_name=cad_filename,
                            page=None,
                            row=None,
                            value=len(all_dxf_chainages),
                            table_or_element_ref=f"DXF Modelspace ({primary_dxf.get('entity_count', 0)} entities)",
                            unit="callouts",
                            comparison_pair={
                                "observed": [fmt(c) for c in all_dxf_chainages[:8]],
                                "expected_or_counterpart": fmt(sample.chainage),
                            },
                            tolerance={"abs_tol_m": 250, "rule_operator": "present_within"},
                            verification_mode="cross_doc_comparison",
                            quote=f"DXF {cad_filename}: chainages {', '.join(fmt(c) for c in all_dxf_chainages[:5])}"[:300],
                        ),
                    ],
                    chainage_m=int(sample.chainage),
                    doc_type="dxf",
                    code_ref="Schedule-B Structure Inventory vs Plan & Profile / GAD CAD Drawing",
                    suggested_action="Update DXF CAD alignment labels or reconcile structure chainages against Schedule-B.",
                ))

            sched_all_ch = [s.chainage for s in facts.all_structures]
            unscheduled_cad = [
                p
                for p in (primary_dxf.get("detected_structure_pins") or [])
                if p.get("structure_hint")
                and p.get("chainage_m") is not None
                and not any(abs(int(p["chainage_m"]) - sc) <= 250 for sc in sched_all_ch)
            ]
            if unscheduled_cad:
                cad_emitted += 1
                pin = unscheduled_cad[0]
                ch = int(pin["chainage_m"])
                cad_filename = str(primary_dxf.get("filename") or "alignment.dxf")
                findings.append(CandidateFinding(
                    rule_id="ENG-A-CAD-001",
                    engine="A",
                    severity="Major",
                    title="DXF CAD structure callout absent from Schedule-A/B inventories",
                    finding_text=(
                        f"CAD drawing {cad_filename} annotates '{pin['text']}' ({pin['structure_hint']} @ {fmt(ch)}), "
                        f"which has no matching structure in Schedule-A or Schedule-B within +/-250 m."
                    ),
                    evidence=[
                        SevenPointEvidence(
                            document_id=uuid.uuid5(uuid.NAMESPACE_DNS, cad_filename),
                            document_name=cad_filename,
                            page=None,
                            row=None,
                            value=pin["text"],
                            table_or_element_ref=f"DXF Layer {pin.get('layer', '0')}",
                            unit="callout",
                            comparison_pair={
                                "observed": f"{pin['structure_hint']} @ {fmt(ch)}",
                                "expected_or_counterpart": "Schedule-A/B entry within 250 m",
                            },
                            tolerance={"abs_tol_m": 250, "rule_operator": "present_within"},
                            verification_mode="cross_doc_comparison",
                            quote=f"Layer {pin.get('layer', '0')}: {pin['text']}"[:300],
                        )
                    ],
                    chainage_m=ch,
                    doc_type="dxf",
                    code_ref="Plan & Profile / GAD DXF vs Schedule-A/B",
                    suggested_action="Add the missing structure to Schedule-A/B or remove the superseded CAD callout.",
                ))

    if cad_checked:
        _set_outcome(
            outcomes_out,
            "ENG-A-CAD-001",
            "FAIL" if cad_emitted else "PASS",
            checked=len(facts.all_structures),
            observations_count=cad_emitted,
        )
    elif pdf_drawing_results:
        pdf_callouts: list[dict[str, Any]] = []
        any_lazy = False
        primary_pdf_drw = pdf_drawing_results[0]
        for pdr in pdf_drawing_results:
            if pdr.get("large_drawing_lazy"):
                any_lazy = True
            for c in pdr.get("callouts") or []:
                pdf_callouts.append({**c, "filename": pdr.get("filename")})

        pdf_chainages = [int(c["chainage_m"]) for c in pdf_callouts if c.get("chainage_m") is not None]
        if pdf_chainages and facts.all_structures and not any_lazy:
            sched_all_ch = [s.chainage for s in facts.all_structures]
            unscheduled_pdf = [
                c
                for c in pdf_callouts
                if c.get("structure_hint")
                and c.get("chainage_m") is not None
                and not any(abs(int(c["chainage_m"]) - sc) <= 250 for sc in sched_all_ch)
            ]
            if unscheduled_pdf:
                pin = unscheduled_pdf[0]
                ch = int(pin["chainage_m"])
                fname = str(pin.get("filename") or primary_pdf_drw.get("filename") or "Drawing.pdf")
                findings.append(CandidateFinding(
                    rule_id="ENG-A-CAD-001",
                    engine="A",
                    severity="Major",
                    title="PDF drawing structure callout absent from Schedule-A/B inventories",
                    finding_text=(
                        f"PDF drawing {fname} (p.{pin.get('page', 1)}) annotates '{pin['text']}' "
                        f"({pin['structure_hint']} @ {fmt(ch)}), absent from Schedule-A/B within +/-250 m."
                    ),
                    evidence=[
                        SevenPointEvidence(
                            document_id=uuid.uuid5(uuid.NAMESPACE_DNS, fname),
                            document_name=fname,
                            page=int(pin.get("page") or 1),
                            row=None,
                            value=pin["text"],
                            table_or_element_ref=f"PDF Drawing p.{pin.get('page', 1)}",
                            unit="callout",
                            comparison_pair={
                                "observed": f"{pin['structure_hint']} @ {fmt(ch)}",
                                "expected_or_counterpart": "Schedule-A/B entry within 250 m",
                            },
                            tolerance={"abs_tol_m": 250, "rule_operator": "present_within"},
                            verification_mode="cross_doc_comparison",
                            bbox=tuple(pin["bbox"]) if pin.get("bbox") else None,
                            quote=str(pin["text"])[:300],
                        )
                    ],
                    chainage_m=ch,
                    doc_type="plan_profile",
                    code_ref="Plan & Profile / GAD PDF vs Schedule-A/B",
                    suggested_action="Verify drawing callout against Schedule-A/B structure list.",
                ))
                _set_outcome(outcomes_out, "ENG-A-CAD-001", "FAIL", checked=len(pdf_chainages), observations_count=1)
            else:
                _set_outcome(outcomes_out, "ENG-A-CAD-001", "PASS", checked=len(pdf_chainages))
        else:
            fname = str(primary_pdf_drw.get("filename") or "Drawing.pdf")
            findings.append(CandidateFinding(
                rule_id="ENG-A-CAD-001",
                engine="A",
                severity="Advisory",
                title="PDF engineering drawing / GAD requires manual visual verification",
                finding_text=(
                    f"Uploaded PDF drawing '{fname}' ({primary_pdf_drw.get('page_count', 0)} pages) "
                    f"contains {'large orthoimagery/partial scan' if any_lazy else '0 machine-readable structure chainage callouts'}; "
                    f"automated CAD-to-Schedule verification cannot be completed reliably without vector DXF or manual review."
                ),
                evidence=[
                    SevenPointEvidence(
                        document_id=uuid.uuid5(uuid.NAMESPACE_DNS, fname),
                        document_name=fname,
                        page=1,
                        row=None,
                        value="UNVERIFIED_DRAWING",
                        table_or_element_ref="Drawing Sheet 1",
                        unit="presence",
                        comparison_pair={"observed": len(pdf_callouts), "expected_or_counterpart": "vector CAD / GAD callouts"},
                        tolerance={"rule_operator": "manual_review"},
                        verification_mode="cross_doc_comparison",
                        quote=f"{fname} ({primary_pdf_drw.get('page_count', 0)} pages)",
                    )
                ],
                doc_type="plan_profile",
                code_ref="Plan & Profile / GAD PDF vs Schedule-A/B",
                suggested_action="Inspect PDF drawing/GAD sheet manually or upload vector .dxf for automated coordinate cross-check.",
                force_manual_verification=True,
            ))
            _set_outcome(
                outcomes_out,
                "ENG-A-CAD-001",
                "NOT VERIFIABLE",
                checked=0,
                reason="PDF drawing lacks reliable vector chainage/GAD tables; flagged for manual verification",
            )
    else:
        _set_outcome(
            outcomes_out,
            "ENG-A-CAD-001",
            "NOT VERIFIABLE",
            checked=0,
            reason="No DXF or PDF engineering drawing with chainage callouts available",
        )

    # ENG-A-XDOC-SCHED-001: Schedule-A (existing) vs Schedule-B (design) structure reconciliation
    if facts.structures_existing and facts.structures_design:
        if facts.appendix_a4_empty:
            sa0 = facts.structures_existing[0]
            sb0 = facts.structures_design[0]
            sa_src = sa0.source
            sb_src = sb0.source
            findings.append(CandidateFinding(
                rule_id="ENG-A-XDOC-SCHED-001",
                engine="A",
                severity="Advisory",
                title="Schedule-A vs Schedule-B cross-basis structure reconciliation requires manual mapping",
                finding_text=(
                    f"Schedule-A lists {len(facts.structures_existing)} existing structure(s) and Schedule-B lists "
                    f"{len(facts.structures_design)} design structure(s), but Appendix A-IV chainage correspondence is empty. "
                    f"Cross-schedule type/chainage matching is flagged for manual verification."
                ),
                evidence=[
                    SevenPointEvidence(
                        document_id=uuid.uuid5(uuid.NAMESPACE_DNS, sa_src.doc_name if sa_src else "Schedule A"),
                        document_name=sa_src.doc_name if sa_src else "Schedule A",
                        page=(sa_src.page if sa_src else 1) or 1,
                        row=sa_src.row if sa_src else None,
                        value=len(facts.structures_existing),
                        table_or_element_ref=(sa_src.table or sa_src.section) if sa_src else "Schedule-A Inventory",
                        unit="structures",
                        comparison_pair={"observed": len(facts.structures_existing), "expected_or_counterpart": "Appendix A-IV mapping"},
                        tolerance={"rule_operator": "manual_review"},
                        verification_mode="cross_doc_comparison",
                        bbox=tuple(sa_src.bbox) if (sa_src and sa_src.bbox) else None,
                        quote=(sa_src.quote if sa_src and sa_src.quote else f"{sa0.kind} @ {fmt(sa0.chainage)}")[:300],
                    ),
                    SevenPointEvidence(
                        document_id=uuid.uuid5(uuid.NAMESPACE_DNS, sb_src.doc_name if sb_src else "Schedule B"),
                        document_name=sb_src.doc_name if sb_src else "Schedule B",
                        page=(sb_src.page if sb_src else 1) or 1,
                        row=sb_src.row if sb_src else None,
                        value=len(facts.structures_design),
                        table_or_element_ref=(sb_src.table or sb_src.section) if sb_src else "Schedule-B Inventory",
                        unit="structures",
                        comparison_pair={"observed": len(facts.structures_design), "expected_or_counterpart": len(facts.structures_existing)},
                        tolerance={"rule_operator": "manual_review"},
                        verification_mode="cross_doc_comparison",
                        bbox=tuple(sb_src.bbox) if (sb_src and sb_src.bbox) else None,
                        quote=(sb_src.quote if sb_src and sb_src.quote else f"{sb0.kind} @ {fmt(sb0.chainage)}")[:300],
                    ),
                ],
                chainage_m=int(sb0.chainage),
                doc_type="schedule_b",
                code_ref="Schedule-A Annex-I vs Schedule-B Structure Schedules",
                suggested_action="Provide Appendix A-IV chainage correspondence table and reconcile existing vs proposed structures.",
                force_manual_verification=True,
            ))
            _set_outcome(
                outcomes_out,
                "ENG-A-XDOC-SCHED-001",
                "NOT VERIFIABLE",
                checked=0,
                reason="Appendix A-IV chainage correspondence empty; manual reconciliation required",
            )
        else:
            incompatible_groups = (
                {"MAJOR_BRIDGE", "MINOR_BRIDGE"},
                {"BOX_CULVERT", "PIPE_CULVERT", "SLAB_CULVERT"},
            )
            conflicts: list[tuple[Any, Any]] = []
            for sa in facts.structures_existing:
                for sb in facts.structures_design:
                    if abs(sa.chainage - sb.chainage) <= 50 and sa.kind != sb.kind:
                        # Flag direct bridge-vs-culvert or culvert-vs-culvert class contradiction at same chainage
                        sa_is_crossing = any(sa.kind in g for g in incompatible_groups)
                        sb_is_crossing = any(sb.kind in g for g in incompatible_groups)
                        if sa_is_crossing and sb_is_crossing:
                            conflicts.append((sa, sb))
            if conflicts:
                sa, sb = conflicts[0]
                sa_src, sb_src = sa.source, sb.source
                findings.append(CandidateFinding(
                    rule_id="ENG-A-XDOC-SCHED-001",
                    engine="A",
                    severity="Major",
                    title="Schedule-A and Schedule-B disagree on structure type at matching chainage",
                    finding_text=(
                        f"At Ch. {fmt(sb.chainage)}, Schedule-A records {sa.kind} while Schedule-B specifies {sb.kind}."
                    ),
                    evidence=[
                        SevenPointEvidence(
                            document_id=uuid.uuid5(uuid.NAMESPACE_DNS, sa_src.doc_name if sa_src else "Schedule A"),
                            document_name=sa_src.doc_name if sa_src else "Schedule A",
                            page=(sa_src.page if sa_src else 1) or 1,
                            row=sa_src.row if sa_src else None,
                            value=sa.kind,
                            table_or_element_ref=(sa_src.table or sa_src.section) if sa_src else "Schedule-A",
                            unit="structure_type",
                            comparison_pair={"observed": sa.kind, "expected_or_counterpart": sb.kind},
                            tolerance={"abs_tol_m": 50, "rule_operator": "=="},
                            verification_mode="cross_doc_comparison",
                            bbox=tuple(sa_src.bbox) if (sa_src and sa_src.bbox) else None,
                            quote=(sa_src.quote if sa_src and sa_src.quote else f"{sa.kind} @ {fmt(sa.chainage)}")[:300],
                        ),
                        SevenPointEvidence(
                            document_id=uuid.uuid5(uuid.NAMESPACE_DNS, sb_src.doc_name if sb_src else "Schedule B"),
                            document_name=sb_src.doc_name if sb_src else "Schedule B",
                            page=(sb_src.page if sb_src else 1) or 1,
                            row=sb_src.row if sb_src else None,
                            value=sb.kind,
                            table_or_element_ref=(sb_src.table or sb_src.section) if sb_src else "Schedule-B",
                            unit="structure_type",
                            comparison_pair={"observed": sb.kind, "expected_or_counterpart": sa.kind},
                            tolerance={"abs_tol_m": 50, "rule_operator": "=="},
                            verification_mode="cross_doc_comparison",
                            bbox=tuple(sb_src.bbox) if (sb_src and sb_src.bbox) else None,
                            quote=(sb_src.quote if sb_src and sb_src.quote else f"{sb.kind} @ {fmt(sb.chainage)}")[:300],
                        ),
                    ],
                    chainage_m=int(sb.chainage),
                    doc_type="schedule_b",
                    code_ref="Schedule-A vs Schedule-B Structure Reconciliation",
                    suggested_action="Confirm whether the existing structure is upgraded/replaced and align Schedule-A/B classification.",
                ))
                _set_outcome(outcomes_out, "ENG-A-XDOC-SCHED-001", "FAIL", checked=len(facts.structures_design), observations_count=1)
            else:
                _set_outcome(outcomes_out, "ENG-A-XDOC-SCHED-001", "PASS", checked=len(facts.structures_design))
    else:
        _set_outcome(
            outcomes_out,
            "ENG-A-XDOC-SCHED-001",
            "NOT VERIFIABLE",
            checked=0,
            reason="Requires both Schedule-A existing and Schedule-B design structures",
        )

    # ENG-A-XDOC-CHAP-001: Schedule vs Traffic / Pavement Design Chapter Consistency
    chap_records = list((chapter_facts or {}).get("records") or [])
    chap_unparsed = list((chapter_facts or {}).get("unparsed_docs") or [])
    if chap_records or chap_unparsed:
        chap_checked = 0
        chap_failed = 0
        for rec in chap_records:
            if rec["param"] == "length_km" and facts.design_length_km is not None:
                chap_checked += 1
                diff_km = abs(float(rec["value"]) - float(facts.design_length_km))
                if diff_km > 0.5:
                    chap_failed += 1
                    findings.append(CandidateFinding(
                        rule_id="ENG-A-XDOC-CHAP-001",
                        engine="A",
                        severity="Major",
                        title=f"{rec['doc_name']} project length disagrees with Schedule design length",
                        finding_text=(
                            f"{rec['doc_name']} (p.{rec['page']}) states length {rec['value']:.3f} km, "
                            f"whereas Schedule design extent computes {facts.design_length_km:.3f} km (delta {diff_km:.3f} km)."
                        ),
                        evidence=[
                            SevenPointEvidence(
                                document_id=uuid.uuid5(uuid.NAMESPACE_DNS, rec["doc_name"]),
                                document_name=rec["doc_name"],
                                page=int(rec["page"]),
                                row=None,
                                value=rec["value"],
                                table_or_element_ref=f"Page {rec['page']}",
                                unit="km",
                                comparison_pair={"observed": rec["value"], "expected_or_counterpart": facts.design_length_km},
                                tolerance={"abs_tol_km": 0.5, "rule_operator": "=="},
                                verification_mode="cross_doc_comparison",
                                bbox=tuple(rec["bbox"]) if rec.get("bbox") else None,
                                quote=str(rec["quote"])[:300],
                            )
                        ],
                        doc_type=rec["doc_type"],
                        code_ref="Design Chapter vs Schedule-A/B Project Extent",
                        suggested_action="Reconcile corridor length between Design Report chapters and Schedule-A/B.",
                    ))
            elif rec["param"] == "lane_upgrade":
                chap_checked += 1
                if str(rec["value"]) != expected_lane_upgrade:
                    chap_failed += 1
                    findings.append(CandidateFinding(
                        rule_id="ENG-A-XDOC-CHAP-001",
                        engine="A",
                        severity="Major",
                        title=f"{rec['doc_name']} lane configuration contradicts project scope",
                        finding_text=(
                            f"{rec['doc_name']} (p.{rec['page']}) cites '{rec['quote']}' ({rec['value']}) "
                            f"for a project configured as {expected_lane_upgrade}."
                        ),
                        evidence=[
                            SevenPointEvidence(
                                document_id=uuid.uuid5(uuid.NAMESPACE_DNS, rec["doc_name"]),
                                document_name=rec["doc_name"],
                                page=int(rec["page"]),
                                row=None,
                                value=rec["value"],
                                table_or_element_ref=f"Page {rec['page']}",
                                unit="config",
                                comparison_pair={"observed": rec["value"], "expected_or_counterpart": expected_lane_upgrade},
                                tolerance={"rule_operator": "=="},
                                verification_mode="cross_doc_comparison",
                                bbox=tuple(rec["bbox"]) if rec.get("bbox") else None,
                                quote=str(rec["quote"])[:300],
                            )
                        ],
                        doc_type=rec["doc_type"],
                        code_ref="Design Chapter vs Schedule-B Lane Configuration",
                        suggested_action="Align lane upgrade scope across Traffic/Pavement chapters and Schedule-B.",
                    ))

        if chap_unparsed and chap_checked == 0:
            up0 = chap_unparsed[0]
            findings.append(CandidateFinding(
                rule_id="ENG-A-XDOC-CHAP-001",
                engine="A",
                severity="Advisory",
                title=f"{up0['doc_name']} requires manual design-chapter verification",
                finding_text=(
                    f"Uploaded {up0['doc_name']} ({up0['page_count']} pages) is readable, but no unambiguous "
                    f"length or lane-configuration tokens could be extracted automatically."
                ),
                evidence=[
                    SevenPointEvidence(
                        document_id=uuid.uuid5(uuid.NAMESPACE_DNS, up0["doc_name"]),
                        document_name=up0["doc_name"],
                        page=1,
                        row=None,
                        value="UNPARSED_CHAPTER",
                        table_or_element_ref="Page 1",
                        unit="presence",
                        comparison_pair={"observed": 0, "expected_or_counterpart": "extracted chapter parameters"},
                        tolerance={"rule_operator": "manual_review"},
                        verification_mode="cross_doc_comparison",
                        quote=up0["doc_name"],
                    )
                ],
                doc_type=up0["doc_type"],
                code_ref="Traffic / Pavement Report vs Technical Schedules",
                suggested_action="Review Traffic/Pavement report parameters manually against Schedule-B.",
                force_manual_verification=True,
            ))
            _set_outcome(
                outcomes_out,
                "ENG-A-XDOC-CHAP-001",
                "NOT VERIFIABLE",
                checked=0,
                reason="Traffic/Pavement report uploaded but parameters require manual verification",
            )
        elif chap_checked > 0:
            _set_outcome(
                outcomes_out,
                "ENG-A-XDOC-CHAP-001",
                "FAIL" if chap_failed else "PASS",
                checked=chap_checked,
                observations_count=chap_failed,
            )
        else:
            _set_outcome(
                outcomes_out,
                "ENG-A-XDOC-CHAP-001",
                "NOT VERIFIABLE",
                checked=0,
                reason="Comparable Schedule design length unavailable for chapter cross-check",
            )
    else:
        _set_outcome(
            outcomes_out,
            "ENG-A-XDOC-CHAP-001",
            "NOT VERIFIABLE",
            checked=0,
            reason="No Traffic Survey or Pavement Design report uploaded",
        )

    return findings
