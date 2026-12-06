from __future__ import annotations

import unittest

from glof_pipeline.spatial_benchmark import (
    PREFIX_END_S,
    SPATIAL_TASK_IDS,
    default_spatial_scenario_specs,
    score_spatial_predictions,
    spatial_public_input_arrays,
    spatial_targets,
    simulate_spatial_scenario,
)


class TestSpatialBenchmark(unittest.TestCase):
    def test_default_specs_keep_families_in_one_split(self) -> None:
        specs = default_spatial_scenario_specs()
        self.assertEqual(len(specs), 12)
        family_splits: dict[str, set[str]] = {}
        for spec in specs:
            family_splits.setdefault(spec.family_id, set()).add(spec.split)
        self.assertTrue(all(len(splits) == 1 for splits in family_splits.values()))
        self.assertEqual({spec.split for spec in specs}, {"train", "validation", "test"})

    def test_public_arrays_end_at_prefix_and_targets_use_future(self) -> None:
        result = simulate_spatial_scenario(default_spatial_scenario_specs()[0])
        arrays = spatial_public_input_arrays(result)
        self.assertLessEqual(float(arrays["prefix_time_s"][-1]), PREFIX_END_S)
        self.assertNotIn("future_maximum_speed_m_s", arrays)
        targets = spatial_targets(result)
        self.assertGreater(targets["future_maximum_speed_m_s"], 0.0)
        self.assertGreater(targets["future_maximum_absolute_surface_anomaly_m"], 0.0)
        self.assertIn(targets["future_speed_band"], {"low", "high"})

    def test_regression_scorer_requires_exact_ids(self) -> None:
        references = [
            {
                "sample_id": "a",
                "task_id": SPATIAL_TASK_IDS[0],
                "target": {"value": 1.0},
            },
            {
                "sample_id": "b",
                "task_id": SPATIAL_TASK_IDS[0],
                "target": {"value": 2.0},
            },
        ]
        result = score_spatial_predictions(
            references,
            [
                {"sample_id": "a", "prediction": 1.5},
                {"sample_id": "b", "prediction": 2.5},
            ],
        )
        self.assertAlmostEqual(result["mae"], 0.5)
        with self.assertRaises(ValueError):
            score_spatial_predictions(
                references, [{"sample_id": "a", "prediction": 1.0}]
            )

    def test_classification_scorer(self) -> None:
        references = [
            {
                "sample_id": "a",
                "task_id": SPATIAL_TASK_IDS[2],
                "target": {"label": "low"},
            },
            {
                "sample_id": "b",
                "task_id": SPATIAL_TASK_IDS[2],
                "target": {"label": "high"},
            },
        ]
        result = score_spatial_predictions(
            references,
            [
                {"sample_id": "a", "prediction": "low"},
                {"sample_id": "b", "prediction": "high"},
            ],
        )
        self.assertEqual(result["macro_f1"], 1.0)
        self.assertEqual(result["accuracy"], 1.0)


if __name__ == "__main__":
    unittest.main()
