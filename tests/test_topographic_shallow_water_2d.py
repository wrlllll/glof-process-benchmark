from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np


REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.shallow_water_2d import (  # noqa: E402
    CartesianGrid2D,
    ShallowWater2DConfig,
    ShallowWater2DSolver,
)
from glof_pipeline.topographic_shallow_water_2d import (  # noqa: E402
    TopographicShallowWater2DSolver,
)


class TestTopographicShallowWater2D(unittest.TestCase):
    def setUp(self) -> None:
        self.grid = CartesianGrid2D(nx=40, ny=12, dx_m=0.1, dy_m=0.1)
        x = self.grid.x_centers_m[None, :]
        y = self.grid.y_centers_m[:, None]
        self.bed = 0.18 * np.exp(-((x - 2.0) ** 2) / 0.45) * (
            0.85 + 0.15 * np.cos(2.0 * np.pi * y / 1.2)
        )
        self.config = ShallowWater2DConfig(
            cfl_target=0.35,
            boundary_x="periodic",
            boundary_y="reflective",
        )
        self.solver = TopographicShallowWater2DSolver(
            self.grid, self.bed, self.config
        )

    def test_lake_at_rest_is_preserved_over_nonuniform_bed(self) -> None:
        initial = self.solver.state_from_free_surface(0.7)
        final, _ = self.solver.run(initial, end_time_s=1.0)
        free_surface = self.solver.free_surface_elevation_m(final)
        _, velocity_x, velocity_y = self.solver.primitive(final)
        np.testing.assert_allclose(free_surface, 0.7, atol=2.0e-14, rtol=0)
        np.testing.assert_allclose(velocity_x, 0.0, atol=2.0e-14, rtol=0)
        np.testing.assert_allclose(velocity_y, 0.0, atol=2.0e-14, rtol=0)

    def test_periodic_dynamic_state_conserves_volume(self) -> None:
        x = self.grid.x_centers_m[None, :]
        free_surface = 0.7 + 0.02 * np.exp(-((x - 1.0) ** 2) / 0.08)
        initial = self.solver.state_from_free_surface(free_surface)
        initial_volume = self.solver.diagnostics(initial)["water_volume_m3"]
        final, _ = self.solver.run(initial, end_time_s=0.5)
        final_volume = self.solver.diagnostics(final)["water_volume_m3"]
        self.assertLess(abs(final_volume - initial_volume) / initial_volume, 1.0e-12)
        self.assertNotEqual(
            self.solver.state_sha256(initial), self.solver.state_sha256(final)
        )

    def test_flat_bed_matches_v0_1_first_order_step(self) -> None:
        bed = np.zeros((self.grid.ny, self.grid.nx))
        topographic = TopographicShallowWater2DSolver(
            self.grid, bed, self.config
        )
        flat = ShallowWater2DSolver(self.grid, self.config)
        state = flat.right_going_gaussian_state(
            still_water_depth_m=0.5,
            amplitude_m=0.02,
            center_x_m=1.0,
            sigma_x_m=0.25,
        )
        time_step = min(
            flat.stable_time_step_s(state),
            topographic.stable_time_step_s(state),
        )
        flat_next, _ = flat.step(state, time_step_s=time_step)
        topo_next, _ = topographic.step(state, time_step_s=time_step)
        np.testing.assert_allclose(
            topo_next.conserved,
            flat_next.conserved,
            atol=1.0e-14,
            rtol=0,
        )

    def test_invalid_bed_and_dry_free_surface_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            TopographicShallowWater2DSolver(
                self.grid,
                np.zeros((self.grid.ny, self.grid.nx - 1)),
                self.config,
            )
        with self.assertRaises(ValueError):
            self.solver.state_from_free_surface(0.0)

    def test_second_order_lake_at_rest_is_well_balanced(self) -> None:
        solver = TopographicShallowWater2DSolver(
            self.grid,
            self.bed,
            ShallowWater2DConfig(
                cfl_target=0.35,
                boundary_x="periodic",
                boundary_y="reflective",
                spatial_order=2,
            ),
        )
        initial = solver.state_from_free_surface(0.7)
        final, _ = solver.run(initial, end_time_s=1.0)
        free_surface = solver.free_surface_elevation_m(final)
        _, velocity_x, velocity_y = solver.primitive(final)
        np.testing.assert_allclose(free_surface, 0.7, atol=2.0e-14, rtol=0)
        np.testing.assert_allclose(velocity_x, 0.0, atol=2.0e-14, rtol=0)
        np.testing.assert_allclose(velocity_y, 0.0, atol=2.0e-14, rtol=0)
        self.assertEqual(
            solver.solver_id,
            "SWE2D_WELL_BALANCED_SURFACE_MUSCL_SSPRK2_WET_V0_4",
        )

    def test_second_order_dynamic_state_conserves_volume(self) -> None:
        solver = TopographicShallowWater2DSolver(
            self.grid,
            self.bed,
            ShallowWater2DConfig(
                cfl_target=0.35,
                boundary_x="periodic",
                boundary_y="periodic",
                spatial_order=2,
            ),
        )
        x = self.grid.x_centers_m[None, :]
        y = self.grid.y_centers_m[:, None]
        surface = 0.7 + 0.02 * np.exp(
            -((x - 1.0) ** 2) / 0.08 - ((y - 0.6) ** 2) / 0.06
        )
        initial = solver.state_from_free_surface(surface)
        initial_volume = solver.diagnostics(initial)["water_volume_m3"]
        final, _ = solver.run(initial, end_time_s=0.5)
        final_volume = solver.diagnostics(final)["water_volume_m3"]
        self.assertLess(abs(final_volume - initial_volume) / initial_volume, 1.0e-12)

    def test_topographic_probe_reports_bed_depth_and_surface(self) -> None:
        state = self.solver.state_from_free_surface(0.7)
        sample = self.solver.topographic_probe(state, x_m=2.0, y_m=0.6)
        self.assertAlmostEqual(
            sample["bed_elevation_m"] + sample["depth_m"],
            sample["free_surface_elevation_m"],
        )
        self.assertAlmostEqual(sample["free_surface_elevation_m"], 0.7)


if __name__ == "__main__":
    unittest.main()
