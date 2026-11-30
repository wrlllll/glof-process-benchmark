from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.executor import build_hybrid_p1_p3_pipeline  # noqa: E402
from glof_pipeline.physics_modules import HellerHagerP1Module  # noqa: E402
from glof_pipeline.types import (  # noqa: E402
    ModuleResult,
    PipelineContext,
    StageStatus,
)


SCENARIO_PATH = (
    PROJECT_ROOT / "artifacts" / "s1" / "examples" / "scenario_valid_minimal.json"
)


class TestHellerHagerP1(unittest.TestCase):
    def setUp(self) -> None:
        self.scenario = json.loads(SCENARIO_PATH.read_text(encoding="utf-8"))

    def run_module(self, scenario: dict | None = None) -> ModuleResult:
        selected = scenario or self.scenario
        with tempfile.TemporaryDirectory() as temp_dir:
            context = PipelineContext(
                scenario=selected,
                scenario_id=selected["scenario_id"],
                run_id="p1_unit",
                run_dir=Path(temp_dir),
                seed=0,
                code_version="test",
            )
            trigger = selected["trigger"]
            context.results["P0"] = ModuleResult(
                stage="P0",
                module_id="P0_TEST_INPUT",
                module_version="0.1",
                status=StageStatus.SUCCEEDED,
                outputs={
                    "effective_entry_volume_m3": trigger["effective_entry_volume_m3"],
                    "entry_velocity_m_s": trigger["entry_velocity_m_s"],
                    "entry_angle_deg": trigger["entry_angle_deg"],
                },
            )
            return HellerHagerP1Module().execute(context)

    def test_reference_synthetic_case_matches_documented_equations(self) -> None:
        result = self.run_module()
        self.assertEqual(result.status, StageStatus.SUCCEEDED)
        self.assertEqual(result.applicability["status"], "in_domain")
        self.assertAlmostEqual(
            result.outputs["impulse_product_parameter"], 1.049355405, places=8
        )
        self.assertAlmostEqual(
            result.outputs["initial_wave_amplitude_m"], 23.095404, places=6
        )
        self.assertAlmostEqual(
            result.outputs["initial_wave_height_m"], 28.869255, places=6
        )
        self.assertAlmostEqual(
            result.outputs["initial_wave_period_s"], 20.813941, places=6
        )
        self.assertAlmostEqual(
            result.outputs["maximum_wave_location_from_impact_m"],
            281.704637,
            places=6,
        )

    def test_every_calibration_domain_check_is_recorded(self) -> None:
        result = self.run_module()
        checks = result.applicability["domain_checks"]
        self.assertEqual(len(checks), 8)
        self.assertTrue(all(check["in_domain"] for check in checks.values()))

    def test_out_of_domain_angle_stops_physical_chain(self) -> None:
        scenario = copy.deepcopy(self.scenario)
        scenario["scenario_id"] = "P1_OUT_OF_DOMAIN_ANGLE"
        scenario["trigger"]["entry_angle_deg"] = 20.0
        pipeline = build_hybrid_p1_p3_pipeline(
            project_root=PROJECT_ROOT,
            effective_weir_length_m=25.0,
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            result = pipeline.run(scenario, output_root=Path(temp_dir))
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.stage_results["P1"].status, StageStatus.OUT_OF_DOMAIN)
        self.assertEqual(
            result.stage_results["P1"].applicability["status"], "out_of_domain"
        )
        for stage in ("P2", "P3", "P4"):
            self.assertEqual(
                result.stage_results[stage].status,
                StageStatus.NOT_APPLICABLE,
            )

    def test_missing_required_inputs_are_explicit_failures(self) -> None:
        required_paths = (
            ("trigger", "entry_width_m"),
            ("trigger", "entry_thickness_m"),
            ("environment", "lake", "impact_water_depth_m"),
            ("environment", "lake", "water_density_kg_m3"),
        )
        for path in required_paths:
            with self.subTest(path=path):
                scenario = copy.deepcopy(self.scenario)
                container = scenario
                for part in path[:-1]:
                    container = container[part]
                del container[path[-1]]
                result = self.run_module(scenario)
                self.assertEqual(result.status, StageStatus.FAILED)
                self.assertIn(path[-1], result.warnings[0])

    def test_larger_entry_volume_increases_near_field_wave(self) -> None:
        smaller = copy.deepcopy(self.scenario)
        smaller["trigger"]["effective_entry_volume_m3"] = 400000.0
        small_result = self.run_module(smaller)
        baseline_result = self.run_module()
        self.assertEqual(small_result.status, StageStatus.SUCCEEDED)
        self.assertLess(
            small_result.outputs["initial_wave_height_m"],
            baseline_result.outputs["initial_wave_height_m"],
        )

    def test_hybrid_p1_p3_pipeline_runs_without_interface_changes(self) -> None:
        pipeline = build_hybrid_p1_p3_pipeline(
            project_root=PROJECT_ROOT,
            effective_weir_length_m=25.0,
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            result = pipeline.run(self.scenario, output_root=Path(temp_dir))
        self.assertEqual(result.status, "succeeded")
        self.assertEqual(
            result.stage_results["P1"].module_id,
            "P1_HELLER_HAGER_IMPULSE_PRODUCT_V0_1",
        )
        self.assertEqual(
            result.stage_results["P3"].module_id,
            "P3_BROAD_CRESTED_WEIR_V0_1",
        )
        self.assertEqual(result.stage_results["P1"].status, StageStatus.SUCCEEDED)
        self.assertEqual(result.stage_results["P3"].status, StageStatus.SUCCEEDED)


if __name__ == "__main__":
    unittest.main()

