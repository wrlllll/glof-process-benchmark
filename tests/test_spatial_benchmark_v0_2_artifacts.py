from __future__ import annotations

import json
import unittest
from collections import defaultdict
from pathlib import Path

import numpy as np

from glof_pipeline.spatial_benchmark import sha256_file
from glof_pipeline.spatial_benchmark_v0_2 import V02_PREFIX_END_S


REPO_ROOT = Path(__file__).resolve().parents[1]
BENCHMARK_ROOT = REPO_ROOT / "benchmark" / "spatial_v0.2"


class TestSpatialBenchmarkV02Artifacts(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.quality = json.loads(
            (BENCHMARK_ROOT / "quality_report.json").read_text(encoding="utf-8")
        )
        cls.catalog = json.loads(
            (BENCHMARK_ROOT / "scenario_catalog.json").read_text(encoding="utf-8")
        )
        cls.baseline = json.loads(
            (BENCHMARK_ROOT / "baseline_results.json").read_text(encoding="utf-8")
        )

    def test_quality_checks_and_counts(self) -> None:
        self.assertTrue(self.quality["all_quality_checks_passed"])
        self.assertTrue(all(self.quality["quality_checks"].values()))
        self.assertEqual(self.quality["scenario_count"], 32)
        self.assertEqual(self.quality["task_sample_count"], 96)

    def test_terrain_families_are_split_isolated(self) -> None:
        terrain_splits: dict[str, set[str]] = defaultdict(set)
        for record in self.catalog:
            terrain_splits[record["terrain_family_id"]].add(record["split"])
        self.assertTrue(all(len(value) == 1 for value in terrain_splits.values()))

    def test_inputs_are_prefix_only_and_hash_verified(self) -> None:
        forbidden = {"far_field_arrival_time_s", "transmission_ratio", "transmission_band"}
        for record in self.catalog:
            array_path = REPO_ROOT / record["array_uri"]
            image_path = REPO_ROOT / record["image_uri"]
            self.assertEqual(sha256_file(array_path), record["input_sha256"])
            self.assertEqual(sha256_file(image_path), record["image_sha256"])
            with np.load(array_path) as arrays:
                self.assertLessEqual(float(arrays["prefix_time_s"][-1]), V02_PREFIX_END_S)
                self.assertTrue(forbidden.isdisjoint(arrays.files))

    def test_global_baseline_exposes_remaining_difficulty(self) -> None:
        arrival = self.baseline["tasks"]["SV2_T2_FAR_FIELD_ARRIVAL"]["splits"]["test"]
        transmission = self.baseline["tasks"]["SV2_T3_TRANSMISSION_BAND"]["splits"]["test"]
        self.assertLess(arrival["r2"], 0.5)
        self.assertLess(transmission["macro_f1"], 0.8)

    def test_claim_boundary_remains_synthetic(self) -> None:
        boundary = self.quality["claim_boundary"]
        self.assertTrue(boundary["synthetic_terrain_only"])
        self.assertFalse(boundary["multimodal_model_evaluated"])
        self.assertFalse(boundary["physical_observation_truth"])


if __name__ == "__main__":
    unittest.main()
