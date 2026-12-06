from __future__ import annotations

import json
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SOLVER_DIR = REPO_ROOT / "artifacts" / "solver"


class TestTopographicSolverArtifacts(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (SOLVER_DIR / "topographic_swe2d_sanity_v0.3.json").read_text(
                encoding="utf-8"
            )
        )

    def test_all_quality_checks_pass(self) -> None:
        self.assertTrue(self.report["all_quality_checks_passed"])
        self.assertTrue(all(self.report["quality_checks"].values()))

    def test_viewer_and_panel_exist(self) -> None:
        panel = REPO_ROOT / self.report["outputs"]["static_panel"]
        viewer = REPO_ROOT / self.report["outputs"]["interactive_viewer"]
        self.assertGreater(panel.stat().st_size, 100_000)
        self.assertGreater(viewer.stat().st_size, 100_000)

    def test_viewer_declares_real_solver_grid_and_claim_boundary(self) -> None:
        viewer = (
            SOLVER_DIR / "topographic_swe2d_viewer_v0.3.html"
        ).read_text(encoding="utf-8")
        self.assertIn("真实求解网格", viewer)
        self.assertIn("不是自然湖泊验证", viewer)
        self.assertFalse(self.report["claim_boundary"]["real_bathymetry_used"])
        self.assertFalse(self.report["claim_boundary"]["dry_bed_supported"])


if __name__ == "__main__":
    unittest.main()
