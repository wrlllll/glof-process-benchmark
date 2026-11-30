from __future__ import annotations

import copy
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.executor import (  # noqa: E402
    build_hybrid_p1_p2_p3_p4_pipeline,
)
from glof_pipeline.physics_modules import ExcessShearErosionP4Module  # noqa: E402
from glof_pipeline.types import (  # noqa: E402
    ModuleResult,
    PipelineContext,
    StageStatus,
)


SCENARIO_PATH = (
    PROJECT_ROOT / "artifacts" / "s1" / "examples" / "scenario_valid_minimal.json"
)


class TestExcessShearErosionP4(unittest.TestCase):
    def setUp(self) -> None:
        self.scenario = json.loads(SCENARIO_PATH.read_text(encoding="utf-8"))

    def run_module(
        self,
        levels: list[float],
        *,
        times: list[float] | None = None,
        overtopping_state: str = "pulse_overtopping",
        scenario: dict | None = None,
    ) -> ModuleResult:
        selected = copy.deepcopy(scenario or self.scenario)
        crest = 100.0
        freeboard = float(selected["environment"]["dam"].get("freeboard_m", 0.1))
        selected["environment"]["dam"]["crest_elevation_m"] = crest
        selected["environment"]["lake"]["surface_elevation_m"] = crest - freeboard
        sample_times = times or [float(index) for index in range(len(levels))]
        with tempfile.TemporaryDirectory() as temp_dir:
            context = PipelineContext(
                scenario=selected,
                scenario_id="P4_UNIT_TEST",
                run_id="unit",
                run_dir=Path(temp_dir),
                seed=0,
                code_version="test",
            )
            context.results["P3"] = ModuleResult(
                stage="P3",
                module_id="P3_TEST_SERIES",
                module_version="0.1",
                status=StageStatus.SUCCEEDED,
                outputs={
                    "overtopping_state": overtopping_state,
                    "overtopping_discharge_ts": [
                        {
                            "time_s": time_s,
                            "water_level_elevation_m": level,
                            "discharge_m3_s": 1.0 if level > crest else 0.0,
                        }
                        for time_s, level in zip(sample_times, levels)
                    ],
                },
            )
            return ExcessShearErosionP4Module().execute(context)

    def test_reference_material_relations_and_erosion_rate(self) -> None:
        result = self.run_module([100.02, 100.02], times=[0.0, 1.0])
        self.assertEqual(result.status, StageStatus.SUCCEEDED)

        dam = self.scenario["environment"]["dam"]
        lake = self.scenario["environment"]["lake"]
        expected_kd = (
            20075.0
            * dam["void_ratio"] ** 4.77
            * dam["uniformity_coefficient"] ** (-0.76)
        )
        expected_tau_c = (
            (2.0 / 3.0)
            * 9.81
            * dam["grain_size_d50_m"]
            * (
                dam["saturated_density_kg_m3"]
                - lake["water_density_kg_m3"]
            )
            * math.tan(math.radians(dam["internal_friction_angle_deg"]))
        )
        depth = 0.02
        manning_n = dam["grain_size_d50_m"] ** (1.0 / 6.0) / 12.0
        velocity = 2.23 * math.sqrt(9.81 * depth)
        expected_tau = (
            lake["water_density_kg_m3"]
            * 9.81
            * manning_n**2
            * velocity**2
            / depth ** (1.0 / 3.0)
        )
        expected_depth = (
            expected_kd * max(0.0, expected_tau - expected_tau_c) * 1.0e-9
        )
        self.assertAlmostEqual(
            result.outputs["erodibility_coefficient_mm3_n_s"],
            expected_kd,
            places=6,
        )
        self.assertAlmostEqual(
            result.outputs["critical_shear_stress_pa"],
            expected_tau_c,
            places=6,
        )
        self.assertAlmostEqual(
            result.outputs["erosion_depth_interval_m"][0],
            expected_depth,
            places=9,
        )

    def test_no_overtopping_needs_no_material_and_does_not_claim_breach(self) -> None:
        scenario = copy.deepcopy(self.scenario)
        for field in (
            "grain_size_d50_m",
            "saturated_density_kg_m3",
            "internal_friction_angle_deg",
            "void_ratio",
            "uniformity_coefficient",
        ):
            scenario["environment"]["dam"].pop(field)
        result = self.run_module(
            [99.8, 99.9],
            overtopping_state="no_overtopping",
            scenario=scenario,
        )
        self.assertEqual(result.status, StageStatus.NOT_APPLICABLE)
        self.assertEqual(result.outputs["erosion_state"], "none")
        self.assertFalse(result.outputs["breach_formed"])

    def test_missing_material_input_is_explicit_failure(self) -> None:
        scenario = copy.deepcopy(self.scenario)
        del scenario["environment"]["dam"]["grain_size_d50_m"]
        result = self.run_module([100.1, 100.1], scenario=scenario)
        self.assertEqual(result.status, StageStatus.FAILED)
        self.assertIn("grain_size_d50_m", result.warnings[0])

    def test_ice_cored_material_is_out_of_domain(self) -> None:
        scenario = copy.deepcopy(self.scenario)
        scenario["environment"]["dam"]["buried_ice_presence"] = "present"
        result = self.run_module([100.1, 100.1], scenario=scenario)
        self.assertEqual(result.status, StageStatus.OUT_OF_DOMAIN)
        self.assertEqual(result.outputs["erosion_state"], "not_evaluated")
        self.assertIsNone(result.outputs["breach_formed"])

    def test_longer_loading_cannot_reduce_erosion_depth(self) -> None:
        short = self.run_module([100.2, 100.2], times=[0.0, 1.0])
        long = self.run_module([100.2, 100.2], times=[0.0, 4.0])
        self.assertGreater(
            long.outputs["erosion_depth_interval_m"][0],
            short.outputs["erosion_depth_interval_m"][0],
        )
        self.assertGreaterEqual(
            long.outputs["erosion_depth_interval_m"][1],
            long.outputs["erosion_depth_interval_m"][0],
        )

    def test_threshold_crossing_does_not_become_breach_truth(self) -> None:
        scenario = copy.deepcopy(self.scenario)
        scenario["environment"]["dam"]["freeboard_m"] = 1.0e-8
        result = self.run_module(
            [100.5, 100.5],
            times=[0.0, 10.0],
            scenario=scenario,
        )
        self.assertEqual(
            result.outputs["failure_threshold_status"],
            "screening_threshold_exceeded",
        )
        self.assertEqual(result.outputs["erosion_state"], "sustained_erosion")
        self.assertIsNone(result.outputs["breach_formed"])
        self.assertIsNone(result.outputs["erosion_probability"])

    def test_full_low_cost_chain_reaches_physical_p4(self) -> None:
        pipeline = build_hybrid_p1_p2_p3_p4_pipeline(
            project_root=PROJECT_ROOT,
            effective_weir_length_m=25.0,
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            result = pipeline.run(self.scenario, output_root=Path(temp_dir))
        p4 = result.stage_results["P4"]
        self.assertEqual(result.status, "succeeded")
        self.assertEqual(p4.status, StageStatus.SUCCEEDED)
        self.assertEqual(
            p4.module_id,
            "P4_EXCESS_SHEAR_EROSION_SCREEN_V0_1",
        )
        self.assertEqual(p4.outputs["erosion_state"], "local_erosion")
        self.assertEqual(p4.outputs["failure_threshold_status"], "not_reached")
        self.assertIsNone(p4.outputs["breach_formed"])


if __name__ == "__main__":
    unittest.main()
