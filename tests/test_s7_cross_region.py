from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from glof_pipeline.cross_region import (
    assess_cross_region_readiness,
    cross_region_intake_schema,
    export_cross_region_intake,
    rank_candidates,
    tsho_rolpa_intake,
    tsho_rolpa_source_manifest,
)


class TestCrossRegionIntake(unittest.TestCase):
    def test_tsho_rolpa_is_selected_by_frozen_evidence_ranking(self) -> None:
        ranked = rank_candidates()
        self.assertEqual(ranked[0]["candidate_id"], "TSHO_ROLPA_NPL")
        self.assertEqual([item["rank"] for item in ranked], [1, 2, 3])
        self.assertGreater(ranked[0]["weighted_score"], ranked[1]["weighted_score"])

    def test_intake_schema_and_readiness_are_explicit(self) -> None:
        intake = tsho_rolpa_intake()
        report = assess_cross_region_readiness(intake)
        self.assertTrue(report["checks"]["schema_valid"])
        self.assertTrue(report["all_intake_checks_passed"])
        self.assertEqual(report["ready_requirement_count"], 3)
        self.assertEqual(report["applicable_requirement_count"], 9)
        self.assertIn("vertical_datum", report["blocking_or_partial_fields"])
        self.assertEqual(
            intake["benchmark_role"],
            "held_out_test_only",
        )

    def test_invalid_intake_is_rejected(self) -> None:
        intake = tsho_rolpa_intake()
        intake["site_id"] = "not a valid id"
        report = assess_cross_region_readiness(intake)
        self.assertFalse(report["checks"]["schema_valid"])
        self.assertTrue(report["schema_errors"])
        self.assertIn("$schema", cross_region_intake_schema())

    def test_default_download_set_excludes_multi_gigabyte_assets(self) -> None:
        manifest = tsho_rolpa_source_manifest()
        default_assets = [
            item for item in manifest["files"] if item["download_default"]
        ]
        self.assertEqual(len(default_assets), 3)
        self.assertTrue(all(item["size_class"] == "small" for item in default_assets))
        self.assertTrue(all(item["sha256"] for item in default_assets))
        self.assertLess(
            sum(item["expected_bytes"] for item in default_assets),
            10_000_000,
        )
        self.assertTrue(
            any(item["expected_bytes"] > 5_000_000_000 for item in manifest["files"] if "expected_bytes" in item)
        )

    def test_export_is_reproducible_and_complete(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            first = export_cross_region_intake(root)
            snapshot = (root / "candidate_comparison_v0.1.json").read_bytes()
            second = export_cross_region_intake(root)
            self.assertEqual(
                snapshot,
                (root / "candidate_comparison_v0.1.json").read_bytes(),
            )
            self.assertEqual(first, second)
            self.assertEqual(len(list(root.glob("*.json"))), 6)


if __name__ == "__main__":
    unittest.main()
