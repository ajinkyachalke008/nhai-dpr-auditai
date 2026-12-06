# Isolated Ground-Truth Evaluation Suite (`ground_truth`)

Independent, leakage-free evaluation benchmark validating DPR-AuditAI precision, recall, F1, and 7-point evidence verification against hand-authored multi-document highway DPR bundles (`TEST-001`..`TEST-005`).

> See the root overview at [`../README.md`](../README.md).

---

## Isolation Guarantee

- Engine runtime modules under [`backend/dpr_auditai/`](../backend/dpr_auditai) never import `ground_truth`.
- Enforced automatically by [`backend/tests/test_ground_truth_isolation.py`](../backend/tests/test_ground_truth_isolation.py).

---

## Test Suite Breakdown

Measured from [`evaluation_report.json`](evaluation_report.json):

| Case ID | Bundle Scope | Expected Findings | Verified Findings | Precision | Recall | F1 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `TEST-001` | Baseline schedules A–D + Cost Estimate | `0` | `0` | `1.0` | `1.0` | `1.0` |
| `TEST-002` | Schedules A–D defect pair | `2` | `2` | `1.0` | `1.0` | `1.0` |
| `TEST-003` | Cost Estimate arithmetic & schedule checks | `2` | `2` | `1.0` | `1.0` | `1.0` |
| `TEST-004` | Curve Reports (`IRC:SP:84-2019` geometry) | `1` | `1` | `1.0` | `1.0` | `1.0` |
| `TEST-005` | Multi-revision Schedule D (`R1` vs `R2` precedence suppression) | `0` | `0` | `1.0` | `1.0` | `1.0` |
| **Aggregate** | **End-to-End Pipeline + 7-Point Verifier** | **`5`** | **`5`** | **`1.0`** | **`1.0`** | **`1.0`** |

- **Field extraction accuracy**: `1.0`
- **Evidence verification rate**: `1.0` (`5/5` verified)

---

## Run Evaluation

```bash
# Execute from repository root using the backend Python environment
backend\.venv\Scripts\python.exe -m ground_truth.runner
```

Execution output summarizes overall `precision`, `recall`, `f1`, and `evidence_verification_rate` and refreshes [`evaluation_report.json`](evaluation_report.json).
