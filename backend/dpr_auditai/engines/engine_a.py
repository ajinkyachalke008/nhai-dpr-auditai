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
) -> list[CandidateFinding]:
    """Run Engine A checks over Schedule facts, pre-link R008, cost drift, contamination, and CAD DXF cross-checks."""
    findings: list[CandidateFinding] = []
    audit = run_audit(facts)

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

    # ENG-A-CONTAM-001: Cross-document stale project / lane-upgrade contamination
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
    if dxf_results:
        all_dxf_chainages: list[int] = []
        primary_dxf = dxf_results[0]
        for dr in dxf_results:
            all_dxf_chainages.extend(int(c) for c in (dr.get("detected_chainages_m") or []))

        if all_dxf_chainages:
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

    return findings
