from __future__ import annotations

import json
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
REPORT_PATH = (
    REPO_ROOT / "artifacts" / "solver" / "bullard_swe2d_locked_all41_v0.2.json"
)


class TestLockedSolverEvaluation(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))

    def test_solver_was_frozen_at_r025_commit(self) -> None:
        self.assertEqual(
            self.report["freeze"]["solver_commit"],
            "a16afe68758a29186d4ea4d82669d1b4bedcded5",
        )
        self.assertFalse(self.report["freeze"]["modification_after_freeze"])

    def test_all_runs_and_targets_are_present(self) -> None:
        self.assertEqual(self.report["coverage"]["run_count"], 41)
        self.assertEqual(self.report["coverage"]["target_count"], 246)
        self.assertEqual(len(self.report["runs"]), 41)
        self.assertEqual(
            sum(len(run["predictions"]) for run in self.report["runs"]), 246
        )

    def test_all_quality_checks_pass(self) -> None:
        self.assertTrue(self.report["all_quality_checks_passed"])
        self.assertTrue(all(self.report["quality_checks"].values()))

    def test_locked_solver_improves_over_radial_on_known_dataset(self) -> None:
        solver = self.report["metrics"]["swe2d_all_targets"]
        radial = self.report["metrics"]["radial_v0_1_all_same_targets"]
        self.assertLess(solver["mape"], radial["mape"])
        self.assertGreater(solver["r2"], radial["r2"])
        self.assertGreater(solver["within_30_percent_fraction"], 0.60)

    def test_claim_boundary_rejects_independent_validation(self) -> None:
        boundary = self.report["claim_boundary"]
        self.assertFalse(boundary["fully_independent_external_validation"])
        self.assertFalse(boundary["natural_lake_validation"])
        self.assertTrue(boundary["post_freeze_execution"])


if __name__ == "__main__":
    unittest.main()
