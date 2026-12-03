from __future__ import annotations

import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from glof_pipeline.benchmarking import (
    TASK_IDS,
    audit_benchmark,
    build_task_samples,
    evaluate_baselines,
    export_benchmark,
    score_prediction_rows,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = PROJECT_ROOT / "artifacts" / "s5" / "scenario_catalog_v0.1.json"


class TestBenchmarkV01(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
        cls.samples = build_task_samples(cls.catalog["rows"])

    def test_three_tasks_have_expected_counts(self) -> None:
        self.assertEqual(set(self.samples), set(TASK_IDS))
        self.assertEqual(len(self.samples[TASK_IDS[0]]), 18)
        self.assertEqual(len(self.samples[TASK_IDS[1]]), 18)
        self.assertEqual(len(self.samples[TASK_IDS[2]]), 15)

    def test_volume_groups_are_isolated_by_split(self) -> None:
        expected = {0.75: "train", 1.0: "validation", 1.25: "test"}
        for task_rows in self.samples.values():
            for sample in task_rows:
                scale = sample["modalities"]["structured"][
                    "effective_entry_volume_scale"
                ]
                self.assertEqual(sample["split"], expected[scale])

    def test_targets_do_not_appear_in_structured_inputs(self) -> None:
        report = audit_benchmark(self.samples)
        self.assertTrue(
            report["checks"]["no_target_fields_in_structured_inputs"]
        )
        self.assertFalse(report["input_leakage_fields"])

    def test_provenance_and_class_coverage_pass(self) -> None:
        report = audit_benchmark(self.samples)
        self.assertTrue(report["checks"]["provenance_complete"])
        self.assertTrue(
            report["checks"]["classification_labels_covered_in_every_split"]
        )

    def test_baselines_are_deterministic_and_finite(self) -> None:
        first = evaluate_baselines(self.samples)
        second = evaluate_baselines(self.samples)
        self.assertEqual(first, second)
        for task in first["tasks"].values():
            for baselines in task["baselines"].values():
                for metrics in baselines.values():
                    for key, value in metrics.items():
                        if key in {"confusion_matrix", "r2"}:
                            continue
                        self.assertTrue(isinstance(value, (int, float)))

    def test_export_is_complete_and_reproducible(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "v0.1"
            first = export_benchmark(self.catalog, output_root=root)
            first_manifest = (root / "dataset_manifest.json").read_bytes()
            second = export_benchmark(self.catalog, output_root=root)
            self.assertEqual(
                first_manifest,
                (root / "dataset_manifest.json").read_bytes(),
            )
            self.assertTrue(first["quality_report"]["all_checks_passed"])
            self.assertEqual(first["manifest"], second["manifest"])
            self.assertEqual(len(list((root / "data").rglob("*.jsonl"))), 9)
            self.assertEqual(
                len(list((root / "assets" / "input_cards").glob("*.svg"))),
                18,
            )
            for asset in (root / "assets" / "input_cards").glob("*.svg"):
                ET.parse(asset)
                content = asset.read_text(encoding="utf-8")
                self.assertNotIn("pulse_overtopping", content)
                self.assertNotIn("no_overtopping", content)

    def test_prediction_scorer_requires_exact_ids(self) -> None:
        references = [
            sample
            for sample in self.samples[TASK_IDS[0]]
            if sample["split"] == "test"
        ]
        perfect = [
            {
                "sample_id": sample["sample_id"],
                "prediction": sample["target"]["label"],
            }
            for sample in references
        ]
        result = score_prediction_rows(references, perfect)
        self.assertEqual(result["metrics"]["accuracy"], 1.0)
        with self.assertRaises(ValueError):
            score_prediction_rows(references, perfect[:-1])


if __name__ == "__main__":
    unittest.main()
