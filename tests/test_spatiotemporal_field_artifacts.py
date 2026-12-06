from __future__ import annotations

import json
import unittest
from pathlib import Path

import numpy as np

from glof_pipeline.spatiotemporal_field import verify_bundle_file_hashes


REPO_ROOT = Path(__file__).resolve().parents[1]
BUNDLE_DIR = REPO_ROOT / "artifacts" / "solver" / "field_bundle_v0.1"
MANIFEST_PATH = BUNDLE_DIR / "synthetic_topographic_wave_v0_1_manifest.json"


class TestSpatiotemporalFieldArtifacts(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    def test_bundle_hashes_and_shapes(self) -> None:
        self.assertTrue(verify_bundle_file_hashes(MANIFEST_PATH))
        self.assertEqual(self.manifest["time"]["frame_count"], 31)
        self.assertEqual(self.manifest["grid"]["nx"], 120)
        self.assertEqual(self.manifest["grid"]["ny"], 60)
        shape = self.manifest["packages"]["trajectory"]["arrays"]["depth_m"][
            "shape"
        ]
        self.assertEqual(shape, [31, 60, 120])

    def test_target_leakage_policy_is_explicit(self) -> None:
        policy = self.manifest["benchmark_policy"]
        self.assertTrue(policy["context_is_public_input"])
        self.assertTrue(policy["targets_are_hidden_by_default"])
        self.assertTrue(policy["split_before_rendering_or_frame_extraction"])
        self.assertEqual(
            self.manifest["packages"]["targets"]["visibility"],
            "hidden_evaluation_default",
        )

    def test_quality_and_claim_boundaries(self) -> None:
        quality = self.manifest["quality"]
        self.assertLessEqual(quality["maximum_absolute_relative_volume_drift"], 1e-12)
        self.assertLessEqual(quality["maximum_cfl_fraction"], 0.35 * (1 + 1e-12))
        self.assertGreater(quality["minimum_depth_m"], 0.0)
        self.assertFalse(self.manifest["claim_boundary"]["physical_experiment_validation"])
        self.assertFalse(self.manifest["claim_boundary"]["natural_site_prediction"])

    def test_target_mask_matches_arrival_finiteness(self) -> None:
        target_path = BUNDLE_DIR / self.manifest["packages"]["targets"]["path"]
        with np.load(target_path) as targets:
            self.assertTrue(
                np.array_equal(
                    np.isfinite(targets["arrival_time_s"]),
                    targets["arrival_mask"].astype(bool),
                )
            )

    def test_quicklook_artifacts_exist(self) -> None:
        for name in (
            "synthetic_topographic_wave_v0_1_quicklook.png",
            "synthetic_topographic_wave_v0_1_frame_strip.png",
        ):
            self.assertGreater((BUNDLE_DIR / name).stat().st_size, 100_000)


if __name__ == "__main__":
    unittest.main()
