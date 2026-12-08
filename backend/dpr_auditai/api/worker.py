"""Background audit pipeline executing Intel -> Precedence -> Linker -> Engines A/B/C -> Verifier."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from ..config import Settings
from ..core.nirikshak_bridge import ensure_nirikshak_on_path
from ..core.spatial import normalise_side, parse_chainage
from ..db.models import AuditRun, Document, Project
from ..db.session import get_scoped_db
from ..engines.engine_a import run_engine_a
from ..engines.engine_b import run_engine_b
from ..engines.engine_c import run_engine_c
from ..engines.rule_catalog import seed_rule_definitions
from ..extractors.alignment import extract_alignment_curves
from ..extractors.auxiliary import extract_kmz_coordinates, extract_pptx_text
from ..extractors.boq import extract_boq_payload
from ..extractors.reports import (
    extract_pdf_drawing_callouts,
    extract_report_cost_and_contamination,
    extract_traffic_and_pavement_facts,
)
from ..extractors.schedules import extract_schedule_bundle_facts
from ..intel.router import IntelRouter
from ..lifecycle.reaudit import reconcile_reaudit_findings
from ..registry.completeness import evaluate_completeness
from ..registry.precedence import resolve_authority_precedence
from ..security import VaultService, record_audit_event
from ..verifier.seven_point import EvidenceVerifier


def _parse_optional_float(raw: Any) -> float | None:
    if raw is None or raw == "":
        return None
    try:
        return float(str(raw).strip().rstrip("mM "))
    except ValueError:
        return None


def _build_corridor_telemetry(
    *,
    facts: Any,
    align_curves: list[dict[str, Any]],
    kmz_tracks: list[dict[str, Any]],
    kmz_markers: list[dict[str, Any]],
    kmz_length_km: float,
    dxf_results: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Compute covered/gap TCS segments, road tables, curve envelopes, clearances, and KMZ telemetry."""
    ensure_nirikshak_on_path()
    from nirikshak.extract.bundle import _criterion

    extent = facts.design_extent
    existing_ext = getattr(facts, "existing_extent", None)
    raw_intervals: list[tuple[int, int, str, dict[str, Any]]] = []
    for entry in getattr(facts, "tcs_entries", []) or []:
        s, e = min(entry.start, entry.end), max(entry.start, entry.end)
        if e > s:
            raw_intervals.append((
                s,
                e,
                str(entry.tcs_no or entry.tcs_type or "TCS"),
                {
                    "length_m": int(getattr(entry, "length_m", e - s) or (e - s)),
                    "lane_config": str(getattr(entry, "lane_config", "") or ""),
                    "terrain": str(getattr(entry, "terrain", "") or ""),
                    "tcs_type": str(getattr(entry, "tcs_type", "") or ""),
                },
            ))
    if not raw_intervals:
        for rr in getattr(facts, "tcs_map", []) or []:
            s, e = min(rr.start, rr.end), max(rr.start, rr.end)
            if e > s:
                raw_intervals.append((
                    s,
                    e,
                    str(rr.remark or "TCS"),
                    {
                        "length_m": int(getattr(rr, "length_m", None) or (e - s)),
                        "lane_config": "",
                        "terrain": "",
                        "tcs_type": str(rr.remark or ""),
                    },
                ))

    raw_intervals.sort(key=lambda item: item[0])
    tcs_intervals = [{"start_m": s, "end_m": e, "label": lbl, **meta} for s, e, lbl, meta in raw_intervals]

    tcs_gaps: list[dict[str, Any]] = []
    if extent and raw_intervals:
        ext_start, ext_end = min(extent[0], extent[1]), max(extent[0], extent[1])
        cursor = ext_start
        for s, e, _lbl, _meta in raw_intervals:
            cs, ce = max(ext_start, s), min(ext_end, e)
            if ce <= ext_start or cs >= ext_end:
                continue
            if cs > cursor:
                tcs_gaps.append({"start_m": cursor, "end_m": cs, "length_m": cs - cursor})
            cursor = max(cursor, ce)
        if cursor < ext_end:
            tcs_gaps.append({"start_m": cursor, "end_m": ext_end, "length_m": ext_end - cursor})
    elif extent and not raw_intervals:
        ext_start, ext_end = min(extent[0], extent[1]), max(extent[0], extent[1])
        if ext_end > ext_start:
            tcs_gaps.append({"start_m": ext_start, "end_m": ext_end, "length_m": ext_end - ext_start})

    sharp_curves: list[dict[str, Any]] = []
    hcurves: list[dict[str, Any]] = []
    for row in align_curves:
        c = row.get("curve")
        if c is None:
            continue
        below_min = bool(c.radius_m is not None and c.min_radius_m is not None and c.radius_m < c.min_radius_m)
        below_speed = bool(c.speed_kmh is not None and c.speed_kmh < 80.0)
        hcurves.append({
            "curve_no": c.no,
            "ctype": c.ctype,
            "start_m": row.get("start_m"),
            "end_m": row.get("end_m"),
            "radius_m": c.radius_m,
            "min_radius_m": c.min_radius_m,
            "length_m": c.length_m,
            "speed_kmh": c.speed_kmh,
            "code_table": c.code_table,
            "compliant": not (below_min or below_speed),
        })
        if below_min or below_speed:
            sharp_curves.append(
                {
                    "curve_no": c.no,
                    "start_m": row.get("start_m"),
                    "end_m": row.get("end_m"),
                    "radius_m": c.radius_m,
                    "min_radius_m": c.min_radius_m,
                    "speed_kmh": c.speed_kmh,
                }
            )
    for rr in getattr(facts, "sharp_curves", []) or []:
        sharp_curves.append(
            {
                "curve_no": rr.remark or "SC",
                "start_m": rr.start,
                "end_m": rr.end,
                "radius_m": None,
                "min_radius_m": None,
                "speed_kmh": None,
            }
        )

    k_table = getattr(facts, "k_values", {}) or {}
    vcurves_list: list[dict[str, Any]] = []
    for v in getattr(facts, "vcurves", []) or []:
        speed = int(round(v.speed_kmh))
        crit = _criterion(v.ctype, v.sight)
        req_k = (k_table.get(speed) or {}).get(crit)
        vcurves_list.append({
            "station": v.station,
            "chainage_m": parse_chainage(v.station),
            "ctype": v.ctype,
            "k_value": v.k_value,
            "required_k": req_k,
            "speed_kmh": v.speed_kmh,
            "sight": v.sight or "SSD",
            "length_m": v.length_m,
            "compliant": bool(req_k is None or v.k_value + 1e-6 >= req_k),
        })

    road_tables_list: list[dict[str, Any]] = []
    for kind, rt in (getattr(facts, "road_tables", {}) or {}).items():
        for rr in getattr(rt, "rows", []) or []:
            s, e = min(rr.start, rr.end), max(rr.start, rr.end)
            road_tables_list.append({
                "kind": kind,
                "start_m": s,
                "end_m": e,
                "length_m": float(rr.length_m) if rr.length_m is not None else float(e - s),
                "width_m": _parse_optional_float(rr.width),
                "side": normalise_side(rr.remark),
                "remark": rr.remark or "",
            })

    clearance_specs = [
        {
            "structure_type": str(k).upper(),
            "min_vertical_m": float(vals[0]),
            "min_horizontal_m": float(vals[1]),
        }
        for k, vals in (getattr(facts, "clearance_spec", {}) or {}).items()
        if isinstance(vals, (list, tuple)) and len(vals) >= 2
    ]

    bypasses_list = [
        {
            "name": str(b.get("name") or ""),
            "existing_start_m": b["existing"][0] if b.get("existing") else None,
            "existing_end_m": b["existing"][1] if b.get("existing") else None,
            "design_start_m": b["design"][0] if b.get("design") else None,
            "design_end_m": b["design"][1] if b.get("design") else None,
            "stated_length_km": b.get("stated_length_km"),
        }
        for b in (getattr(facts, "bypasses", []) or [])
    ]

    return {
        "existing_extent": {"start_m": int(existing_ext[0]), "end_m": int(existing_ext[1])}
        if isinstance(existing_ext, (list, tuple)) and len(existing_ext) >= 2
        else None,
        "design_length_km": round(facts.design_length_km, 3) if facts.design_length_km is not None else None,
        "stated_length_km": round(facts.stated_length_km, 3) if facts.stated_length_km is not None else None,
        "kmz_length_km": kmz_length_km,
        "tcs_intervals": tcs_intervals,
        "tcs_gaps": tcs_gaps,
        "road_tables": road_tables_list[:200],
        "clearance_spec": clearance_specs,
        "bypasses": bypasses_list[:50],
        "kmz_tracks": kmz_tracks,
        "kmz_markers": kmz_markers,
        "dxf_drawings": dxf_results or [],
        "curves_summary": {
            "total_hcurves": len(align_curves),
            "total_vcurves": len(vcurves_list),
            "flagged_curves": sharp_curves[:100],
            "hcurves": hcurves[:250],
            "vcurves": vcurves_list[:250],
            "k_values_table": {str(k): v for k, v in k_table.items()},
        },
    }


