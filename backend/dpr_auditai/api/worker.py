"""Background audit pipeline executing Intel -> Precedence -> Linker -> Engines A/B/C -> Verifier."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from ..config import Settings
from ..db.models import AuditRun, Document, Project
from ..db.session import get_scoped_db
from ..engines.engine_a import run_engine_a
from ..engines.engine_b import run_engine_b
from ..engines.engine_c import run_engine_c
from ..engines.rule_catalog import seed_rule_definitions
from ..extractors.alignment import extract_alignment_curves
from ..extractors.auxiliary import extract_kmz_coordinates, extract_pptx_text
from ..extractors.boq import extract_boq_payload
from ..extractors.reports import extract_report_cost_and_contamination
from ..extractors.schedules import extract_schedule_bundle_facts
from ..intel.router import IntelRouter
from ..lifecycle.reaudit import reconcile_reaudit_findings
from ..registry.completeness import evaluate_completeness
from ..registry.precedence import resolve_authority_precedence
from ..security import VaultService, record_audit_event
from ..verifier.seven_point import EvidenceVerifier


def _build_corridor_telemetry(
    *,
    facts: Any,
    align_curves: list[dict[str, Any]],
    kmz_tracks: list[dict[str, Any]],
    kmz_markers: list[dict[str, Any]],
    kmz_length_km: float,
) -> dict[str, Any]:
    """Compute covered/gap TCS segments, sharp curve markers, and KMZ track telemetry."""
    extent = facts.design_extent
    raw_intervals: list[tuple[int, int, str]] = []
    for entry in getattr(facts, "tcs_entries", []) or []:
        s, e = min(entry.start, entry.end), max(entry.start, entry.end)
        if e > s:
            raw_intervals.append((s, e, str(entry.tcs_no or entry.tcs_type or "TCS")))
    if not raw_intervals:
        for rr in getattr(facts, "tcs_map", []) or []:
            s, e = min(rr.start, rr.end), max(rr.start, rr.end)
            if e > s:
                raw_intervals.append((s, e, str(rr.remark or "TCS")))

    raw_intervals.sort(key=lambda item: item[0])
    tcs_intervals = [{"start_m": s, "end_m": e, "label": lbl} for s, e, lbl in raw_intervals]

    tcs_gaps: list[dict[str, Any]] = []
    if extent and raw_intervals:
        ext_start, ext_end = min(extent[0], extent[1]), max(extent[0], extent[1])
        cursor = ext_start
        for s, e, _lbl in raw_intervals:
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
    for row in align_curves:
        c = row.get("curve")
        if c is None:
            continue
        below_min = bool(c.radius_m is not None and c.min_radius_m is not None and c.radius_m < c.min_radius_m)
        below_speed = bool(c.speed_kmh is not None and c.speed_kmh < 80.0)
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

    return {
        "design_length_km": round(facts.design_length_km, 3) if facts.design_length_km is not None else None,
        "stated_length_km": round(facts.stated_length_km, 3) if facts.stated_length_km is not None else None,
        "kmz_length_km": kmz_length_km,
        "tcs_intervals": tcs_intervals,
        "tcs_gaps": tcs_gaps,
        "kmz_tracks": kmz_tracks,
        "kmz_markers": kmz_markers,
        "curves_summary": {
            "total_hcurves": len(align_curves),
            "total_vcurves": len(getattr(facts, "vcurves", []) or []),
            "flagged_curves": sharp_curves[:100],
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
        async with get_scoped_db(maker, project_id=project_id, user_id=actor_id) as db:
            await seed_rule_definitions(db)
            proj = (await db.execute(select(Project).where(Project.project_id == project_id))).scalar_one()
            docs = await resolve_authority_precedence(db, project_id, actor_id=actor_id)
            auth_docs = [d for d in docs if d.is_authoritative]
            doc_uuid_by_name = {d.doc_name: d.document_id for d in docs}
            authoritative_hashes = {d.doc_name: d.sha256 for d in auth_docs}

            for d in auth_docs:
                blob = vault.decrypt_all(proj.project_id, proj.wrapped_dek, d.source_file_uri)
                decrypted_payloads.append((str(d.document_id), d.doc_name, blob))
                if d.doc_name.lower().endswith(".pptx"):
                    try:
                        pptx = extract_pptx_text(d.doc_name, blob)
                        aux_texts.append((d.doc_name, "\n".join(pptx["slides"])))
                    except Exception:
                        pass
                elif d.doc_name.lower().endswith(".kmz"):
                    try:
                        kmz = extract_kmz_coordinates(d.doc_name, blob)
                        aux_texts.append((d.doc_name, " ".join(kmz["placemarks"])))
                        kmz_tracks.extend(kmz.get("tracks", []))
                        kmz_markers.extend(kmz.get("markers", []))
                        kmz_length_km += float(kmz.get("length_km") or 0.0)
                    except Exception:
                        pass

        await _set_stage(30, "intel_extraction")
        router = IntelRouter()
        intel = router.process_bundle(decrypted_payloads)
        ds = intel["document_set"]
        sheets = intel["sheets"]
        pdf_metas = intel["pdf_metas"]
        formula_errors = intel["formula_errors"]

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

        # Build completeness signals
        signals: dict[str, dict[str, Any]] = {}
        unreadable_names: set[str] = set()
        for d in auth_docs:
            meta = pdf_metas.get(str(d.document_id))
            sig: dict[str, Any] = {"fact_count": 1}
            if meta:
                if meta.unreadable:
                    sig["unreadable"] = True
                    sig["error"] = meta.error or "Unreadable PDF"
                    unreadable_names.add(d.doc_name)
                if meta.mean_ocr_conf is not None:
                    sig["mean_ocr_conf"] = meta.mean_ocr_conf
            if d.doc_type == "schedule_a" and facts.appendix_a4_empty and len(facts.structures_existing) == 0:
                sig["not_verified_reason"] = "Appendix A-IV empty and no structures parsed"
            signals[str(d.document_id)] = sig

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
        candidates.extend(run_engine_a(
            facts,
            prelink_duplicates=link_res.prelink_duplicates,
            boq_total_a=boq_payload.total_a,
            boq_recap_doc_name=boq_doc_name,
            boq_recap_sheet=boq_payload.recap_sheet or "RECAP",
            report_cost_inr=report_data["report_cost_inr"],
            report_cost_ref=report_data["report_cost_ref"],
            contamination_hits=report_data["contamination_hits"],
        ))
        candidates.extend(run_engine_b(
            facts,
            boq_payload,
            cost_doc_name=boq_doc_name,
            formula_errors=formula_errors,
        ))
        candidates.extend(run_engine_c(
            facts,
            curve_rows=align_data["curves"] if align_data["curves"] else None,
            curve_doc_name=curve_doc_name,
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
            )
            overview_meta = {
                "documents_count": len(auth_docs),
                "pages_indexed": int(getattr(ds, "total_pages", 0) or 0),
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
            run = (await db.execute(select(AuditRun).where(AuditRun.run_id == run_id))).scalar_one()
            run.status = "completed"
            run.progress_pct = 100
            run.current_stage = "completed"
            run.completed_at = datetime.now(timezone.utc)
            run.metrics_json = {
                "structures_linked": len(link_res.structures),
                "uncertain_matches": len(link_res.uncertain_matches),
                "findings_total": len(emitted),
                "corridor": corridor_meta,
                "overview": overview_meta,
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
