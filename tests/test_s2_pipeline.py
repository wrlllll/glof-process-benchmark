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

from glof_pipeline.executor import PipelineExecutor  # noqa: E402
from glof_pipeline.toy_modules import (  # noqa: E402
    ToyP1WaveGenerationModule,
    default_toy_modules,
)
from glof_pipeline.types import STAGES, StageStatus  # noqa: E402


SCENARIO_PATH = (
    PROJECT_ROOT / "artifacts" / "s1" / "examples" / "scenario_valid_minimal.json"
)


class AlternativeToyP1(ToyP1WaveGenerationModule):
    module_id = "P1_ALTERNATIVE_TOY_V0_1"

    def __init__(self) -> None:
        super().__init__(amplitude_factor=12.0)


class TestS2Pipeline(unittest.TestCase):
    def setUp(self) -> None:
        self.scenario = json.loads(SCENARIO_PATH.read_text(encoding="utf-8"))

    def make_executor(self, modules=None) -> PipelineExecutor:
        return PipelineExecutor(
            modules or default_toy_modules(),
            project_root=PROJECT_ROOT,
        )

    def test_end_to_end_run_writes_all_stage_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            result = self.make_executor().run(
                self.scenario,
                output_root=Path(temp_dir),
                seed=17,
            )
            self.assertEqual(result.status, "succeeded")
            self.assertEqual(list(result.stage_results), list(STAGES))
            self.assertTrue(all(item.status is StageStatus.SUCCEEDED for item in result.stage_results.values()))
            self.assertEqual(
                result.stage_results["P3"].outputs["overtopping_state"],
                "pulse_overtopping",
            )
            self.assertGreater(
                result.stage_results["P3"].outputs["overtopping_peak_discharge_m3_s"],
                0.0,
            )
            self.assertEqual(
                result.stage_results["P4"].outputs["erosion_state"],
                "local_erosion",
            )
            self.assertFalse(result.stage_results["P4"].outputs["breach_formed"])
            self.assertTrue((result.run_dir / "scenario_input.json").exists())
            self.assertTrue((result.run_dir / "run_manifest.json").exists())
            for stage in STAGES:
                self.assertTrue((result.run_dir / "stages" / f"{stage}.json").exists())

            timeline_path = result.run_dir / "snapshots" / "process_timeline.json"
            timeline = json.loads(timeline_path.read_text(encoding="utf-8"))
            self.assertGreater(len(timeline["snapshots"]), 0)
            self.assertEqual(timeline["time_unit"], "s")
            self.assertIn("P2", timeline["snapshots"][0])
            self.assertIn("P3", timeline["snapshots"][0])

    def test_module_can_be_replaced_without_changing_other_stages(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            default_result = self.make_executor().run(
                self.scenario,
                output_root=Path(temp_dir) / "default",
            )
            modules = default_toy_modules()
            modules[1] = AlternativeToyP1()
            replacement_result = self.make_executor(modules).run(
                self.scenario,
                output_root=Path(temp_dir) / "replacement",
            )
            self.assertEqual(replacement_result.status, "succeeded")
            self.assertEqual(
                replacement_result.stage_results["P1"].module_id,
                "P1_ALTERNATIVE_TOY_V0_1",
            )
            self.assertLess(
                replacement_result.stage_results["P2"].outputs[
                    "dam_front_max_level_increment_m"
                ],
                default_result.stage_results["P2"].outputs[
                    "dam_front_max_level_increment_m"
                ],
            )
            self.assertEqual(
                replacement_result.stage_results["P3"].provenance["upstream_modules"]["P1"][
                    "module_id"
                ],
                "P1_ALTERNATIVE_TOY_V0_1",
            )

    def test_upstream_failure_is_explicit_and_skips_downstream(self) -> None:
        invalid = copy.deepcopy(self.scenario)
        invalid["trigger"]["effective_entry_volume_m3"] = (
            invalid["trigger"]["source_volume_m3"] * 2.0
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            result = self.make_executor().run(invalid, output_root=Path(temp_dir))
            self.assertEqual(result.status, "failed")
            self.assertEqual(result.stage_results["P0"].status, StageStatus.FAILED)
            for stage in ("P1", "P2", "P3", "P4"):
                self.assertEqual(
                    result.stage_results[stage].status,
                    StageStatus.NOT_APPLICABLE,
                )
                self.assertEqual(
                    result.stage_results[stage].applicability["reason"],
                    "upstream_failure",
                )

    def test_manifest_and_stage_results_are_traceable(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            result = self.make_executor().run(
                self.scenario,
                output_root=Path(temp_dir),
                seed=23,
            )
            manifest = json.loads(
                (result.run_dir / "run_manifest.json").read_text(encoding="utf-8")
            )
            self.assertEqual(manifest["seed"], 23)
            self.assertEqual(len(manifest["scenario_hash_sha256"]), 64)
            self.assertEqual(len(manifest["stages"]), 5)
            for stage in STAGES:
                provenance = result.stage_results[stage].provenance
                self.assertEqual(provenance["scenario_id"], self.scenario["scenario_id"])
                self.assertEqual(provenance["run_id"], result.run_id)
                self.assertEqual(len(provenance["input_hash_sha256"]), 64)


if __name__ == "__main__":
    unittest.main()
