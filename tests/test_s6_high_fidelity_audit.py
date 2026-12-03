from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from glof_pipeline.high_fidelity_audit import (
    compare_submission_to_reference,
    export_high_fidelity_audit_package,
    high_fidelity_submission_schema,
    select_audit_case_specs,
    submission_template,
    validate_high_fidelity_submission,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class TestHighFidelityAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.baseline = json.loads(
            (
                PROJECT_ROOT
                / "artifacts"
                / "s1"
                / "examples"
                / "scenario_valid_minimal.json"
            ).read_text(encoding="utf-8")
        )
        cls.critical = json.loads(
            (
                PROJECT_ROOT
                / "artifacts"
                / "s5"
                / "critical_lowering_results_v0.1.json"
            ).read_text(encoding="utf-8")
        )

    def test_case_selection_is_tiered_and_covers_each_critical_pair(self) -> None:
        specs = select_audit_case_specs(self.critical)
        self.assertEqual(len(specs), 9)
        self.assertEqual(sum(item["tier"] == "mandatory" for item in specs), 5)
        self.assertEqual(sum(item["tier"] == "extended" for item in specs), 4)
        critical_scales = {
            item["effective_entry_volume_scale"]
            for item in specs
            if item["category"].startswith("critical_")
        }
        self.assertEqual(critical_scales, {0.75, 1.0, 1.25})

    def test_submission_template_validates_but_is_not_evaluable(self) -> None:
        case = {
            "case_id": "HF_A01",
            "scenario_sha256": "a" * 64,
            "low_cost_reference": {"outputs": {}},
        }
        template = submission_template(case)
        self.assertFalse(validate_high_fidelity_submission(template))
        comparison = compare_submission_to_reference(case, template)
        self.assertTrue(comparison["valid"])
        self.assertFalse(comparison["evaluable"])

    def test_invalid_submission_is_rejected(self) -> None:
        errors = validate_high_fidelity_submission(
            {"schema_version": "0.1"},
            schema=high_fidelity_submission_schema(),
        )
        self.assertTrue(errors)

    def test_numeric_and_state_comparison(self) -> None:
        case = {
            "case_id": "HF_A01",
            "scenario_sha256": "a" * 64,
            "low_cost_reference": {
                "outputs": {
                    "dam_front_max_water_level_elevation_m": 10.0,
                    "overtopping_state": "pulse_overtopping",
                    "overtopping_peak_discharge_m3_s": 20.0,
                    "overtopping_volume_m3": 40.0,
                    "erosion_state": "local_erosion",
                    "maximum_erosion_depth_m": 2.0,
                }
            },
        }
        result_submission = submission_template(case)
        result_submission["submission_kind"] = "result"
        result_submission["status"] = "succeeded"
        result_submission["outputs"] = {
            "dam_front_max_water_level_elevation_m": 11.0,
            "overtopping_state": "pulse_overtopping",
            "overtopping_peak_discharge_m3_s": 25.0,
            "overtopping_volume_m3": 50.0,
            "erosion_state": "none",
            "maximum_erosion_depth_m": 1.0,
        }
        comparison = compare_submission_to_reference(case, result_submission)
        self.assertTrue(comparison["valid"])
        self.assertTrue(comparison["evaluable"])
        values = comparison["comparison"]
        self.assertTrue(values["overtopping_state_agreement"])
        self.assertFalse(values["erosion_state_agreement"])
        self.assertEqual(
            values["overtopping_peak_discharge"]["relative_difference"],
            0.25,
        )

    def test_export_reports_real_input_blockers_without_fabricating_runs(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            result = export_high_fidelity_audit_package(
                self.baseline,
                self.critical,
                project_root=PROJECT_ROOT,
                output_root=root / "artifacts",
                run_output_root=root / "runs",
            )
            quality = result["quality_report"]
            self.assertTrue(quality["all_package_checks_passed"])
            self.assertEqual(quality["case_count"], 9)
            self.assertEqual(quality["external_solver_ready_case_count"], 0)
            self.assertEqual(quality["external_result_count"], 0)
            self.assertEqual(len(list((root / "artifacts" / "cases").glob("*"))), 9)


if __name__ == "__main__":
    unittest.main()
