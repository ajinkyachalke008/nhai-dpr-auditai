"""Intra-schedule R008 pre-link check + canonical structure linking & Disambiguation Queue."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.spatial import fmt, make_canonical_key
from ..db.models import Project, Structure, UncertainMatch


@dataclass
class LinkResult:
    structures: list[Structure] = field(default_factory=list)
    uncertain_matches: list[UncertainMatch] = field(default_factory=list)
    prelink_duplicates: list[dict[str, Any]] = field(default_factory=list)


def run_prelink_r008(raw_structures: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Detect intra-schedule duplicates BEFORE canonical linking merges structures."""
    seen: dict[tuple[str, str, int, str], dict[str, Any]] = {}
    dups: list[dict[str, Any]] = []
    for rec in raw_structures:
        basis = str(rec.get("chainage_basis", "design")).lower()
        stype = str(rec.get("structure_type", "")).upper()
        ch = int(rec["chainage_m"])
        side = str(rec.get("side", "UNKNOWN")).upper()
        key = (basis, stype, ch, side)
        if key in seen:
            dups.append({
                "structure_type": stype,
                "chainage_m": ch,
                "chainage_basis": basis,
                "side": side,
                "first": seen[key],
                "duplicate": rec,
            })
        else:
            seen[key] = rec
    return dups


async def link_structures(
    db: AsyncSession,
    project: Project,
    raw_structures: list[dict[str, Any]],
    *,
    appendix_a4_populated: bool = False,
) -> LinkResult:
    """Link extracted structure rows into Canonical Project Model or queue uncertain_matches."""
    prelink_dups = run_prelink_r008(raw_structures)

    # Clear prior unlinked state for fresh audit pass (preserve resolved disambiguations if needed)
    await db.execute(delete(UncertainMatch).where(UncertainMatch.project_id == project.project_id, UncertainMatch.status == "pending"))
    existing_res = await db.execute(select(Structure).where(Structure.project_id == project.project_id))
    by_key: dict[str, Structure] = {s.canonical_key: s for s in existing_res.scalars().all()}

    created_or_updated: dict[str, Structure] = dict(by_key)
    queued: list[UncertainMatch] = []

    for rec in raw_structures:
        basis = str(rec.get("chainage_basis", "design")).lower()
        stype = str(rec.get("structure_type", "STRUCTURE")).upper()
        ch = int(rec["chainage_m"])
        side = str(rec.get("side", "UNKNOWN")).upper()
        direction = str(rec.get("direction", "UNKNOWN")).upper()
        ckey = make_canonical_key(project.code, basis, stype, ch, side)

        # Look for near-chainage / cross-basis / side-conflict ambiguity against already-linked structures
        near_candidates: list[tuple[int, Structure, str]] = []
        for s in created_or_updated.values():
            if s.structure_type != stype:
                continue
            delta = abs(s.chainage_m - ch)
            if s.canonical_key == ckey:
                continue
            if delta <= 150:
                if s.chainage_basis != basis and not appendix_a4_populated:
                    near_candidates.append((delta, s, "missing_appendix_a4_cross_basis"))
                elif s.side != side and "UNKNOWN" not in (s.side, side):
                    near_candidates.append((delta, s, "side_conflict"))
                elif 10 < delta <= 150:
                    near_candidates.append((delta, s, "chainage_offset_10_to_150m"))

        # Upsert primary basis-isolated canonical structure
        if ckey in created_or_updated:
            st_obj = created_or_updated[ckey]
            ev_list = list(st_obj.source_evidence or [])
            if rec.get("source"):
                ev_list.append(rec["source"])
            st_obj.source_evidence = ev_list
        else:
            st_obj = Structure(
                structure_id=uuid.uuid4(),
                project_id=project.project_id,
                canonical_key=ckey,
                structure_type=stype,
                chainage_m=ch,
                start_chainage_m=rec.get("start_chainage_m"),
                end_chainage_m=rec.get("end_chainage_m"),
                chainage_basis=basis,
                side=side,
                direction=direction,
                engineering_details=rec.get("engineering_details", {}),
                boq_details=rec.get("boq_details", {}),
                source_evidence=[rec["source"]] if rec.get("source") else [],
            )
            db.add(st_obj)
            created_or_updated[ckey] = st_obj

        if near_candidates:
            top_delta, _top_s, reason = sorted(near_candidates, key=lambda x: x[0])[0]
            conf = max(0.25, round(1.0 - (top_delta / 200.0), 3))
            um = UncertainMatch(
                match_id=uuid.uuid4(),
                project_id=project.project_id,
                source_record={
                    "structure_type": stype,
                    "chainage_m": ch,
                    "chainage_label": fmt(ch),
                    "chainage_basis": basis,
                    "side": side,
                    "source": rec.get("source"),
                },
                candidate_structures=[
                    {
                        "structure_id": str(cand.structure_id),
                        "canonical_key": cand.canonical_key,
                        "chainage_m": cand.chainage_m,
                        "chainage_label": fmt(cand.chainage_m),
                        "chainage_basis": cand.chainage_basis,
                        "side": cand.side,
                        "delta_m": dlt,
                    }
                    for dlt, cand, _r in sorted(near_candidates, key=lambda x: x[0])[:5]
                ],
                uncertainty_reason=reason,
                confidence=conf,
                status="pending",
            )
            db.add(um)
            queued.append(um)

    await db.flush()
    return LinkResult(
        structures=list(created_or_updated.values()),
        uncertain_matches=queued,
        prelink_duplicates=prelink_dups,
    )
