from __future__ import annotations

import json
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SOLVER_DIR = REPO_ROOT / "artifacts" / "solver"


class TestTopographicSecondOrderArtifacts(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (
                SOLVER_DIR / "topographic_swe2d_second_order_sanity_v0.4.json"
            ).read_text(encoding="utf-8")
        )

    def test_all_quality_checks_pass(self) -> None:
        self.assertTrue(self.report["all_quality_checks_passed"])
        self.assertTrue(all(self.report["quality_checks"].values()))

    def test_second_order_is_well_balanced_and_conservative(self) -> None:
        self.assertLessEqual(
            self.report["lake_at_rest"]["maximum_free_surface_error_m"],
            1.0e-12,
        )
        self.assertLessEqual(
            abs(
                self.report["dynamic_comparison"][
                    "second_order_relative_mass_residual"
                ]
            ),
            1.0e-12,
        )

    def test_claim_boundary_remains_numerical(self) -> None:
        boundary = self.report["claim_boundary"]
        self.assertFalse(boundary["physical_experiment_validation"])
        self.assertFalse(boundary["real_bathymetry_used"])
        self.assertFalse(boundary["formal_spatial_order_measured"])

    def test_comparison_panel_exists(self) -> None:
        panel = REPO_ROOT / self.report["outputs"]["comparison_panel"]
        self.assertGreater(panel.stat().st_size, 100_000)


if __name__ == "__main__":
    unittest.main()
