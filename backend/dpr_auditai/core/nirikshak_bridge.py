"""Safe import bridge to the sibling `nirikshak` deterministic prototype package."""

from __future__ import annotations

import sys
from pathlib import Path

_NIRIKSHAK_ROOT = Path(__file__).resolve().parents[3] / "nirikshak"


def ensure_nirikshak_on_path() -> Path:
    root_str = str(_NIRIKSHAK_ROOT)
    if _NIRIKSHAK_ROOT.is_dir() and root_str not in sys.path:
        sys.path.insert(0, root_str)
    return _NIRIKSHAK_ROOT
