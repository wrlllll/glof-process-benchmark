from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from glof_pipeline.scenario_library import (
    create_volume_scaled_scenario,
    export_scenario_library,
    generate_scenario_design,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
BASELINE_PATH = (
    PROJECT_ROOT / "artifacts" / "s1" / "examples" / "scenario_valid_minimal.json"
)


class TestScenarioLibrary(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
        cls.temp = tempfile.TemporaryDirectory()
        root = Path(cls.temp.name)
        cls.result = export_scenario_library(
            cls.baseline,
            project_root=PROJECT_ROOT,
            output_root=root / "runs",
            artifact_root=root / "artifacts",
        )

    @classmethod
    def tearDownClass(cls) -> None:
        cls.temp.cleanup()

    def test_design_is_balanced_and_unique(self) -> None:
        design = generate_scenario_design(self.baseline)
        self.assertEqual(len(design), 18)
        ids = [item["scenario"]["scenario_id"] for item in design]
        self.assertEqual(len(ids), len(set(ids)))
        cells = {
            (
                item["factors"]["effective_entry_volume_scale"],
                item["factors"]["lake_level_lowering_m"],
            )
            for item in design
        }
        self.assertEqual(len(cells), 18)

    def test_invalid_volume_scales_are_rejected(self) -> None:
        for value in (0.0, -1.0, float("inf"), 2.0):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_volume_scaled_scenario(
                        self.baseline,
                        volume_scale=value,
                    )

    def test_all_critical_searches_bracket_the_transition(self) -> None:
        self.assertEqual(len(self.result["critical_results"]), 3)
        for item in self.result["critical_results"]:
            self.assertEqual(item["status"], "bracketed")
            self.assertLessEqual(item["interval_width_m"], 0.001)
            self.assertNotEqual(
                item["last_overtopping"]["overtopping_state"],
                "no_overtopping",
            )
            self.assertEqual(
                item["first_no_overtopping"]["overtopping_state"],
                "no_overtopping",
            )

    def test_quality_report_passes_stable_checks(self) -> None:
        quality = self.result["quality_report"]
        self.assertTrue(quality["all_checks_passed"])
        self.assertTrue(all(quality["checks"].values()))
        self.assertEqual(quality["row_count"], 18)
        self.assertEqual(quality["metrics"]["valid_run_rate"], 1.0)
        self.assertEqual(
            quality["metrics"]["provenance_completeness_rate"], 1.0
        )
        self.assertEqual(
            quality["metrics"]["counterfactual_minimality_rate"], 1.0
        )
        self.assertEqual(quality["metrics"]["directionality_violation_count"], 0)

    def test_catalog_rows_have_expected_state_coverage(self) -> None:
        rows = self.result["catalog"]["rows"]
        self.assertEqual(
            {row["p3_overtopping_state"] for row in rows},
            {"pulse_overtopping", "no_overtopping"},
        )
        self.assertEqual(
            {row["p4_erosion_state"] for row in rows},
            {"local_erosion", "none"},
        )


if __name__ == "__main__":
    unittest.main()
