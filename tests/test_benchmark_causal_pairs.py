import unittest
import json
from pathlib import Path

import numpy as np

from glof_pipeline.benchmark_causal_pairs import (
    INTERVENTION_X_MIN_M,
    PREFIX_END_S,
    assess_pair_geometry,
    causal_pair_bed,
    compact_source_perturbation,
    conservative_contact_lower_bound_s,
    default_causal_pair_specs,
    group_pair_specs,
    pilot_grid,
    simulate_causal_pair_scenario,
    summarize_sensitivity_gates,
)


class BenchmarkCausalPairTests(unittest.TestCase):
    def setUp(self) -> None:
        self.specs = default_causal_pair_specs()
        self.grid = pilot_grid()
        self.x = self.grid.x_centers_m[None, :]
        self.y = self.grid.y_centers_m[:, None]

    def test_default_specs_form_four_strict_pairs(self) -> None:
        grouped = group_pair_specs(self.specs)
        self.assertEqual(len(self.specs), 8)
        self.assertEqual(len(grouped), 4)
        self.assertEqual(len({spec.scenario_id for spec in self.specs}), 8)
        for first, second in grouped.values():
            self.assertEqual(first.member_id, "A")
            self.assertEqual(second.member_id, "B")
            self.assertEqual(first.terrain_family_id, second.terrain_family_id)
            self.assertEqual(first.source_x_m, second.source_x_m)
            self.assertEqual(first.source_y_m, second.source_y_m)
            self.assertEqual(first.source_width_scale, second.source_width_scale)
            self.assertEqual(first.initial_amplitude_m, second.initial_amplitude_m)
            self.assertNotEqual(first.terrain_variant_id, second.terrain_variant_id)

    def test_pair_beds_are_identical_upstream_and_different_downstream(self) -> None:
        upstream = self.grid.x_centers_m < INTERVENTION_X_MIN_M
        downstream = ~upstream
        for first, second in group_pair_specs(self.specs).values():
            first_bed = causal_pair_bed(first, self.x, self.y)
            second_bed = causal_pair_bed(second, self.x, self.y)
            np.testing.assert_allclose(
                first_bed[:, upstream], second_bed[:, upstream], atol=1.0e-14
            )
            self.assertGreater(
                float(np.max(np.abs(first_bed[:, downstream] - second_bed[:, downstream]))),
                1.0e-3,
            )
            self.assertLess(float(np.max(first_bed)), 0.80)
            self.assertLess(float(np.max(second_bed)), 0.80)

    def test_compact_source_is_zero_in_intervention_region(self) -> None:
        downstream = self.grid.x_centers_m >= INTERVENTION_X_MIN_M
        for spec in self.specs:
            source = compact_source_perturbation(spec, self.x, self.y)
            self.assertGreater(float(np.max(source)), 0.0)
            self.assertEqual(float(np.max(np.abs(source[:, downstream]))), 0.0)

    def test_prefix_precedes_conservative_contact_bound(self) -> None:
        for spec in self.specs:
            self.assertGreater(conservative_contact_lower_bound_s(spec), PREFIX_END_S)

    def test_geometry_report_passes_all_pairs(self) -> None:
        report = assess_pair_geometry(self.specs)
        self.assertTrue(report["all_pairs_geometry_valid"])
        self.assertEqual(report["pair_count"], 4)
        self.assertEqual(report["scenario_count"], 8)
        self.assertTrue(
            all(item["prefix_margin_s"] > 0.0 for item in report["pairs"])
        )

    def test_pair_group_rejects_missing_member(self) -> None:
        with self.assertRaisesRegex(ValueError, "exactly two"):
            group_pair_specs(self.specs[:-1])

    def test_short_solver_run_is_finite_and_conservative(self) -> None:
        result = simulate_causal_pair_scenario(
            self.specs[0], output_times_s=np.asarray([0.0, 0.05, 0.10])
        )
        self.assertEqual(result.surface_elevation_m.shape, (3, 30, 60))
        self.assertTrue(np.all(np.isfinite(result.surface_elevation_m)))
        self.assertGreater(result.minimum_depth_m, 0.0)
        self.assertLessEqual(result.maximum_cfl_fraction, 0.35 + 1.0e-12)
        self.assertLessEqual(result.maximum_absolute_relative_volume_drift, 1.0e-10)

    def test_pilot_grid_accepts_frozen_sensitivity_resolutions(self) -> None:
        baseline = pilot_grid(0.10)
        refined = pilot_grid(0.075)
        self.assertEqual((baseline.ny, baseline.nx), (30, 60))
        self.assertEqual((refined.ny, refined.nx), (40, 80))
        with self.assertRaisesRegex(ValueError, "must divide"):
            pilot_grid(0.08)

    def test_frozen_r037_artifacts_preserve_iterations_and_gates(self) -> None:
        root = Path(__file__).resolve().parents[1] / "artifacts" / "benchmark"
        initial = json.loads(
            (root / "causal_pair_pde_smoke_initial_v0.1.json").read_text(
                encoding="utf-8"
            )
        )
        second = json.loads(
            (
                root
                / "causal_pair_sensitivity_downstream_contrast_v2.json"
            ).read_text(encoding="utf-8")
        )
        smoke = json.loads(
            (root / "causal_pair_pde_smoke_v0.1.json").read_text(
                encoding="utf-8"
            )
        )
        sensitivity = json.loads(
            (root / "causal_pair_sensitivity_v0.1.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertFalse(initial["smoke_gate_pass"])
        self.assertFalse(second["g1_final_pass"])
        self.assertEqual(smoke["design_iteration"], "downstream_blocking_v3")
        self.assertTrue(smoke["smoke_gate_pass"])
        self.assertEqual(smoke["meaningful_pair_count"], 4)
        self.assertFalse(sensitivity["g1_final_pass"])
        self.assertFalse(sensitivity["sensitivity_gate_pass"])
        self.assertTrue(sensitivity["categorical_pilot_pass"])
        self.assertEqual(sensitivity["continuous_robust_pair_count"], 0)
        self.assertEqual(sensitivity["robust_pair_count"], 3)
        self.assertTrue(
            all(
                not row["five_times_sensitivity_pass"]
                for row in sensitivity["pairs"]
            )
        )

    def test_categorical_fallback_cannot_pass_original_continuous_gate(self) -> None:
        rows = [
            {"five_times_sensitivity_pass": False,
             "stable_arrival_state_contrast_pass": True}
            for _ in range(4)
        ]
        summary = summarize_sensitivity_gates(rows, baseline_smoke_gate_pass=True)
        self.assertFalse(summary["g1_final_pass"])
        self.assertTrue(summary["categorical_pilot_pass"])
        self.assertIsNone(summary["g2_final_pass"])
        with self.assertRaises(ValueError):
            summarize_sensitivity_gates([], baseline_smoke_gate_pass=True)

    def test_smoke_failure_blocks_both_gate_interpretations(self) -> None:
        rows = [{"five_times_sensitivity_pass": True,
                 "stable_arrival_state_contrast_pass": True}]
        summary = summarize_sensitivity_gates(rows, baseline_smoke_gate_pass=False)
        self.assertFalse(summary["g1_final_pass"])
        self.assertFalse(summary["categorical_pilot_pass"])


if __name__ == "__main__":
    unittest.main()
