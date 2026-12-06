from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.stage_evaluation import (  # noqa: E402
    audit_stage_evaluation_suite,
    evaluate_p3_case,
    evaluate_p4_coverage,
)


P3_SUITE_PATH = (
    REPO_ROOT / "artifacts" / "validation" / "p3_stage_evaluation_cases_v0.1.json"
)
P4_SUITE_PATH = (
    REPO_ROOT / "artifacts" / "validation" / "p4_stage_evaluation_cases_v0.1.json"
)


class TestP3P4StageEvaluation(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.p3_suite = json.loads(P3_SUITE_PATH.read_text(encoding="utf-8"))
        cls.p4_suite = json.loads(P4_SUITE_PATH.read_text(encoding="utf-8"))

    def test_p3_suite_contains_seven_numeric_table_rows(self) -> None:
        audit = audit_stage_evaluation_suite(self.p3_suite)
        self.assertTrue(audit["all_quality_checks_passed"])
        self.assertEqual(audit["case_count"], 7)
        self.assertAlmostEqual(self.p3_suite["cases"][0]["target"]["value"], 0.001)

    def test_p3_uses_frozen_coefficient_and_measured_velocity_head(self) -> None:
        result = evaluate_p3_case(self.p3_suite["cases"][0])
        self.assertEqual(result["model_coefficient_si"], 1.45)
        self.assertGreater(result["velocity_head_m"], 0)
        self.assertGreater(
            result["predicted_discharge_m3_s"],
            result["static_head_only_prediction_m3_s"],
        )

    def test_p4_cases_preserve_single_vs_repeated_overtopping_outcomes(self) -> None:
        audit = audit_stage_evaluation_suite(self.p4_suite)
        self.assertTrue(audit["all_quality_checks_passed"])
        single = next(
            case for case in self.p4_suite["cases"] if "SINGLE" in case["case_id"]
        )
        repeated = [
            case for case in self.p4_suite["cases"] if "SEICHE" in case["case_id"]
        ]
        self.assertFalse(single["target"]["value"])
        self.assertTrue(all(case["target"]["value"] for case in repeated))

    def test_p4_coverage_is_zero_without_imputing_missing_measurements(self) -> None:
        report = evaluate_p4_coverage(self.p4_suite)
        self.assertEqual(report["case_count"], 4)
        self.assertEqual(report["scorable_case_count"], 0)
        self.assertEqual(report["coverage_fraction"], 0.0)
        self.assertTrue(
            all(row["current_adapter_prediction"] is None for row in report["records"])
        )

    def test_p4_target_tampering_fails_content_hash(self) -> None:
        altered = copy.deepcopy(self.p4_suite)
        altered["cases"][0]["target"]["value"] = True
        audit = audit_stage_evaluation_suite(altered)
        self.assertFalse(audit["quality_checks"]["case_content_hash_matches"])


if __name__ == "__main__":
    unittest.main()
