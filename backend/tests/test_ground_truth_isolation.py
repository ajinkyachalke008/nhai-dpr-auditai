"""Verify ground_truth suite isolation from nirikshak.harness and end-to-end metrics."""

from __future__ import annotations

import ast
import asyncio
import sys
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
if str(WORKSPACE_ROOT) not in sys.path:
    sys.path.insert(0, str(WORKSPACE_ROOT))

from ground_truth import runner as gt_runner  # noqa: E402


def test_ground_truth_isolated_from_harness_and_passes(tmp_path) -> None:
    src = Path(gt_runner.__file__).read_text(encoding="utf-8")
    tree = ast.parse(src)
    imported_modules = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported_modules.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported_modules.add(node.module)
    assert not any("harness" in m for m in imported_modules)

    report = asyncio.run(gt_runner.run_all(tmp_path / "cases"))
    assert len(report["cases"]) == 5
    metrics = report["verified_end_to_end"]
    assert metrics["precision"] == 1.0
    assert metrics["recall"] == 1.0
    assert metrics["f1"] == 1.0