async def execute_audit_pipeline(
    maker: async_sessionmaker[AsyncSession],
    settings: Settings,
    project_id: uuid.UUID,
    run_id: uuid.UUID,
    actor_id: uuid.UUID,
) -> None:
    vault = VaultService(vault_root=settings.vault_root, kek=settings.kek_bytes())

    async def _set_stage(pct: int, stage: str, status: str = "running") -> None:
        async with get_scoped_db(maker, project_id=project_id, user_id=actor_id) as db:
            run = (await db.execute(select(AuditRun).where(AuditRun.run_id == run_id))).scalar_one()
            run.status = status
            run.progress_pct = pct
            run.current_stage = stage

    try:
        await _set_stage(10, "decrypting_and_precedence")
        doc_uuid_by_name: dict[str, uuid.UUID] = {}
        authoritative_hashes: dict[str, str] = {}
        decrypted_payloads: list[tuple[str, str, bytes]] = []
        aux_texts: list[tuple[str, str]] = []
        kmz_tracks: list[dict[str, Any]] = []
        kmz_markers: list[dict[str, Any]] = []
        kmz_length_km = 0.0
        kmz_stats_by_doc: dict[str, int] = {}
        pptx_stats_by_doc: dict[str, int] = {}
        doc_processing_errors: dict[str, str] = {}
        async with get_scoped_db(maker, project_id=project_id, user_id=actor_id) as db:
            await seed_rule_definitions(db)
            proj = (await db.execute(select(Project).where(Project.project_id == project_id))).scalar_one()
            docs = await resolve_authority_precedence(db, project_id, actor_id=actor_id)
            auth_docs = [d for d in docs if d.is_authoritative]
            doc_uuid_by_name = {d.doc_name: d.document_id for d in docs}
            authoritative_hashes = {d.doc_name: d.sha256 for d in auth_docs}

            for d in auth_docs:
                try:
                    blob = vault.decrypt_all(proj.project_id, proj.wrapped_dek, d.source_file_uri)
                except Exception as exc:
                    doc_processing_errors[str(d.document_id)] = f"Vault decryption failed: {exc}"
                    continue
                decrypted_payloads.append((str(d.document_id), d.doc_name, blob))
                if d.doc_name.lower().endswith(".pptx"):
                    try:
                        pptx = extract_pptx_text(d.doc_name, blob)
                        aux_texts.append((d.doc_name, "\n".join(pptx["slides"])))
                        pptx_stats_by_doc[str(d.document_id)] = int(pptx.get("slide_count") or len(pptx["slides"]))
                    except Exception as exc:
                        doc_processing_errors[str(d.document_id)] = f"PPTX processing failed: {exc}"
                elif d.doc_name.lower().endswith(".kmz"):
                    try:
                        kmz = extract_kmz_coordinates(d.doc_name, blob)
                        aux_texts.append((d.doc_name, " ".join(kmz["placemarks"])))
                        kmz_tracks.extend(kmz.get("tracks", []))
                        kmz_markers.extend(kmz.get("markers", []))
                        kmz_length_km += float(kmz.get("length_km") or 0.0)
                        kmz_stats_by_doc[str(d.document_id)] = int(kmz.get("coordinate_points") or 0)
                    except Exception as exc:
                        doc_processing_errors[str(d.document_id)] = f"KMZ processing failed: {exc}"

        await _set_stage(30, "intel_extraction")
        router = IntelRouter()
        intel = router.process_bundle(decrypted_payloads)
        ds = intel["document_set"]
        sheets = intel["sheets"]
        pdf_metas = intel["pdf_metas"]
        pdf_table_counts = intel.get("pdf_table_counts", {})
        formula_errors = intel["formula_errors"]
        dxf_results = intel.get("dxf_results", [])
        doc_processing_errors.update(intel.get("doc_errors", {}))

        sched_data = extract_schedule_bundle_facts(ds, sheets)
        facts = sched_data["facts"]
        boq_payload = extract_boq_payload(sheets, project_type=proj.project_type)
        align_data = extract_alignment_curves(sheets)
        if align_data["curves"]:
            facts.curves = [item["curve"] for item in align_data["curves"]]
        if align_data["vcurves"]:
            facts.vcurves = align_data["vcurves"]
        if align_data["k_values"]:
            facts.k_values = align_data["k_values"]

        report_data = extract_report_cost_and_contamination(
            ds,
            expected_lane_upgrade=proj.lane_upgrade,
            project_code=proj.code,
            aux_texts=aux_texts,
        )
        chapter_facts = extract_traffic_and_pavement_facts(ds)
        pdf_drawing_results = extract_pdf_drawing_callouts(ds, pdf_metas=pdf_metas)

        # Build authentic per-document completeness signals (zero hardcoded defaults)
        signals: dict[str, dict[str, Any]] = {}
        unreadable_names: set[str] = set()
        dxf_by_name = {str(dr.get("filename") or ""): dr for dr in dxf_results}
        pdf_draw_by_name = {str(pr.get("filename") or ""): pr for pr in pdf_drawing_results}
        chapter_count_by_doc: dict[str, int] = {}
        for rec in chapter_facts.get("records", []):
            dn = str(rec.get("doc_name") or "")
            chapter_count_by_doc[dn] = chapter_count_by_doc.get(dn, 0) + 1
        chapter_unparsed_docs = {
            str(u.get("doc_name") or "") for u in chapter_facts.get("unparsed_docs", [])
        }
        tcs_sheet_present_in_workbook: dict[str, bool] = {}
        for sk in sheets:
            wb_name, sname = sk.split("::", 1) if "::" in sk else (sk, "")
            if "tcs schedule" in sname.lower():
                tcs_sheet_present_in_workbook[wb_name] = True

        for d in auth_docs:
            did_str = str(d.document_id)
            meta = pdf_metas.get(did_str)
            sig: dict[str, Any] = {"fact_count": 0}

            if did_str in doc_processing_errors:
                sig["processing_failed"] = True
                sig["error"] = doc_processing_errors[did_str]
                signals[did_str] = sig
                continue

            if meta and meta.unreadable:
                sig["unreadable"] = True
                sig["error"] = meta.error or "Unreadable PDF"
                unreadable_names.add(d.doc_name)
                signals[did_str] = sig
                continue

            if meta and meta.mean_ocr_conf is not None:
                sig["mean_ocr_conf"] = meta.mean_ocr_conf

            fact_count = 0
            if d.doc_type == "schedule_a":
                fact_count = (
                    len(facts.structures_existing)
                    + len(facts.stated_counts)
                    + (1 if facts.design_extent else 0)
                    + (1 if facts.existing_extent else 0)
                )
                if facts.appendix_a4_empty and fact_count == 0:
                    sig["not_verified_reason"] = "Appendix A-IV empty and no structures or extents parsed"
            elif d.doc_type == "schedule_b":
                fact_count = (
                    len(facts.structures_design)
                    + len(facts.clearance_spec)
                    + sum(len(rt.rows) for rt in facts.road_tables.values())
                    + len(facts.sharp_curves)
                    + len(facts.bypasses)
                    + (1 if facts.design_extent else 0)
                )
            elif d.doc_type == "schedule_d":
                fact_count = sum(
                    1
                    for _lbl, ref in facts.standards_citations
                    if ref is not None and ref.doc_name == d.doc_name
                )
            elif d.doc_type == "boq":
                wb_prefix = f"{d.doc_name}::"
                wb_sheets = [k.split("::", 1)[1].strip() for k in sheets if k.startswith(wb_prefix)]
                recap_hits = 0
                if boq_payload.recap_sheet and boq_payload.recap_sheet in wb_sheets:
                    recap_hits += len(boq_payload.sub_estimates)
                    for val in (
                        boq_payload.stated_total_civil,
                        boq_payload.labour_cess,
                        boq_payload.utility_shifting,
                        boq_payload.total_a,
                        boq_payload.gst,
                    ):
                        if val is not None:
                            recap_hits += 1
                line_hits = sum(1 for item in boq_payload.line_items if item.get("sheet") in wb_sheets)
                tcs_hits = len(facts.tcs_entries) if tcs_sheet_present_in_workbook.get(d.doc_name) else 0
                fact_count = recap_hits + line_hits + tcs_hits
            elif d.doc_type == "tcs_schedule":
                if d.doc_name.lower().endswith((".xlsx", ".xlsm")) and tcs_sheet_present_in_workbook.get(d.doc_name):
                    fact_count = len(facts.tcs_entries)
                else:
                    fact_count = int(pdf_table_counts.get(did_str, 0))
                    if fact_count == 0:
                        sig["not_verified_reason"] = "TCS Schedule PDF readable, but 0 structured TCS tables extracted"
            elif d.doc_type == "alignment":
                wb_prefix = f"{d.doc_name}::"
                align_sheets = {k.split("::", 1)[1].strip() for k in sheets if k.startswith(wb_prefix)}
                h_hits = sum(1 for row in align_data.get("curves", []) if row.get("sheet") in align_sheets)
                v_hits = len(align_data.get("vcurves", [])) if any("vcr" in s.lower() for s in align_sheets) else 0
                k_hits = len(align_data.get("k_values", {})) if any("k values" in s.lower() for s in align_sheets) else 0
                fact_count = h_hits + v_hits + k_hits
            elif d.doc_type == "main_report":
                cost_ref = report_data.get("report_cost_ref")
                cost_hit = 1 if (cost_ref and cost_ref.get("doc_name") == d.doc_name) else 0
                contam_hits = sum(1 for h in report_data.get("contamination_hits", []) if h.get("source") == d.doc_name)
                fact_count = cost_hit + contam_hits
                if fact_count == 0:
                    sig["not_verified_reason"] = "Main Report readable, but 0 structured cost summaries or verified facts extracted"
            elif d.doc_type == "dxf":
                dr = dxf_by_name.get(d.doc_name) or {}
                fact_count = len(dr.get("detected_chainages_m") or []) + len(dr.get("detected_structure_pins") or [])
                if fact_count == 0:
                    sig["not_verified_reason"] = "DXF readable, but 0 chainage or structure annotations extracted"
            elif d.doc_type == "kmz":
                pts = kmz_stats_by_doc.get(did_str, 0)
                fact_count = pts
                sig["not_verified_reason"] = (
                    f"KMZ alignment telemetry parsed ({pts} coordinate points) for corridor viewer; not rule-verified against schedules"
                )
            elif d.doc_type in ("traffic_report", "pavement_report"):
                fact_count = chapter_count_by_doc.get(d.doc_name, 0)
                if fact_count == 0:
                    if d.doc_name in chapter_unparsed_docs:
                        sig["not_verified_reason"] = (
                            f"{d.doc_type} PDF readable, but extractable chapter parameters (length/lane/MSA/CBR) were absent or scanned"
                        )
                    else:
                        sig["not_verified_reason"] = (
                            f"{d.doc_type} readable, but 0 structured chapter parameters extracted"
                        )
            elif d.doc_type in ("plan_profile", "road_furniture", "tcs_drawing"):
                pr = pdf_draw_by_name.get(d.doc_name) or {}
                callouts_cnt = len(pr.get("callouts") or []) + len(pr.get("detected_chainages_m") or [])
                if pr.get("large_drawing_lazy"):
                    fact_count = 0
                    sig["not_verified_reason"] = (
                        f"Large drawing PDF ({pr.get('page_count', 0)} pages > threshold); flagged for manual/targeted verification"
                    )
                else:
                    fact_count = callouts_cnt
                    if fact_count == 0:
                        sig["not_verified_reason"] = (
                            f"{d.doc_type} PDF readable, but 0 vector structure callouts or chainages extracted (likely raster/image drawing)"
                        )
            elif d.doc_type == "patsc_ppt":
                slides_cnt = pptx_stats_by_doc.get(did_str, 0)
                fact_count = 0
                sig["not_verified_reason"] = f"PPTX readable ({slides_cnt} slides scanned for text tokens), no structured domain tables"
            else:
                fact_count = 0
                sig["not_verified_reason"] = (
                    f"Document readable, but no automated domain extractor is implemented for '{d.doc_type}'"
                )

            sig["fact_count"] = fact_count
            signals[did_str] = sig

        await _set_stage(55, "completeness_and_linking")
        from ..linker.structure_linker import link_structures
        async with get_scoped_db(maker, project_id=project_id, user_id=actor_id) as db:
            proj = (await db.execute(select(Project).where(Project.project_id == project_id))).scalar_one()
            if facts.design_extent:
                proj.design_start_m, proj.design_end_m = facts.design_extent
            docs_db = list((await db.execute(select(Document).where(Document.project_id == project_id))).scalars().all())
            await evaluate_completeness(db, proj, docs_db, run_id, extracted_signals=signals)
            link_res = await link_structures(
                db,
                proj,
                sched_data["raw_structures"],
                appendix_a4_populated=not facts.appendix_a4_empty,
            )

        await _set_stage(75, "engines_and_verification")
        boq_doc_name = next((d.doc_name for d in auth_docs if d.doc_type == "boq"), "Cost Estimate.xlsx")
        curve_doc_name = next((d.doc_name for d in auth_docs if d.doc_type == "alignment"), "Curve Reports.xlsx")

        candidates = []
        rule_outcomes_map: dict[str, dict[str, Any]] = {}
        candidates.extend(run_engine_a(
            facts,
            prelink_duplicates=link_res.prelink_duplicates,
            boq_total_a=boq_payload.total_a,
            boq_recap_doc_name=boq_doc_name,
            boq_recap_sheet=boq_payload.recap_sheet or "RECAP",
            report_cost_inr=report_data["report_cost_inr"],
            report_cost_ref=report_data["report_cost_ref"],
            contamination_hits=report_data["contamination_hits"],
            dxf_results=dxf_results,
            pdf_drawing_results=pdf_drawing_results,
            chapter_facts=chapter_facts,
            expected_lane_upgrade=proj.lane_upgrade,
            outcomes_out=rule_outcomes_map,
        ))
        candidates.extend(run_engine_b(
            facts,
            boq_payload,
            cost_doc_name=boq_doc_name,
            formula_errors=formula_errors,
            has_workbooks=bool(sheets),
            outcomes_out=rule_outcomes_map,
        ))
        candidates.extend(run_engine_c(
            facts,
            curve_rows=align_data["curves"] if align_data["curves"] else None,
            curve_doc_name=curve_doc_name,
            lane_upgrade=proj.lane_upgrade,
            outcomes_out=rule_outcomes_map,
        ))

        verifier = EvidenceVerifier(
            ds=ds,
            sheets=sheets,
            doc_uuid_by_name=doc_uuid_by_name,
            unreadable_doc_names=unreadable_names,
        )
        verified_items = []
        for cand in candidates:
            v_status, v_evs = verifier.verify(cand.evidence)
            if getattr(cand, "force_manual_verification", False) and v_status == "Evidence verified":
                v_status = "Needs manual verification"
            verified_items.append((cand, v_status, [e.model_dump(mode="json") for e in v_evs]))

        async with get_scoped_db(maker, project_id=project_id, user_id=actor_id) as db:
            emitted = await reconcile_reaudit_findings(
                db,
                project_id,
                run_id,
                verified_items,
                actor_id=actor_id,
                authoritative_doc_hashes=authoritative_hashes,
            )
            corridor_meta = _build_corridor_telemetry(
                facts=facts,
                align_curves=align_data.get("curves", []),
                kmz_tracks=kmz_tracks,
                kmz_markers=kmz_markers,
                kmz_length_km=round(kmz_length_km, 3),
                dxf_results=dxf_results,
            )
            overview_meta = {
                "documents_count": len(auth_docs),
                "pages_indexed": int(getattr(ds, "total_pages", 0) or 0),
                "dxf_entities_total": sum(int(d.get("entity_count") or 0) for d in dxf_results),
                "compared_summary": {
                    "civil_cost_inr": facts.cost.stated_total_civil if facts.cost else None,
                    "labour_cess_inr": facts.cost.labour_cess if facts.cost else None,
                    "gst_inr": facts.cost.gst if facts.cost else None,
                    "total_a_inr": boq_payload.total_a,
                    "hcurves_count": len(align_data.get("curves", [])),
                    "vcurves_count": len(getattr(facts, "vcurves", []) or []),
                    "structures_design_count": len(getattr(facts, "structures_design", []) or []),
                    "structures_existing_count": len(getattr(facts, "structures_existing", []) or []),
                    "tcs_segments_count": len(getattr(facts, "tcs_entries", []) or getattr(facts, "tcs_map", []) or []),
                    "design_length_km": round(facts.design_length_km, 3) if facts.design_length_km is not None else None,
                    "stated_length_km": round(facts.stated_length_km, 3) if facts.stated_length_km is not None else None,
                    "road_tables": {
                        name: round(rt.summed_length, 1)
                        for name, rt in (getattr(facts, "road_tables", {}) or {}).items()
                    },
                },
            }
            findings_snapshot = [
                {
                    "finding_id": str(f.finding_id),
                    "rule_id": f.rule_id,
                    "engine": f.engine,
                    "severity": f.severity,
                    "title": f.title,
                    "status": f.status,
                    "fingerprint": f.fingerprint,
                    "chainage_m": f.chainage_m,
                    "prior_finding_id": str(f.prior_finding_id) if f.prior_finding_id else None,
                }
                for f in emitted
            ]
            auth_docs_snapshot = [
                {
                    "document_id": str(d.document_id),
                    "doc_name": d.doc_name,
                    "doc_type": d.doc_type,
                    "revision_number": d.revision_number,
                    "revision_seq": d.revision_seq,
                    "status": d.status,
                    "sha256": d.sha256[:12],
                }
                for d in auth_docs
            ]
            run = (await db.execute(select(AuditRun).where(AuditRun.run_id == run_id))).scalar_one()
            run.status = "completed"
            run.progress_pct = 100
            run.current_stage = "completed"
            run.completed_at = datetime.now(timezone.utc)
            run.metrics_json = {
                "structures_linked": len(link_res.structures),
                "uncertain_matches": len(link_res.uncertain_matches),
                "findings_total": len(emitted),
                "rule_outcomes": rule_outcomes_map,
                "corridor": corridor_meta,
                "overview": overview_meta,
                "findings_snapshot": findings_snapshot,
                "authoritative_docs_snapshot": auth_docs_snapshot,
            }
            await record_audit_event(
                db,
                project_id=project_id,
                actor_id=actor_id,
                action="AUDIT_RUN_COMPLETED",
                resource_type="audit_run",
                resource_id=str(run_id),
                details=run.metrics_json,
            )
    except Exception as exc:
        async with get_scoped_db(maker, project_id=project_id, user_id=actor_id) as db:
            failed_run = (await db.execute(select(AuditRun).where(AuditRun.run_id == run_id))).scalar_one_or_none()
            if failed_run is not None:
                failed_run.status = "failed"
                failed_run.current_stage = "failed"
                failed_run.error_detail = f"{type(exc).__name__}: {exc}"
                failed_run.completed_at = datetime.now(timezone.utc)
