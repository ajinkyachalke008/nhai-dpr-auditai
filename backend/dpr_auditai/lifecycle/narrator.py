"""Optional Priority 3 local-only constrained narrator (off by default, number-verified)."""

from __future__ import annotations

import re
from typing import Callable, Optional

from ..config import Settings, get_settings
from ..core.schemas import SevenPointEvidence
from ..security.egress_guard import assert_no_external_ai_egress

_NUM_RX = re.compile(r"\b\d+(?:,\d+)*(?:\.\d+)?\b")


def validate_narration_numbers(narration: str, evidences: list[SevenPointEvidence]) -> bool:
    """Reject any narration that introduces numeric tokens absent from verified evidence."""
    allowed_blob = " ".join(
        f"{e.value} {e.quote} {e.comparison_pair} {e.tolerance} {e.page or ''}"
        for e in evidences
    )
    allowed_nums = {n.replace(",", "") for n in _NUM_RX.findall(allowed_blob)}
    for n in _NUM_RX.findall(narration):
        norm = n.replace(",", "")
        if norm not in allowed_nums:
            return False
    return True


def narrate_finding_local(
    finding_text: str,
    evidences: list[SevenPointEvidence],
    *,
    llm_call: Optional[Callable[[str], str]] = None,
    settings: Optional[Settings] = None,
) -> str:
    cfg = settings or get_settings()
    if not cfg.enable_local_narration or llm_call is None:
        return finding_text
    assert_no_external_ai_egress(cfg)
    candidate = llm_call(finding_text).strip()
    if not candidate or not validate_narration_numbers(candidate, evidences):
        return finding_text
    return candidate
