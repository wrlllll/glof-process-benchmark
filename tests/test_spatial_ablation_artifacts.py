from __future__ import annotations

import json
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
BENCHMARK_ROOT = REPO_ROOT / "benchmark" / "spatial_v0.2"


class TestSpatialAblationArtifacts(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.results = json.loads(
            (BENCHMARK_ROOT / "ablation_results.json").read_text(encoding="utf-8")
        )

    def test_selection_policy_excludes_held_out_terrains(self) -> None:
        self.assertIn("leave-one-training-terrain-out", self.results["selection_policy"])

    def test_source_geometry_improves_global_arrival_and_peak(self) -> None:
        change = self.results["source_geometry_vs_global"]
        self.assertLess(change["far_field_peak_mae_change_fraction"], 0.0)
        self.assertLess(change["arrival_time_mae_change_fraction"], -0.4)
        self.assertGreater(change["transmission_macro_f1_change"], 0.2)

    def test_full_spatial_features_do_not_hide_regression_degradation(self) -> None:
        change = self.results["spatial_vs_global"]
        self.assertGreater(change["far_field_peak_mae_change_fraction"], 0.5)
        self.assertGreater(change["arrival_time_mae_change_fraction"], 0.0)

    def test_claim_boundary_is_transparent_baselines_only(self) -> None:
        boundary = self.results["claim_boundary"]
        self.assertTrue(boundary["transparent_baselines_only"])
        self.assertFalse(boundary["multimodal_model_evaluated"])
        self.assertFalse(boundary["causal_modality_importance_proven"])

    def test_ablation_panel_exists(self) -> None:
        self.assertGreater((BENCHMARK_ROOT / "ablation_overview.png").stat().st_size, 100_000)


if __name__ == "__main__":
    unittest.main()
