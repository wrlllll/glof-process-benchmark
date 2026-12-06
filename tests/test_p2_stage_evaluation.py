from __future__ import annotations

import copy
import json
import math
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.stage_evaluation import (  # noqa: E402
    audit_stage_evaluation_suite,
    evaluate_p2_boundary_case,
)


SUITE_PATH = (
    REPO_ROOT / "artifacts" / "validation" / "p2_stage_evaluation_cases_v0.1.json"
)


class TestP2StageEvaluation(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.suite = json.loads(SUITE_PATH.read_text(encoding="utf-8"))

    def test_repository_suite_has_41_runs_by_6_downstream_probes(self) -> None:
        audit = audit_stage_evaluation_suite(self.suite)
        self.assertTrue(audit["all_quality_checks_passed"])
        self.assertEqual(audit["case_count"], 246)
        self.assertEqual(
            {case["provenance"]["target_probe"] for case in self.suite["cases"]},
            {"P2", "P3", "P4", "P5", "P6", "P7"},
        )

    def test_measured_boundary_and_target_are_distinct_probes(self) -> None:
        for case in self.suite["cases"]:
            self.assertEqual(case["inputs"]["reference_distance_m"], 1.9)
            self.assertGreater(case["inputs"]["target_distance_m"], 1.9)
            self.assertEqual(
                case["provenance"]["target_origin"],
                "measured_downstream_wave_probe_not_model_output",
            )

    def test_prediction_uses_frozen_two_thirds_decay(self) -> None:
        case = self.suite["cases"][0]
        result = evaluate_p2_boundary_case(case)
        expected_ratio = (3.1 / 1.9) ** (-2.0 / 3.0)
        self.assertAlmostEqual(result["predicted_amplitude_ratio"], expected_ratio)
        self.assertAlmostEqual(result["model_decay_exponent"], -2.0 / 3.0)

    def test_observed_decay_exponent_is_computed_from_probe_data(self) -> None:
        case = self.suite["cases"][0]
        result = evaluate_p2_boundary_case(case)
        expected = math.log(
            result["observed_amplitude_m"] / result["reference_amplitude_m"]
        ) / math.log(3.1 / 1.9)
        self.assertAlmostEqual(result["observed_decay_exponent"], expected)

    def test_tampering_is_detected(self) -> None:
        altered = copy.deepcopy(self.suite)
        altered["cases"][0]["inputs"]["measured_reference_amplitude_m"] *= 1.1
        audit = audit_stage_evaluation_suite(altered)
        self.assertFalse(audit["quality_checks"]["case_content_hash_matches"])


if __name__ == "__main__":
    unittest.main()
