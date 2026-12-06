"""Regression and integration tests for NIRIKSHAK."""

from __future__ import annotations

import io
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from nirikshak.extract.bundle import BundleFacts, Structure, build_facts
from nirikshak.harness import run_harness
from nirikshak.ingest.loader import (
    DocumentSet,
    attach_spreadsheets,
    default_bundle_dir,
    load_bundle,
    stage_uploaded_files,
)
from nirikshak.render import crop_with_context, page_with_highlight
from nirikshak.rules.engine import (
    r001_appendix_a4,
    r006_counts,
    r008_duplicates,
    r013_length,
    r016_pup_clearance,
    run_audit,
)


class RuleNullSafetyTests(unittest.TestCase):
    """Rules must handle missing Schedule docs or SourceRef objects gracefully."""

    def test_rules_handle_missing_schedule_docs_and_sources(self) -> None:
        empty_ds = DocumentSet(root=".", docs=[])
        facts = BundleFacts(
            ds=empty_ds,
            appendix_a4_empty=True,
            design_extent=(116670, 172900),
            existing_extent=(116670, 173025),
            stated_length_km=56.355,
            stated_counts={"MINOR_BRIDGE": 20},
            clearance_spec={"VUP": (5.5, 20.0)},
            structures_existing=[Structure(kind="MINOR_BRIDGE", chainage=120000, basis="existing")],
            structures_design=[
                Structure(kind="PUP", chainage=121000, basis="design", clearance_m=3.0),
                Structure(kind="VUP", chainage=122000, basis="design"),
                Structure(kind="VUP", chainage=122000, basis="design"),
            ],
        )

        self.assertEqual(len(r001_appendix_a4(facts).observations), 1)
        self.assertEqual(len(r006_counts(facts).observations), 1)
        self.assertEqual(len(r008_duplicates(facts).observations), 1)
        self.assertEqual(len(r013_length(facts).observations), 1)
        self.assertEqual(len(r016_pup_clearance(facts).observations), 1)

    def test_default_bundle_dir_prefers_env_override(self) -> None:
        old = os.environ.get("NIRIKSHAK_BUNDLE")
        try:
            os.environ["NIRIKSHAK_BUNDLE"] = "/custom/bundle/path"
            self.assertEqual(default_bundle_dir(str(REPO_ROOT)), "/custom/bundle/path")
            os.environ.pop("NIRIKSHAK_BUNDLE", None)
            self.assertTrue(default_bundle_dir(str(REPO_ROOT)).endswith(os.path.join("samples", "nh-753b-sample")))
        finally:
            if old is not None:
                os.environ["NIRIKSHAK_BUNDLE"] = old
            else:
                os.environ.pop("NIRIKSHAK_BUNDLE", None)


class SampleBundleIntegrationTests(unittest.TestCase):
    """End-to-end verification on the synthetic NH-753B sample bundle."""

    def test_sample_bundle_audit_harness_and_render(self) -> None:
        sample_dir = REPO_ROOT / "samples" / "nh-753b-sample"
        if not sample_dir.is_dir():
            self.skipTest("sample bundle not generated")

        ds = load_bundle(str(sample_dir), use_cache=False)
        sheets = attach_spreadsheets(ds, str(sample_dir))
        facts = build_facts(ds, sheets)
        result = run_audit(facts)

        self.assertEqual(result.rules_run, 19)
        self.assertEqual(result.checks_passed, 12)
        self.assertEqual(len(result.observations), 7)

        report = run_harness(facts)
        self.assertEqual(report.injected, 12)
        self.assertEqual(report.detected, 12)
        self.assertEqual(report.recall, 1.0)
        self.assertEqual(report.precision, 1.0)
        self.assertEqual(report.collateral, 0)

        # Verify evidence rendering works on observations that carry PDF refs
        rendered = 0
        for ob in result.observations:
            for ref in ob.evidence:
                if ref.page and ds.by_name(ref.doc_name):
                    img = page_with_highlight(ds, ref, dpi=72)
                    self.assertIsNotNone(img)
                    crop_with_context(ds, ref, dpi=100)
                    rendered += 1
                    break
        self.assertGreaterEqual(rendered, 4)


class UploadStagingTests(unittest.TestCase):
    """Browser file and ZIP upload staging with path-traversal protection."""

    def test_stage_direct_sample_files_and_zip(self) -> None:
        sample_dir = REPO_ROOT / "samples" / "nh-753b-sample"
        if not sample_dir.is_dir():
            self.skipTest("sample bundle not generated")

        pdf_path = sample_dir / "Schedule A (NH-753B).pdf"
        xlsx_path = sample_dir / "Cost Estimate - Road works (R4).xlsx"

        with tempfile.TemporaryDirectory() as tmp:
            staged_dir = stage_uploaded_files(
                [
                    (pdf_path.name, pdf_path.read_bytes()),
                    (xlsx_path.name, xlsx_path.read_bytes()),
                ],
                dest_root=tmp,
            )
            # Re-staging identical bytes returns the same cached directory
            self.assertEqual(
                stage_uploaded_files(
                    [
                        (pdf_path.name, pdf_path.read_bytes()),
                        (xlsx_path.name, xlsx_path.read_bytes()),
                    ],
                    dest_root=tmp,
                ),
                staged_dir,
            )
            ds = load_bundle(staged_dir, use_cache=False)
            sheets = attach_spreadsheets(ds, staged_dir)
            self.assertEqual(len(ds), 1)
            self.assertTrue(any("RECAPULATION" in k.upper() for k in sheets))

            # ZIP upload path
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as zf:
                zf.writestr("nested/Schedule A (NH-753B).pdf", pdf_path.read_bytes())
                zf.writestr("nested/ignored.txt", b"ignore me")
            zip_dir = stage_uploaded_files([("bundle.zip", buf.getvalue())], dest_root=tmp)
            ds_zip = load_bundle(zip_dir, use_cache=False)
            self.assertEqual(len(ds_zip), 1)

    def test_stage_rejects_zipslip_and_unsupported_uploads(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as zf:
                zf.writestr("../escape.pdf", b"%PDF-1.4")
            with self.assertRaises(ValueError):
                stage_uploaded_files([("bad.zip", buf.getvalue())], dest_root=tmp)

            with self.assertRaises(ValueError):
                stage_uploaded_files([("notes.txt", b"hello")], dest_root=tmp)

            with self.assertRaises(ValueError):
                stage_uploaded_files([], dest_root=tmp)


if __name__ == "__main__":
    unittest.main()
