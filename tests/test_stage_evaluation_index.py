from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.stage_evaluation import build_stage_evaluation_index  # noqa: E402


VALIDATION_DIR = REPO_ROOT / "artifacts" / "validation"
INDEX_PATH = VALIDATION_DIR / "stage_evaluation_index_v0.1.json"


class TestStageEvaluationIndex(unittest.TestCase):
    def test_repository_index_matches_rebuilt_index(self) -> None:
        rebuilt = build_stage_evaluation_index(VALIDATION_DIR)
        stored = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
        self.assertEqual(stored, rebuilt)
        self.assertTrue(stored["all_quality_checks_passed"])

    def test_case_counts_and_numeric_gap_are_explicit(self) -> None:
        index = build_stage_evaluation_index(VALIDATION_DIR)
        self.assertEqual(index["total_case_count"], 355)
        self.assertEqual(index["numeric_scorable_case_count"], 351)
        self.assertEqual(index["qualitative_or_blocked_case_count"], 4)
        self.assertEqual(index["stage_summary"]["P4"]["coverage_fraction"], 0.0)

    def test_solver_gate_targets_p2_without_claiming_full_validation(self) -> None:
        index = build_stage_evaluation_index(VALIDATION_DIR)
        gate = index["solver_development_gate"]
        self.assertTrue(gate["benchmark_case_gate_passed"])
        self.assertTrue(gate["start_solver_development"])
        self.assertEqual(gate["first_solver_target_stage"], "P2")
        self.assertFalse(index["claim_boundary"]["end_to_end_p0_p4_validation_complete"])
        self.assertLess(
            index["stage_summary"]["P2"]["primary_metrics"]["mean_bias_m"],
            0,
        )


if __name__ == "__main__":
    unittest.main()
