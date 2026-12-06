from __future__ import annotations

import math
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np


REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.solver_evaluation import (  # noqa: E402
    load_bullard_probe_window,
    regression_metrics,
    simple_wave_boundary_primitive,
    timing_error_metrics,
)


class TestSolverEvaluation(unittest.TestCase):
    def test_simple_wave_rest_state(self) -> None:
        depth, velocity_x, velocity_y = simple_wave_boundary_primitive(
            elevation_m=0.0,
            still_water_depth_m=0.5,
        )
        self.assertEqual(depth, 0.5)
        self.assertAlmostEqual(velocity_x, 0.0)
        self.assertEqual(velocity_y, 0.0)

    def test_simple_wave_positive_elevation_has_positive_velocity(self) -> None:
        depth, velocity_x, _ = simple_wave_boundary_primitive(
            elevation_m=0.05,
            still_water_depth_m=0.5,
        )
        self.assertEqual(depth, 0.55)
        self.assertGreater(velocity_x, 0.0)
        expected = 2.0 * (math.sqrt(9.81 * 0.55) - math.sqrt(9.81 * 0.5))
        self.assertAlmostEqual(velocity_x, expected)

    def test_simple_wave_rejects_dry_boundary(self) -> None:
        with self.assertRaises(ValueError):
            simple_wave_boundary_primitive(
                elevation_m=-0.5,
                still_water_depth_m=0.5,
            )

    def test_regression_metrics(self) -> None:
        metrics = regression_metrics([1.0, 2.0], [1.0, 1.0])
        self.assertEqual(metrics["count"], 2)
        self.assertEqual(metrics["mae_m"], 0.5)
        self.assertAlmostEqual(metrics["rmse_m"], math.sqrt(0.5))
        self.assertEqual(metrics["mean_bias_m"], -0.5)
        self.assertEqual(metrics["within_30_percent_fraction"], 0.5)

    def test_timing_error_metrics(self) -> None:
        metrics = timing_error_metrics(
            [
                {"observed_peak_time_s": 1.0, "predicted_peak_time_s": 1.2},
                {"observed_peak_time_s": 3.0, "predicted_peak_time_s": 2.0},
            ]
        )
        self.assertEqual(metrics["count"], 2)
        self.assertAlmostEqual(metrics["mae_s"], 0.6)
        self.assertAlmostEqual(metrics["mean_bias_s"], -0.4)
        self.assertEqual(metrics["within_1_s_fraction"], 1.0)

    def test_load_bullard_window_filters_time_and_columns(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "case.tab"
            lines = ["Time(s)\tP1(m)\tP2(m)"]
            for time_s in np.arange(-2.0, 1.01, 0.1):
                lines.append(f"{time_s:.1f}\t{time_s:.3f}\t{2*time_s:.3f}")
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            data = load_bullard_probe_window(
                path,
                end_time_s=0.5,
                probes=("P1", "P2"),
            )
        self.assertGreaterEqual(float(data["time_s"].min()), -1.0)
        self.assertLessEqual(float(data["time_s"].max()), 0.5)
        np.testing.assert_allclose(data["P2"], 2.0 * data["P1"])


if __name__ == "__main__":
    unittest.main()
