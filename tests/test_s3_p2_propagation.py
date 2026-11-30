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

from glof_pipeline.executor import (  # noqa: E402
    build_hybrid_p1_p2_p3_pipeline,
    build_hybrid_p1_p3_pipeline,
)
from glof_pipeline.types import StageStatus  # noqa: E402


SCENARIO_PATH = (
    PROJECT_ROOT / "artifacts" / "s1" / "examples" / "scenario_valid_minimal.json"
)


class TestHellerHagerP2RadialPropagation(unittest.TestCase):
    def setUp(self) -> None:
        self.scenario = json.loads(SCENARIO_PATH.read_text(encoding="utf-8"))

    def run_pipeline(self, scenario: dict | None = None):
        selected = scenario if scenario is not None else self.scenario
        pipeline = build_hybrid_p1_p2_p3_pipeline(
            project_root=PROJECT_ROOT,
            effective_weir_length_m=25.0,
        )
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        return pipeline.run(selected, output_root=Path(temp_dir.name))

    def test_reference_case_matches_vaw_equations(self) -> None:
        result = self.run_pipeline()
        p2 = result.stage_results["P2"]
        self.assertEqual(p2.status, StageStatus.SUCCEEDED)
        self.assertAlmostEqual(
            p2.outputs["dam_front_wave_height_m"], 10.579034, places=6
        )
        self.assertAlmostEqual(
            p2.outputs["dam_front_wave_amplitude_m"], 8.463227, places=6
        )
        self.assertAlmostEqual(
            p2.outputs["dam_front_wave_period_s"], 22.967343, places=6
        )
        self.assertAlmostEqual(
            p2.outputs["dam_front_arrival_time_s"], 39.365958, places=6
        )

    def test_every_p2_domain_check_is_recorded(self) -> None:
        p2 = self.run_pipeline().stage_results["P2"]
        checks = p2.applicability["domain_checks"]
        self.assertEqual(len(checks), 5)
        self.assertTrue(all(check["in_domain"] for check in checks.values()))

    def test_distance_and_direction_reduce_dam_front_wave(self) -> None:
        closer = copy.deepcopy(self.scenario)
        closer["environment"]["dam"]["impact_to_dam_distance_m"] = 750.0
        farther = copy.deepcopy(self.scenario)
        farther["environment"]["dam"]["impact_to_dam_distance_m"] = 1000.0
        angled = copy.deepcopy(farther)
        angled["environment"]["dam"]["wave_propagation_angle_deg"] = 45.0

        closer_height = self.run_pipeline(closer).stage_results["P2"].outputs[
            "dam_front_wave_height_m"
        ]
        farther_height = self.run_pipeline(farther).stage_results["P2"].outputs[
            "dam_front_wave_height_m"
        ]
        angled_height = self.run_pipeline(angled).stage_results["P2"].outputs[
            "dam_front_wave_height_m"
        ]
        self.assertGreater(closer_height, farther_height)
        self.assertLess(angled_height, farther_height)

    def test_out_of_domain_distance_stops_p3_and_p4(self) -> None:
        scenario = copy.deepcopy(self.scenario)
        scenario["environment"]["dam"]["impact_to_dam_distance_m"] = 1600.0
        result = self.run_pipeline(scenario)
        self.assertEqual(result.stage_results["P2"].status, StageStatus.OUT_OF_DOMAIN)
        for stage in ("P3", "P4"):
            self.assertEqual(
                result.stage_results[stage].status,
                StageStatus.NOT_APPLICABLE,
            )

    def test_missing_propagation_geometry_is_explicit_failure(self) -> None:
        scenario = copy.deepcopy(self.scenario)
        del scenario["environment"]["dam"]["impact_to_dam_distance_m"]
        result = self.run_pipeline(scenario)
        self.assertEqual(result.stage_results["P2"].status, StageStatus.FAILED)
        self.assertIn(
            "impact_to_dam_distance_m",
            result.stage_results["P2"].warnings[0],
        )

    def test_time_series_peak_and_velocity_follow_solitary_closure(self) -> None:
        p2 = self.run_pipeline().stage_results["P2"]
        level_series = p2.outputs["dam_front_water_level_ts"]
        velocity_series = p2.outputs["dam_front_velocity_ts"]
        times = [point["time_s"] for point in level_series]
        self.assertTrue(all(right > left for left, right in zip(times, times[1:])))

        peak_index = max(
            range(len(level_series)),
            key=lambda index: level_series[index]["level_increment_m"],
        )
        peak_level = level_series[peak_index]
        peak_velocity = velocity_series[peak_index]
        amplitude = p2.outputs["dam_front_wave_amplitude_m"]
        celerity = p2.outputs["dam_front_wave_celerity_m_s"]
        depth = self.scenario["environment"]["lake"]["impact_water_depth_m"]
        expected_velocity = celerity * amplitude / (depth + amplitude)

        self.assertAlmostEqual(
            peak_level["time_s"], p2.outputs["dam_front_arrival_time_s"], places=5
        )
        self.assertAlmostEqual(
            peak_level["level_increment_m"], amplitude, places=6
        )
        self.assertAlmostEqual(
            peak_velocity["velocity_m_s"], expected_velocity, places=5
        )

    def test_physical_p2_materially_changes_p3_relative_to_toy_p2(self) -> None:
        physical_p3 = self.run_pipeline().stage_results["P3"].outputs
        toy_p2_pipeline = build_hybrid_p1_p3_pipeline(
            project_root=PROJECT_ROOT,
            effective_weir_length_m=25.0,
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            toy_p2_result = toy_p2_pipeline.run(
                self.scenario,
                output_root=Path(temp_dir),
            )
        toy_p3 = toy_p2_result.stage_results["P3"].outputs
        self.assertEqual(physical_p3["overtopping_state"], "pulse_overtopping")
        self.assertLess(
            physical_p3["overtopping_peak_discharge_m3_s"],
            toy_p3["overtopping_peak_discharge_m3_s"],
        )
        self.assertLess(
            physical_p3["overtopping_volume_m3"],
            toy_p3["overtopping_volume_m3"],
        )


if __name__ == "__main__":
    unittest.main()
