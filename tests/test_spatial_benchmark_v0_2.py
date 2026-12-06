from __future__ import annotations

import unittest

import numpy as np

from glof_pipeline.spatial_benchmark_v0_2 import (
    V02_PREFIX_END_S,
    default_v02_specs,
    simulate_v02_scenario,
    terrain_bed,
    v02_public_input_arrays,
    score_v02_predictions,
    SPATIAL_V02_TASK_IDS,
    v02_targets,
)


class TestSpatialBenchmarkV02(unittest.TestCase):
    def test_design_has_terrain_level_split_isolation(self) -> None:
        specs = default_v02_specs()
        self.assertEqual(len(specs), 32)
        terrain_splits: dict[str, set[str]] = {}
        for spec in specs:
            terrain_splits.setdefault(spec.terrain_family_id, set()).add(spec.split)
        self.assertTrue(all(len(splits) == 1 for splits in terrain_splits.values()))
        self.assertEqual({spec.split for spec in specs}, {"train", "validation", "test"})

    def test_terrain_families_are_distinct(self) -> None:
        x = np.linspace(0.05, 5.95, 60)[None, :]
        y = np.linspace(0.05, 2.95, 30)[:, None]
        beds = [terrain_bed(name, x, y) for name in ("TERRAIN_A", "TERRAIN_B", "TERRAIN_C", "TERRAIN_D")]
        for left, right in zip(beds[:-1], beds[1:]):
            self.assertGreater(float(np.max(np.abs(left - right))), 0.02)

    def test_public_prefix_and_far_field_targets(self) -> None:
        result = simulate_v02_scenario(default_v02_specs()[0])
        arrays = v02_public_input_arrays(result)
        self.assertLessEqual(float(arrays["prefix_time_s"][-1]), V02_PREFIX_END_S)
        targets = v02_targets(result)
        self.assertGreater(targets["far_field_peak_surface_anomaly_m"], 0.0)
        self.assertGreater(targets["transmission_ratio"], 0.0)
        self.assertIn(targets["transmission_band"], {"low", "high"})
        self.assertLessEqual(result.maximum_cfl_fraction, 0.35 * (1 + 1e-12))
        self.assertLessEqual(result.maximum_absolute_relative_volume_drift, 1e-12)

    def test_v02_scorer_requires_exact_ids(self) -> None:
        references = [
            {
                "sample_id": "x",
                "task_id": SPATIAL_V02_TASK_IDS[1],
                "target": {"value": 1.2},
            }
        ]
        result = score_v02_predictions(
            references, [{"sample_id": "x", "prediction": 1.1}]
        )
        self.assertAlmostEqual(result["mae"], 0.1)
        with self.assertRaises(ValueError):
            score_v02_predictions(references, [])


if __name__ == "__main__":
    unittest.main()
