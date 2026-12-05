from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.validation_evidence import (  # noqa: E402
    audit_validation_evidence,
    export_quality_report,
    load_validation_evidence,
)


MATRIX = (
    REPO_ROOT / "artifacts" / "validation" / "P0_P4_validation_evidence_matrix_v0.1.csv"
)


class TestValidationEvidence(unittest.TestCase):
    def test_repository_matrix_passes_all_checks(self) -> None:
        records = load_validation_evidence(MATRIX)
        report = audit_validation_evidence(records)
        self.assertEqual(len(records), 25)
        self.assertTrue(report["all_quality_checks_passed"])
        self.assertEqual(
            report["current_conclusion"]["end_to_end_field_validation"],
            "not_available",
        )
        self.assertFalse(report["current_conclusion"]["reference_model_outputs_are_truth"])

    def test_reference_model_cannot_be_relabeled_as_field_truth(self) -> None:
        records = load_validation_evidence(MATRIX)
        altered = [dict(record) for record in records]
        reference = next(
            record for record in altered if record["evidence_grade"] == "C"
        )
        reference["truth_role"] = "direct_field_measurement"
        report = audit_validation_evidence(altered)
        self.assertFalse(report["quality_checks"]["model_outputs_not_labeled_as_field_truth"])
        self.assertFalse(report["all_quality_checks_passed"])

    def test_quality_report_is_exported_with_source_hash(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "quality.json"
            report = export_quality_report(MATRIX, output)
            restored = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(restored["source_sha256"], report["source_sha256"])
            self.assertEqual(len(restored["source_sha256"]), 64)
            self.assertTrue(restored["all_quality_checks_passed"])


if __name__ == "__main__":
    unittest.main()
