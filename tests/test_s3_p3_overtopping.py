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

from glof_pipeline.executor import build_hybrid_p3_pipeline  # noqa: E402
from glof_pipeline.physics_modules import BroadCrestedWeirP3Module  # noqa: E402
from glof_pipeline.types import (  # noqa: E402
    ModuleResult,
    PipelineContext,
    StageStatus,
)


SCENARIO_PATH = (
    PROJECT_ROOT / "artifacts" / "s1" / "examples" / "scenario_valid_minimal.json"
)


class TestBroadCrestedWeirP3(unittest.TestCase):
    def setUp(self) -> None:
        self.scenario = json.loads(SCENARIO_PATH.read_text(encoding="utf-8"))

    def run_module(
        self,
        levels: list[float],
        *,
        times: list[float] | None = None,
        crest: float = 100.0,
        velocity: float = 0.0,
    ) -> ModuleResult:
        sample_times = times or [10.0 * index for index in range(len(levels))]
        scenario = copy.deepcopy(self.scenario)
        scenario["environment"]["dam"]["crest_elevation_m"] = crest
        with tempfile.TemporaryDirectory() as temp_dir:
            context = PipelineContext(
                scenario=scenario,
                scenario_id="P3_UNIT_TEST",
                run_id="unit",
                run_dir=Path(temp_dir),
                seed=0,
                code_version="test",
            )
            context.results["P2"] = ModuleResult(
                stage="P2",
                module_id="P2_TEST_SERIES",
                module_version="0.1",
                status=StageStatus.SUCCEEDED,
                outputs={
                    "dam_front_water_level_ts": [
                        {
                            "time_s": time_s,
                            "water_level_elevation_m": level,
                        }
                        for time_s, level in zip(sample_times, levels)
                    ],
                    "dam_front_velocity_ts": [
                        {"time_s": time_s, "velocity_m_s": velocity}
                        for time_s in sample_times
                    ],
                },
            )
            module = BroadCrestedWeirP3Module(
                effective_weir_length_m=10.0,
                weir_coefficient_si=1.45,
                include_velocity_head=False,
            )
            return module.execute(context)

    def test_constant_one_metre_head_matches_weir_equation(self) -> None:
        result = self.run_module([101.0, 101.0, 101.0])
        self.assertEqual(result.status, StageStatus.SUCCEEDED)
        self.assertEqual(result.outputs["overtopping_state"], "sustained_overflow")
        self.assertAlmostEqual(result.outputs["overtopping_peak_discharge_m3_s"], 14.5)
        self.assertAlmostEqual(result.outputs["overtopping_volume_m3"], 290.0)
        self.assertAlmostEqual(result.outputs["overtopping_duration_s"], 20.0)

    def test_pulse_crossings_are_interpolated(self) -> None:
        result = self.run_module([99.0, 101.0, 99.0])
        self.assertEqual(result.status, StageStatus.SUCCEEDED)
        self.assertEqual(result.outputs["overtopping_state"], "pulse_overtopping")
        self.assertAlmostEqual(result.outputs["overtopping_start_time_s"], 5.0)
        self.assertAlmostEqual(result.outputs["overtopping_end_time_s"], 15.0)
        self.assertAlmostEqual(result.outputs["overtopping_duration_s"], 10.0)
        self.assertAlmostEqual(result.outputs["overtopping_volume_m3"], 145.0)

    def test_no_overtopping_is_explicit(self) -> None:
        result = self.run_module([98.0, 99.0, 100.0])
        self.assertEqual(result.status, StageStatus.SUCCEEDED)
        self.assertEqual(result.outputs["overtopping_state"], "no_overtopping")
        self.assertEqual(result.outputs["overtopping_volume_m3"], 0.0)
        self.assertEqual(result.outputs["overtopping_duration_s"], 0.0)

    def test_non_monotonic_time_is_rejected(self) -> None:
        result = self.run_module([99.0, 101.0, 99.0], times=[0.0, 10.0, 5.0])
        self.assertEqual(result.status, StageStatus.FAILED)
        self.assertIn("strictly increasing", result.warnings[0])

    def test_hybrid_pipeline_is_mixed_fidelity_and_replaceable(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            pipeline = build_hybrid_p3_pipeline(
                project_root=PROJECT_ROOT,
                effective_weir_length_m=25.0,
            )
            result = pipeline.run(self.scenario, output_root=Path(temp_dir))
        self.assertEqual(result.status, "succeeded")
        self.assertEqual(
            result.stage_results["P3"].module_id,
            "P3_BROAD_CRESTED_WEIR_V0_1",
        )
        self.assertEqual(
            result.manifest["label_semantics"],
            "mixed_fidelity_pipeline_not_validated_hazard_truth",
        )
        self.assertEqual(
            result.stage_results["P3"].applicability["status"],
            "conditional",
        )

    def test_more_freeboard_does_not_increase_overtopping_volume(self) -> None:
        higher_crest = copy.deepcopy(self.scenario)
        higher_crest["scenario_id"] = "PALCACOCHA_TOY_HIGHER_CREST"
        higher_crest["environment"]["dam"]["crest_elevation_m"] += 5.0
        higher_crest["environment"]["dam"]["freeboard_m"] += 5.0
        pipeline = build_hybrid_p3_pipeline(
            project_root=PROJECT_ROOT,
            effective_weir_length_m=25.0,
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            baseline = pipeline.run(
                self.scenario,
                output_root=Path(temp_dir) / "baseline",
            )
            counterfactual = pipeline.run(
                higher_crest,
                output_root=Path(temp_dir) / "counterfactual",
            )
        baseline_volume = baseline.stage_results["P3"].outputs["overtopping_volume_m3"]
        counterfactual_volume = counterfactual.stage_results["P3"].outputs[
            "overtopping_volume_m3"
        ]
        self.assertLessEqual(counterfactual_volume, baseline_volume)


if __name__ == "__main__":
    unittest.main()

