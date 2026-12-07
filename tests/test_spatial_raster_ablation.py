from __future__ import annotations

import unittest

import numpy as np

from glof_pipeline.spatial_benchmark_v0_2 import terrain_bed
from glof_pipeline.spatial_raster_ablation import (
    RASTER_VARIANTS,
    block_average,
    expanded_training_specs,
    extract_masked_raster_features,
    raster_channels,
)


class SpatialRasterAblationTests(unittest.TestCase):
    def test_expansion_contains_four_training_terrains_and_32_scenarios(self) -> None:
        specs = expanded_training_specs()
        self.assertEqual(len(specs), 32)
        self.assertEqual(len({spec.scenario_id for spec in specs}), 32)
        self.assertEqual(
            {spec.terrain_family_id for spec in specs},
            {"TERRAIN_E", "TERRAIN_F", "TERRAIN_G", "TERRAIN_H"},
        )
        self.assertEqual({spec.split for spec in specs}, {"train"})

    def test_new_terrains_are_distinct_and_finite(self) -> None:
        x = np.linspace(0.05, 5.95, 60)[None, :]
        y = np.linspace(0.05, 2.95, 30)[:, None]
        beds = [terrain_bed(name, x, y) for name in ("TERRAIN_E", "TERRAIN_F", "TERRAIN_G", "TERRAIN_H")]
        self.assertTrue(all(np.all(np.isfinite(bed)) for bed in beds))
        self.assertTrue(all(bed.shape == (30, 60) for bed in beds))
        self.assertEqual(len({bed.tobytes() for bed in beds}), 4)

    def test_block_average_preserves_constant_and_mean(self) -> None:
        field = np.arange(1800, dtype=float).reshape(30, 60)
        pooled = block_average(field)
        self.assertEqual(pooled.shape, (3, 6))
        self.assertAlmostEqual(float(np.mean(pooled)), float(np.mean(field)))

    def test_channel_masks_keep_common_108_feature_interface(self) -> None:
        bed = np.arange(1800, dtype=float).reshape(30, 60) / 1800.0
        anomaly = np.stack([np.full((30, 60), index + 1.0) for index in range(9)])
        speed = anomaly * 2.0
        arrays = {
            "bed_elevation_m": bed,
            "prefix_time_s": np.linspace(0.0, 0.4, 9),
            "prefix_surface_anomaly_m": anomaly,
            "prefix_speed_m_s": speed,
        }
        channels = raster_channels(arrays)
        self.assertEqual(channels.shape, (6, 3, 6))
        features = {
            name: extract_masked_raster_features(arrays, name) for name in RASTER_VARIANTS
        }
        self.assertTrue(all(value.shape == (108,) for value in features.values()))
        self.assertTrue(np.all(features["no_bathymetry"][:18] == 0.0))
        self.assertTrue(np.all(features["no_dynamics"][18:] == 0.0))
        last = features["last_frame_only"].reshape(6, 3, 6)
        self.assertTrue(np.all(last[[1, 2, 4]] == 0.0))
        self.assertTrue(np.any(last[[0, 3, 5]] != 0.0))


if __name__ == "__main__":
    unittest.main()
