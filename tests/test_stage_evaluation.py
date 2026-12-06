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
    evaluate_p1_case,
    regression_metrics,
)


SUITE_PATH = (
    REPO_ROOT / "artifacts" / "validation" / "stage_evaluation_cases_v0.1.json"
)


class TestStageEvaluation(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.suite = json.loads(SUITE_PATH.read_text(encoding="utf-8"))

    def test_repository_suite_passes_quality_checks(self) -> None:
        audit = audit_stage_evaluation_suite(self.suite)
        self.assertTrue(audit["all_quality_checks_passed"])
        self.assertEqual(audit["case_count"], 98)

    def test_targets_are_independent_experiment_measurements(self) -> None:
        for case in self.suite["cases"]:
            self.assertEqual(case["split"], "external_test_only")
            self.assertEqual(case["truth_role"], "physical_experiment")
            self.assertEqual(
                case["target"]["source_role"], "measured_physical_experiment"
            )
            self.assertEqual(
                case["provenance"]["target_origin"],
                "measured_wave_amplitude_not_model_output",
            )

    def test_paper_mapping_preserves_relative_mass_definition(self) -> None:
        case = self.suite["cases"][0]
        inputs = case["inputs"]
        mapped_relative_mass = (
            inputs["entry_density_kg_m3"]
            * inputs["effective_entry_volume_m3"]
            / (
                inputs["water_density_kg_m3"]
                * inputs["entry_width_m"]
                * inputs["impact_water_depth_m"] ** 2
            )
        )
        expected_from_mass_flux = 1.51861372487777 / (
            1000.0 * 0.20 * 0.20**2
        )
        self.assertAlmostEqual(mapped_relative_mass, expected_from_mass_flux, places=12)

    def test_current_p1_adapter_executes_external_case(self) -> None:
        result = evaluate_p1_case(self.suite["cases"][0])
        self.assertGreater(result["predicted_amplitude_m"], 0)
        self.assertAlmostEqual(result["observed_amplitude_m"], 0.009602, places=12)
        self.assertEqual(result["calibration_domain_status"], "out_of_domain")
        self.assertIn("entry_angle_deg", result["failed_domain_checks"])

    def test_content_tampering_fails_audit(self) -> None:
        altered = copy.deepcopy(self.suite)
        altered["cases"][0]["target"]["value"] *= 2
        audit = audit_stage_evaluation_suite(altered)
        self.assertFalse(audit["quality_checks"]["case_content_hash_matches"])
        self.assertFalse(audit["all_quality_checks_passed"])

    def test_regression_metrics_use_observations_not_case_order(self) -> None:
        records = [
            {"observed_amplitude_m": 1.0, "predicted_amplitude_m": 1.1},
            {"observed_amplitude_m": 2.0, "predicted_amplitude_m": 1.8},
        ]
        metrics = regression_metrics(records)
        self.assertEqual(metrics["count"], 2)
        self.assertAlmostEqual(metrics["mae_m"], 0.15)
        self.assertAlmostEqual(metrics["mape"], 0.10)
        self.assertEqual(metrics["within_30_percent_fraction"], 1.0)


if __name__ == "__main__":
    unittest.main()
