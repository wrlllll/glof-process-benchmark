from __future__ import annotations

import json
import unittest
from collections import defaultdict
from pathlib import Path

import numpy as np

from glof_pipeline.spatial_benchmark import PREFIX_END_S, sha256_file


REPO_ROOT = Path(__file__).resolve().parents[1]
BENCHMARK_ROOT = REPO_ROOT / "benchmark" / "spatial_v0.1"


class TestSpatialBenchmarkArtifacts(unittest.TestCase):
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

    def test_quality_report_passes_and_counts_match(self) -> None:
        self.assertTrue(self.quality["all_quality_checks_passed"])
        self.assertTrue(all(self.quality["quality_checks"].values()))
        self.assertEqual(self.quality["scenario_count"], 12)
        self.assertEqual(self.quality["task_sample_count"], 36)

    def test_family_groups_do_not_cross_splits(self) -> None:
        family_splits: dict[str, set[str]] = defaultdict(set)
        for record in self.catalog:
            family_splits[record["family_id"]].add(record["split"])
        self.assertTrue(all(len(splits) == 1 for splits in family_splits.values()))

    def test_public_inputs_end_at_prefix_and_hashes_match(self) -> None:
        forbidden = {
            "future_maximum_speed_m_s",
            "future_maximum_absolute_surface_anomaly_m",
            "future_speed_band",
        }
        for record in self.catalog:
            input_path = REPO_ROOT / record["array_uri"]
            image_path = REPO_ROOT / record["image_uri"]
            self.assertEqual(sha256_file(input_path), record["input_sha256"])
            self.assertEqual(sha256_file(image_path), record["image_sha256"])
            with np.load(input_path) as arrays:
                self.assertLessEqual(float(arrays["prefix_time_s"][-1]), PREFIX_END_S)
                self.assertTrue(forbidden.isdisjoint(arrays.files))

    def test_each_split_covers_both_classes(self) -> None:
        counts = self.quality["speed_band_label_counts"]
        for split in ("train", "validation", "test"):
            self.assertEqual(set(counts[split]), {"low", "high"})

    def test_claim_boundary_and_baseline_are_explicit(self) -> None:
        boundary = self.quality["claim_boundary"]
        self.assertFalse(boundary["multimodal_model_evaluated"])
        self.assertFalse(boundary["physical_observation_truth"])
        self.assertEqual(
            self.baseline["tasks"]["ST3_FUTURE_SPEED_BAND"]["splits"]["test"][
                "macro_f1"
            ],
            1.0,
        )


if __name__ == "__main__":
    unittest.main()
