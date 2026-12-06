from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import numpy as np

from glof_pipeline.shallow_water_2d import CartesianGrid2D, ShallowWater2DConfig
from glof_pipeline.spatiotemporal_field import (
    export_spatiotemporal_field_bundle,
    sample_output_states,
    verify_bundle_file_hashes,
)
from glof_pipeline.topographic_shallow_water_2d import (
    TopographicShallowWater2DSolver,
)


class TestSpatiotemporalFieldBundle(unittest.TestCase):
    def setUp(self) -> None:
        self.grid = CartesianGrid2D(nx=12, ny=8, dx_m=0.1, dy_m=0.1)
        x = self.grid.x_centers_m[None, :]
        y = self.grid.y_centers_m[:, None]
        self.bed = 0.03 * np.exp(-((x - 0.7) ** 2 + (y - 0.4) ** 2) / 0.08)
        self.solver = TopographicShallowWater2DSolver(
            self.grid,
            self.bed,
            ShallowWater2DConfig(
                cfl_target=0.3,
                boundary_x="periodic",
                boundary_y="periodic",
                spatial_order=2,
            ),
        )
        surface = 0.5 + 0.01 * np.exp(
            -((x - 0.25) ** 2 + (y - 0.25) ** 2) / 0.03
        )
        self.initial = self.solver.state_from_free_surface(surface)

    def test_samples_requested_times_and_exports_separated_packages(self) -> None:
        states, diagnostics = sample_output_states(
            self.solver, self.initial, [0.0, 0.05, 0.10]
        )
        self.assertEqual([state.time_s for state in states], [0.0, 0.05, 0.10])
        with tempfile.TemporaryDirectory() as directory:
            bundle = export_spatiotemporal_field_bundle(
                self.solver,
                states,
                Path(directory),
                bundle_id="tiny_case_v0_1",
                scenario_id="tiny_case",
                equilibrium_surface_m=0.5,
                arrival_threshold_m=0.001,
                diagnostics=diagnostics,
                code_revision="test",
            )
            self.assertTrue(verify_bundle_file_hashes(bundle.manifest_path))
            self.assertEqual(
                bundle.manifest["packages"]["context"]["visibility"],
                "public_input",
            )
            self.assertEqual(
                bundle.manifest["packages"]["targets"]["visibility"],
                "hidden_evaluation_default",
            )
            self.assertEqual(
                bundle.manifest["packages"]["trajectory"]["arrays"]["depth_m"][
                    "unit"
                ],
                "m",
            )
            self.assertEqual(
                bundle.manifest["packages"]["trajectory"]["arrays"]["depth_m"][
                    "dimensions"
                ],
                ["time", "y", "x"],
            )
            with np.load(bundle.trajectory_path) as trajectory:
                self.assertEqual(trajectory["depth_m"].shape, (3, 8, 12))
                np.testing.assert_allclose(trajectory["time_s"], [0.0, 0.05, 0.10])
            with np.load(bundle.targets_path) as targets:
                self.assertEqual(targets["arrival_time_s"].shape, (8, 12))
                self.assertTrue(
                    np.array_equal(
                        np.isfinite(targets["arrival_time_s"]),
                        targets["arrival_mask"].astype(bool),
                    )
                )

    def test_rejects_non_increasing_output_times(self) -> None:
        with self.assertRaises(ValueError):
            sample_output_states(self.solver, self.initial, [0.0, 0.1, 0.1])

    def test_rejects_initial_time_mismatch(self) -> None:
        with self.assertRaises(ValueError):
            sample_output_states(self.solver, self.initial, [0.01, 0.1])

    def test_rejects_invalid_arrival_threshold(self) -> None:
        states, _ = sample_output_states(self.solver, self.initial, [0.0, 0.05])
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                export_spatiotemporal_field_bundle(
                    self.solver,
                    states,
                    Path(directory),
                    bundle_id="tiny",
                    scenario_id="tiny",
                    equilibrium_surface_m=0.5,
                    arrival_threshold_m=0.0,
                )

    def test_file_hash_verification_detects_tampering(self) -> None:
        states, diagnostics = sample_output_states(
            self.solver, self.initial, [0.0, 0.05]
        )
        with tempfile.TemporaryDirectory() as directory:
            bundle = export_spatiotemporal_field_bundle(
                self.solver,
                states,
                Path(directory),
                bundle_id="tiny",
                scenario_id="tiny",
                equilibrium_surface_m=0.5,
                arrival_threshold_m=0.001,
                diagnostics=diagnostics,
            )
            with bundle.context_path.open("ab") as handle:
                handle.write(b"tampered")
            self.assertFalse(verify_bundle_file_hashes(bundle.manifest_path))


if __name__ == "__main__":
    unittest.main()
