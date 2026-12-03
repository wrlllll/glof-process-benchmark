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

from glof_pipeline.counterfactual import (  # noqa: E402
    create_lake_level_lowering_scenario,
    materialize_executed_scenario,
    run_lake_level_lowering_pair,
)
from glof_pipeline.executor import build_hybrid_p1_p2_p3_p4_pipeline  # noqa: E402
from glof_pipeline.types import StageStatus  # noqa: E402


SCENARIO_PATH = (
    PROJECT_ROOT / "artifacts" / "s1" / "examples" / "scenario_valid_minimal.json"
)


class TestLakeLevelLoweringCounterfactual(unittest.TestCase):
    def setUp(self) -> None:
        self.baseline = json.loads(SCENARIO_PATH.read_text(encoding="utf-8"))

    def test_generator_changes_only_intervention_and_derived_freeboard(self) -> None:
        baseline = copy.deepcopy(self.baseline)
        counterfactual = create_lake_level_lowering_scenario(
            baseline,
            lowering_m=5.0,
        )
        self.assertEqual(baseline, self.baseline)
        self.assertEqual(counterfactual["scenario_type"], "counterfactual")
        self.assertEqual(counterfactual["parent_scenario_id"], baseline["scenario_id"])
        self.assertEqual(
            counterfactual["environment"]["lake"]["surface_elevation_m"],
            4557.0,
        )
        self.assertEqual(
            counterfactual["environment"]["dam"]["freeboard_m"],
            13.0,
        )
        self.assertEqual(
            counterfactual["environment"]["lake"]["volume_m3"],
            baseline["environment"]["lake"]["volume_m3"],
        )
        self.assertEqual(counterfactual["trigger"], baseline["trigger"])

    def test_nonpositive_lowering_is_rejected(self) -> None:
        for value in (0.0, -1.0, float("inf")):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_lake_level_lowering_scenario(
                        self.baseline,
                        lowering_m=value,
                    )

    def test_pair_passes_minimality_and_direction_checks(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            counterfactual, baseline_result, lowered_result, comparison = (
                run_lake_level_lowering_pair(
                    self.baseline,
                    lowering_m=5.0,
                    project_root=PROJECT_ROOT,
                    output_root=Path(temp_dir),
                )
            )
            pipeline = build_hybrid_p1_p2_p3_p4_pipeline(
                project_root=PROJECT_ROOT,
                effective_weir_length_m=25.0,
            )
            pipeline.validate_scenario(
                materialize_executed_scenario(self.baseline, baseline_result)
            )
            pipeline.validate_scenario(
                materialize_executed_scenario(counterfactual, lowered_result)
            )
        self.assertTrue(comparison["all_checks_passed"])
        self.assertTrue(all(comparison["checks"].values()))
        self.assertEqual(baseline_result.status, "succeeded")
        self.assertEqual(lowered_result.status, "succeeded")
        self.assertEqual(
            baseline_result.stage_results["P3"].outputs["overtopping_state"],
            "pulse_overtopping",
        )
        self.assertEqual(
            lowered_result.stage_results["P3"].outputs["overtopping_state"],
            "no_overtopping",
        )
        self.assertEqual(
            lowered_result.stage_results["P4"].status,
            StageStatus.NOT_APPLICABLE,
        )
        self.assertEqual(
            lowered_result.stage_results["P4"].outputs["erosion_state"],
            "none",
        )
        self.assertEqual(
            lowered_result.manifest["completion_semantics"],
            "completed_with_non_applicable_stages",
        )
        self.assertEqual(
            counterfactual["intervention"]["other_variables_fixed"],
            True,
        )


if __name__ == "__main__":
    unittest.main()
