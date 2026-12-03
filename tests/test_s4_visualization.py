from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from glof_pipeline.visualization import (
    VisualizationDataError,
    build_synchronized_frame_manifest,
    export_visualization_bundle,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
BASELINE_PATH = (
    PROJECT_ROOT
    / "artifacts"
    / "s3"
    / "scenarios"
    / "PALCACOCHA_TOY_001_BASELINE_EXECUTED.json"
)
COUNTERFACTUAL_PATH = (
    PROJECT_ROOT
    / "artifacts"
    / "s3"
    / "scenarios"
    / "PALCACOCHA_TOY_001_LAKE_LEVEL_MINUS_5M_EXECUTED.json"
)


class TestSynchronizedVisualization(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
        cls.counterfactual = json.loads(
            COUNTERFACTUAL_PATH.read_text(encoding="utf-8")
        )
        cls.manifest = build_synchronized_frame_manifest(
            cls.baseline,
            cls.counterfactual,
        )

    def test_native_frames_are_synchronized_and_traceable(self) -> None:
        self.assertEqual(self.manifest["frame_count"], 191)
        self.assertEqual(len(self.manifest["frames"]), 191)
        self.assertEqual(
            self.manifest["native_time_step_semantics"],
            "one_frame_per_native_P2_sample",
        )
        for frame in self.manifest["frames"]:
            self.assertAlmostEqual(frame["comparison"]["water_level_delta_m"], -5.0)
            for scenario_key in ("baseline", "counterfactual"):
                snapshot = frame["scenarios"][scenario_key]
                provenance = self.manifest["provenance_catalog"][
                    snapshot["provenance_ref"]
                ]
                self.assertEqual(
                    set(provenance["stage_bindings"]),
                    {"P0", "P1", "P2", "P3", "P4"},
                )
                for binding in provenance["stage_bindings"].values():
                    self.assertTrue(binding["model_id"])
                    self.assertTrue(binding["model_version"])

    def test_peak_frame_preserves_counterfactual_state_change(self) -> None:
        peak = max(
            self.manifest["frames"],
            key=lambda frame: frame["scenarios"]["baseline"]["instantaneous"][
                "overtopping_discharge_m3_s"
            ],
        )
        baseline = peak["scenarios"]["baseline"]
        lowered = peak["scenarios"]["counterfactual"]
        self.assertGreater(
            baseline["instantaneous"]["overtopping_discharge_m3_s"], 0.0
        )
        self.assertEqual(
            lowered["instantaneous"]["overtopping_discharge_m3_s"], 0.0
        )
        self.assertEqual(baseline["stage_states"]["P3"], "overtopping")
        self.assertEqual(lowered["stage_states"]["P3"], "no_overtopping")
        self.assertIn(
            baseline["stage_states"]["P4"],
            {"eroding", "accumulated_erosion"},
        )
        self.assertEqual(lowered["stage_states"]["P4"], "not_applicable")
        self.assertTrue(
            all(
                frame["scenarios"]["counterfactual"]["instantaneous"][
                    "cumulative_erosion_upper_m"
                ]
                == 0.0
                for frame in self.manifest["frames"]
            )
        )

    def test_time_axis_mismatch_is_rejected(self) -> None:
        changed = copy.deepcopy(self.counterfactual)
        p2 = next(
            item for item in changed["process_results"] if item["stage"] == "P2"
        )
        p2["outputs"]["dam_front_water_level_ts"][2]["time_s"] += 0.01
        with self.assertRaises(VisualizationDataError):
            build_synchronized_frame_manifest(self.baseline, changed)

    def test_export_bundle_creates_reviewable_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            manifest_path = root / "manifest.json"
            png_path = root / "overview.png"
            html_path = root / "viewer.html"
            result = export_visualization_bundle(
                self.baseline,
                self.counterfactual,
                manifest_path=manifest_path,
                png_path=png_path,
                html_path=html_path,
            )
            self.assertEqual(result["frame_count"], 191)
            self.assertGreater(png_path.stat().st_size, 50_000)
            self.assertEqual(png_path.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")
            html = html_path.read_text(encoding="utf-8")
            self.assertIn('id="manifest-data"', html)
            self.assertIn("synchronized_counterfactual_process_frames", html)
            self.assertNotIn("https://", html)
            self.assertNotIn("http://", html)
            self.assertLess(html_path.stat().st_size, 1_000_000)
            self.assertLess(manifest_path.stat().st_size, 2_000_000)
            exported = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(exported["frame_count"], 191)


if __name__ == "__main__":
    unittest.main()
