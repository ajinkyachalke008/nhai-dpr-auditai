"""Isolated Ground-Truth Evaluation endpoint (/api/v1/evaluation)."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, Depends

from ...security import UserContext, require_role
from ..deps import get_current_user

router = APIRouter(prefix="/evaluation", tags=["evaluation"])

_WORKSPACE_ROOT = Path(__file__).resolve().parents[4]


@router.get("")
async def get_evaluation_metrics(user: UserContext = Depends(get_current_user)) -> dict:
    require_role(user.global_role, ("admin", "reviewing_officer", "auditor"))
    gt_path = _WORKSPACE_ROOT / "ground_truth" / "evaluation_report.json"
    harness_path = _WORKSPACE_ROOT / "nirikshak" / "outputs" / "accuracy.json"

    gt_data = json.loads(gt_path.read_text(encoding="utf-8")) if gt_path.is_file() else {"status": "not_yet_executed", "cases": []}
    harness_data = json.loads(harness_path.read_text(encoding="utf-8")) if harness_path.is_file() else None
    return {
        "ground_truth": gt_data,
        "synthetic_harness_isolated": harness_data,
    }
