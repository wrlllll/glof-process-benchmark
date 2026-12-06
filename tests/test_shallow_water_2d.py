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


class TestShallowWater2DSolver(unittest.TestCase):
    def setUp(self) -> None:
        self.grid = CartesianGrid2D(nx=24, ny=8, dx_m=0.2, dy_m=0.2)
        self.config = ShallowWater2DConfig(
            cfl_target=0.35,
            boundary_x="periodic",
            boundary_y="periodic",
        )
        self.solver = ShallowWater2DSolver(self.grid, self.config)

    def test_still_water_is_preserved_exactly(self) -> None:
        initial = self.solver.state_from_primitive(0.5)
        final, history = self.solver.run(initial, end_time_s=0.5)
        depth, velocity_x, velocity_y = self.solver.primitive(final)
        np.testing.assert_allclose(depth, 0.5, atol=1.0e-14, rtol=0)
        np.testing.assert_allclose(velocity_x, 0.0, atol=1.0e-14, rtol=0)
        np.testing.assert_allclose(velocity_y, 0.0, atol=1.0e-14, rtol=0)
        self.assertGreater(len(history), 1)

    def test_uniform_flow_is_preserved_with_periodic_boundaries(self) -> None:
        initial = self.solver.state_from_primitive(0.5, 0.3, -0.1)
        final, _ = self.solver.run(initial, end_time_s=0.25)
        depth, velocity_x, velocity_y = self.solver.primitive(final)
        np.testing.assert_allclose(depth, 0.5, atol=1.0e-14, rtol=0)
        np.testing.assert_allclose(velocity_x, 0.3, atol=1.0e-14, rtol=0)
        np.testing.assert_allclose(velocity_y, -0.1, atol=1.0e-14, rtol=0)

    def test_second_order_still_water_and_uniform_flow_are_preserved(self) -> None:
        solver = ShallowWater2DSolver(
            self.grid,
            ShallowWater2DConfig(
                cfl_target=0.35,
                boundary_x="periodic",
                boundary_y="periodic",
                spatial_order=2,
            ),
        )
        still, _ = solver.run(solver.state_from_primitive(0.5), end_time_s=0.3)
        depth, velocity_x, velocity_y = solver.primitive(still)
        np.testing.assert_allclose(depth, 0.5, atol=1.0e-14, rtol=0)
        np.testing.assert_allclose(velocity_x, 0.0, atol=1.0e-14, rtol=0)
        np.testing.assert_allclose(velocity_y, 0.0, atol=1.0e-14, rtol=0)

        moving, _ = solver.run(
            solver.state_from_primitive(0.5, 0.3, -0.1), end_time_s=0.3
        )
        depth, velocity_x, velocity_y = solver.primitive(moving)
        np.testing.assert_allclose(depth, 0.5, atol=1.0e-14, rtol=0)
        np.testing.assert_allclose(velocity_x, 0.3, atol=1.0e-14, rtol=0)
        np.testing.assert_allclose(velocity_y, -0.1, atol=1.0e-14, rtol=0)

    def test_second_order_periodic_gaussian_conserves_volume(self) -> None:
        solver = ShallowWater2DSolver(
            self.grid,
            ShallowWater2DConfig(
                cfl_target=0.35,
                boundary_x="periodic",
                boundary_y="reflective",
                spatial_order=2,
            ),
        )
        initial = solver.right_going_gaussian_state(
            still_water_depth_m=0.5,
            amplitude_m=0.04,
            center_x_m=1.2,
            sigma_x_m=0.3,
        )
        initial_volume = solver.diagnostics(initial)["water_volume_m3"]
        final, _ = solver.run(initial, end_time_s=0.75)
        final_volume = solver.diagnostics(final)["water_volume_m3"]
        self.assertLess(abs(final_volume - initial_volume) / initial_volume, 1.0e-12)
        self.assertEqual(
            solver.solver_id, "SWE2D_MUSCL_SSPRK2_RUSANOV_FLAT_WET_V0_2"
        )

    def test_periodic_gaussian_conserves_water_volume(self) -> None:
        initial = self.solver.right_going_gaussian_state(
            still_water_depth_m=0.5,
            amplitude_m=0.04,
            center_x_m=1.2,
            sigma_x_m=0.3,
        )
        initial_volume = self.solver.diagnostics(initial)["water_volume_m3"]
        final, history = self.solver.run(initial, end_time_s=0.75)
        final_volume = self.solver.diagnostics(final)["water_volume_m3"]
        self.assertLess(abs(final_volume - initial_volume) / initial_volume, 1.0e-12)
        self.assertTrue(
            all(
                row.get("cfl_fraction", 0.0)
                <= self.config.cfl_target * (1.0 + 1.0e-12)
                for row in history
            )
        )

    def test_requested_time_step_above_cfl_is_rejected(self) -> None:
        initial = self.solver.state_from_primitive(0.5)
        stable = self.solver.stable_time_step_s(initial)
        with self.assertRaises(ValueError):
            self.solver.step(initial, time_step_s=stable * 1.01)

    def test_prescribed_left_boundary_drives_wave_into_domain(self) -> None:
        solver = ShallowWater2DSolver(
            self.grid,
            ShallowWater2DConfig(
                cfl_target=0.35,
                boundary_x="transmissive",
                boundary_y="reflective",
            ),
        )
        initial = solver.state_from_primitive(0.5)
        initial_volume = solver.diagnostics(initial)["water_volume_m3"]

        def boundary(time_s: float) -> tuple[float, float, float]:
            if time_s <= 0.25:
                return 0.55, 0.20, 0.0
            return 0.5, 0.0, 0.0

        final, _ = solver.run(
            initial,
            end_time_s=0.35,
            left_boundary_function=boundary,
        )
        final_volume = solver.diagnostics(final)["water_volume_m3"]
        depth, _, velocity_y = solver.primitive(final)
        self.assertGreater(final_volume, initial_volume)
        self.assertGreater(float(depth[:, 0].mean()), 0.5)
        np.testing.assert_allclose(velocity_y, 0.0, atol=1.0e-14, rtol=0)

    def test_prescribed_left_boundary_rejects_periodic_x(self) -> None:
        initial = self.solver.state_from_primitive(0.5)
        with self.assertRaises(ValueError):
            self.solver.step(
                initial,
                left_boundary_primitive=(0.55, 0.1, 0.0),
            )

    def test_prescribed_left_boundary_checks_depth(self) -> None:
        solver = ShallowWater2DSolver(
            self.grid,
            ShallowWater2DConfig(boundary_x="transmissive"),
        )
        initial = solver.state_from_primitive(0.5)
        with self.assertRaises(ValueError):
            solver.step(
                initial,
                left_boundary_primitive=(0.0, 0.0, 0.0),
            )

    def test_dry_or_near_dry_initial_cells_are_rejected(self) -> None:
        depth = np.full((self.grid.ny, self.grid.nx), 0.5)
        depth[0, 0] = 0.0
        with self.assertRaises(ValueError):
            self.solver.state_from_primitive(depth)

    def test_reflective_y_boundary_keeps_transverse_uniform_wave_uniform(self) -> None:
        solver = ShallowWater2DSolver(
            self.grid,
            ShallowWater2DConfig(
                cfl_target=0.35,
                boundary_x="periodic",
                boundary_y="reflective",
            ),
        )
        initial = solver.right_going_gaussian_state(
            still_water_depth_m=0.5,
            amplitude_m=0.03,
            center_x_m=1.0,
            sigma_x_m=0.25,
        )
        final, _ = solver.run(initial, end_time_s=0.4)
        depth, _, velocity_y = solver.primitive(final)
        np.testing.assert_allclose(
            depth,
            np.broadcast_to(depth[0:1, :], depth.shape),
            atol=1.0e-13,
            rtol=0,
        )
        np.testing.assert_allclose(velocity_y, 0.0, atol=1.0e-14, rtol=0)

    def test_state_hash_is_deterministic(self) -> None:
        first = self.solver.state_from_primitive(0.5, 0.1, 0.0)
        second = self.solver.state_from_primitive(0.5, 0.1, 0.0)
        self.assertEqual(
            self.solver.state_sha256(first), self.solver.state_sha256(second)
        )

    def test_probe_records_requested_and_actual_cell_location(self) -> None:
        state = self.solver.state_from_primitive(0.5)
        probe = self.solver.probe(state, x_m=0.41, y_m=0.39)
        self.assertEqual(probe["depth_m"], 0.5)
        self.assertAlmostEqual(probe["cell_x_m"], 0.5)
        self.assertAlmostEqual(probe["cell_y_m"], 0.3)


if __name__ == "__main__":
    unittest.main()
