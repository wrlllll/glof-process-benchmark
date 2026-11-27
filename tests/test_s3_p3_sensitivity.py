from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.sensitivity import run_p3_sensitivity  # noqa: E402


class TestP3Sensitivity(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.temp_dir = tempfile.TemporaryDirectory()
        cls.rows, cls.summary = run_p3_sensitivity(
            project_root=PROJECT_ROOT,
            output_root=Path(cls.temp_dir.name),
        )

    @classmethod
    def tearDownClass(cls) -> None:
        cls.temp_dir.cleanup()

    def test_design_contains_nine_grid_runs_and_one_ablation(self) -> None:
        self.assertEqual(len(self.rows), 10)
        self.assertEqual(
            sum(row["variant_type"] == "coefficient_length_grid" for row in self.rows),
            9,
        )
        self.assertEqual(
            sum(row["variant_type"] == "component_ablation" for row in self.rows),
            1,
        )

    def test_all_directional_and_scaling_checks_pass(self) -> None:
        self.assertTrue(all(self.summary["checks"].values()))

    def test_envelope_ratio_matches_analytic_scaling(self) -> None:
        envelope = self.summary["envelope"]
        self.assertAlmostEqual(
            envelope["peak_ratio_max_to_min"],
            envelope["expected_linear_ratio_max_to_min"],
            places=6,
        )
        self.assertAlmostEqual(
            envelope["volume_ratio_max_to_min"],
            envelope["expected_linear_ratio_max_to_min"],
            places=6,
        )

    def test_coefficient_and_length_do_not_change_state_or_duration(self) -> None:
        grid = [
            row
            for row in self.rows
            if row["variant_type"] == "coefficient_length_grid"
        ]
        self.assertEqual(len({row["overtopping_state"] for row in grid}), 1)
        self.assertEqual(len({row["overtopping_duration_s"] for row in grid}), 1)


if __name__ == "__main__":
    unittest.main()

