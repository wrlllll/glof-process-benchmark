from __future__ import annotations

import unittest

import numpy as np

from glof_pipeline.spatial_ablation import (
    extract_global_prefix_features,
    extract_source_geometry_features,
    extract_spatial_prefix_features,
    fit_ridge,
    predict_ridge,
    select_grouped_ridge,
)


class TestSpatialAblation(unittest.TestCase):
    def test_feature_extractors_include_spatial_information(self) -> None:
        x = np.linspace(0.05, 5.95, 60)
        y = np.linspace(0.05, 2.95, 30)
        x_grid = x[None, :]
        y_grid = y[:, None]
        initial = np.exp(-((x_grid - 1.25) ** 2 + (y_grid - 1.2) ** 2) / 0.03)
        arrays = {
            "x_center_m": x,
            "y_center_m": y,
            "bed_elevation_m": np.broadcast_to(0.02 * x_grid, (30, 60)),
            "prefix_surface_anomaly_m": np.stack([initial, 0.5 * initial]),
            "prefix_speed_m_s": np.stack([np.zeros_like(initial), 0.2 * initial]),
        }
        global_features = extract_global_prefix_features(arrays)
        spatial_features = extract_spatial_prefix_features(arrays)
        source_features = extract_source_geometry_features(arrays)
        self.assertEqual(global_features.shape, (2,))
        self.assertEqual(source_features.shape, (6,))
        self.assertEqual(spatial_features.shape, (12,))
        self.assertLess(abs(spatial_features[2] - 1.25), 0.05)

    def test_ridge_fit_and_prediction(self) -> None:
        x = np.asarray([[0.0], [1.0], [2.0], [3.0]])
        y = 1.0 + 2.0 * x[:, 0]
        fit = fit_ridge(x, y, 0.0)
        prediction = predict_ridge(fit, x)
        np.testing.assert_allclose(prediction, y, atol=1e-10)

    def test_grouped_selection_is_deterministic(self) -> None:
        x = np.asarray([[0.0], [1.0], [0.1], [1.1]])
        y = np.asarray([0.0, 1.0, 0.1, 1.1])
        groups = np.asarray(["a", "a", "b", "b"])
        selected, trials = select_grouped_ridge(
            x, y, groups, task_kind="regression", regularizations=(0.0, 1.0)
        )
        self.assertIn(selected, {0.0, 1.0})
        self.assertEqual(len(trials), 2)


if __name__ == "__main__":
    unittest.main()
