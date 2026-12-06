"""Tests for extended chainage parsing and side/direction spatial normalisation."""

from __future__ import annotations

from dpr_auditai.core.spatial import (
    make_canonical_key,
    normalise_direction,
    normalise_side,
    parse_chainage,
)


def test_chainage_decimal_suffix_and_bounds() -> None:
    assert parse_chainage("116+670.00m") == 116670
    assert parse_chainage("118+861.38m") == 118861
    assert parse_chainage("116+670") == 116670
    assert parse_chainage("118/745") == 118745
    assert parse_chainage("km 512.400", allow_bare_decimal=True, max_km=2000.0) == 512400
    assert parse_chainage("5.50") is None


def test_side_direction_and_basis_isolated_key() -> None:
    assert normalise_side("LHS service road") == "LHS"
    assert normalise_side("RHS") == "RHS"
    assert normalise_side("Both Sides (BHS)") == "BHS"
    assert normalise_direction("Increasing chainage") == "INCREASING"

    k1 = make_canonical_key("NH-753B", "existing", "MINOR_BRIDGE", 121325, "LHS")
    k2 = make_canonical_key("NH-753B", "design", "MINOR_BRIDGE", 121325, "LHS")
    assert k1 != k2
    assert k1 == "NH-753B:EXISTING:MINOR_BRIDGE:121325:LHS"
