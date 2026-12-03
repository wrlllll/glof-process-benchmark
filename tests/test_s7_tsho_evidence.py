from __future__ import annotations

import csv
import tempfile
import unittest
from pathlib import Path

from glof_pipeline.tsho_evidence import (
    TARGET_VARIABLE_IDS,
    assess_evidence_quality,
    export_tsho_evidence,
    load_process_dictionary,
    tsho_rolpa_process_evidence,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
VARIABLE_DICTIONARY_PATH = (
    PROJECT_ROOT / "artifacts" / "s1" / "process_variables_v0.1.csv"
)


class TestTshoRolpaEvidence(unittest.TestCase):
    def setUp(self) -> None:
        self.records = tsho_rolpa_process_evidence()
        self.dictionary = load_process_dictionary(VARIABLE_DICTIONARY_PATH)

    def test_target_variables_are_covered_and_dictionary_aligned(self) -> None:
        report = assess_evidence_quality(self.records, self.dictionary)
        self.assertTrue(report["all_structural_and_semantic_checks_passed"])
        self.assertEqual(report["covered_target_variable_count"], len(TARGET_VARIABLE_IDS))
        self.assertTrue(report["checks"]["normalized_units_match_dictionary"])
        self.assertTrue(report["checks"]["stage_matches_dictionary"])

    def test_historical_subjective_and_model_values_are_not_current_observations(self) -> None:
        self.assertTrue(all(record["current_observation_claim"] is False for record in self.records))
        density = next(
            record
            for record in self.records
            if record["variable_id"] == "dam_saturated_density"
        )
        self.assertEqual(density["evidence_status"], "gap")
        self.assertEqual(density["use_status"], "not_directly_usable")
        self.assertIn("subjective", density["evidence_type"])
        self.assertEqual(density["model_adopted_value"], 18.0)

    def test_non_equivalent_material_parameters_are_not_silently_converted(self) -> None:
        by_id = {record["record_id"]: record for record in self.records}
        uniformity = by_id["TR_DAM_UNIFORMITY_COEFFICIENT_GAP"]
        self.assertEqual(uniformity["evidence_status"], "gap")
        self.assertEqual(uniformity["unit_compatibility"], "incompatible")
        self.assertIn("not Cu=d60/d10", uniformity["derivation_method"])
        cohesion = by_id["TR_DAM_COHESION_2009_UNIT_ANOMALY"]
        self.assertEqual(cohesion["original_unit"], "kN/m3")
        self.assertEqual(cohesion["unit"], "Pa")
        self.assertEqual(cohesion["use_status"], "not_directly_usable")

    def test_two_dam_height_concepts_remain_separate(self) -> None:
        height_records = [
            record for record in self.records if record["variable_id"] == "dam_height"
        ]
        self.assertEqual(len(height_records), 2)
        self.assertEqual({record["value"] for record in height_records}, {20.0, 216.0})
        self.assertEqual(
            {record["quantity_qualifier"] for record in height_records},
            {
                "morphological_moraine_height",
                "nws_breach_effective_top_minus_bottom",
            },
        )

    def test_export_is_reproducible_and_csv_has_one_row_per_record(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            first = export_tsho_evidence(root, VARIABLE_DICTIONARY_PATH)
            snapshot = (root / "tsho_rolpa_process_evidence_v0.1.json").read_bytes()
            second = export_tsho_evidence(root, VARIABLE_DICTIONARY_PATH)
            self.assertEqual(
                snapshot,
                (root / "tsho_rolpa_process_evidence_v0.1.json").read_bytes(),
            )
            self.assertEqual(first, second)
            with (root / "tsho_rolpa_process_evidence_v0.1.csv").open(
                "r", encoding="utf-8-sig", newline=""
            ) as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), len(self.records))
            self.assertEqual(len({row["record_id"] for row in rows}), len(rows))

    def test_missing_current_inputs_keep_readiness_false(self) -> None:
        report = assess_evidence_quality(self.records, self.dictionary)
        self.assertFalse(report["ready_for_current_site_simulation"])
        self.assertIn("lake_surface_elevation", report["gap_variable_ids"])
        self.assertIn("source_volume", report["gap_variable_ids"])
        self.assertIn("dam_void_ratio", report["gap_variable_ids"])


if __name__ == "__main__":
    unittest.main()
