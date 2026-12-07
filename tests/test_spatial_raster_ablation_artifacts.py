from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np


REPO_ROOT = Path(__file__).resolve().parents[1]
BENCHMARK_ROOT = REPO_ROOT / "benchmark" / "spatial_v0.2"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def test_training_expansion_artifacts_are_complete_and_hashed() -> None:
    root = BENCHMARK_ROOT / "training_expansion"
    catalog = json.loads((root / "scenario_catalog.json").read_text(encoding="utf-8"))
    quality = json.loads((root / "quality_report.json").read_text(encoding="utf-8"))
    assert len(catalog) == 32
    assert {row["terrain_family_id"] for row in catalog} == {
        "TERRAIN_E",
        "TERRAIN_F",
        "TERRAIN_G",
        "TERRAIN_H",
    }
    assert {row["split"] for row in catalog} == {"train"}
    assert all(quality["checks"].values())
    for row in catalog:
        path = REPO_ROOT / row["array_uri"]
        assert path.exists()
        assert _sha256(path) == row["input_sha256"]
        with np.load(path) as arrays:
            assert set(arrays.files) == {
                "bed_elevation_m",
                "prefix_speed_m_s",
                "prefix_surface_anomaly_m",
                "prefix_time_s",
                "x_center_m",
                "y_center_m",
            }


def test_raster_ablation_freezes_groups_results_and_claim_boundary() -> None:
    results = json.loads(
        (BENCHMARK_ROOT / "raster_ablation_results.json").read_text(encoding="utf-8")
    )
    assert results["training_scenarios"] == 48
    assert results["training_terrain_families"] == [
        "TERRAIN_A",
        "TERRAIN_B",
        "TERRAIN_E",
        "TERRAIN_F",
        "TERRAIN_G",
        "TERRAIN_H",
    ]
    assert results["validation_terrain_families"] == ["TERRAIN_C"]
    assert results["test_terrain_families"] == ["TERRAIN_D"]
    assert set(results["ablations"]) == {
        "full_raster",
        "no_bathymetry",
        "no_dynamics",
        "last_frame_only",
    }
    summary = results["test_summary"]
    assert summary["no_dynamics"]["far_field_peak_mae_m"] > (
        5.0 * summary["full_raster"]["far_field_peak_mae_m"]
    )
    assert summary["no_dynamics"]["transmission_macro_f1"] < 0.5
    assert abs(
        summary["no_bathymetry"]["transmission_macro_f1"]
        - summary["full_raster"]["transmission_macro_f1"]
    ) < 1.0e-12
    assert results["claim_boundary"] == {
        "multimodal_model_evaluated": False,
        "natural_event_truth": False,
        "png_pixels_evaluated": False,
        "transparent_linear_array_baseline_only": True,
    }


def test_raster_ablation_report_and_panel_exist() -> None:
    report = (BENCHMARK_ROOT / "RASTER_ABLATION.md").read_text(encoding="utf-8")
    assert "bathymetry" in report
    assert "不能" in report
    assert (BENCHMARK_ROOT / "raster_ablation_overview.png").stat().st_size > 100_000
