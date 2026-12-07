from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np


REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.serialization import write_json  # noqa: E402
from glof_pipeline.spatial_ablation import (  # noqa: E402
    fit_ridge,
    predict_ridge,
    select_grouped_ridge,
)
from glof_pipeline.spatial_benchmark import sha256_file  # noqa: E402
from glof_pipeline.spatial_benchmark_v0_2 import (  # noqa: E402
    SPATIAL_V02_BENCHMARK_ID,
    SPATIAL_V02_TASK_IDS,
    score_v02_predictions,
    simulate_v02_scenario,
    v02_public_input_arrays,
    v02_targets,
    validate_v02_targets,
)
from glof_pipeline.spatial_raster_ablation import (  # noqa: E402
    EXPANDED_TRAINING_TERRAINS,
    RASTER_VARIANTS,
    expanded_training_specs,
    extract_masked_raster_features,
)


BENCHMARK_ROOT = REPO_ROOT / "benchmark" / "spatial_v0.2"
EXPANSION_ROOT = BENCHMARK_ROOT / "training_expansion"
EXPANSION_INPUTS = EXPANSION_ROOT / "inputs"
EXPANSION_CATALOG = EXPANSION_ROOT / "scenario_catalog.json"
EXPANSION_QUALITY = EXPANSION_ROOT / "quality_report.json"
RESULT_PATH = BENCHMARK_ROOT / "raster_ablation_results.json"
PANEL_PATH = BENCHMARK_ROOT / "raster_ablation_overview.png"


def _write_npz(path: Path, arrays: dict[str, np.ndarray]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("wb") as handle:
        np.savez_compressed(handle, **arrays)
    temporary.replace(path)


def _build_expansion() -> list[dict[str, Any]]:
    catalog: list[dict[str, Any]] = []
    for spec in expanded_training_specs():
        result = simulate_v02_scenario(spec)
        arrays = v02_public_input_arrays(result)
        path = EXPANSION_INPUTS / f"{spec.scenario_id}.npz"
        _write_npz(path, arrays)
        catalog.append(
            {
                "scenario_id": spec.scenario_id,
                "terrain_family_id": spec.terrain_family_id,
                "split": "train",
                "source_x_m": spec.source_x_m,
                "source_y_m": spec.source_y_m,
                "source_width_scale": spec.source_width_scale,
                "initial_amplitude_m": spec.initial_amplitude_m,
                "solver_id": result.solver_id,
                "array_uri": path.relative_to(REPO_ROOT).as_posix(),
                "input_sha256": sha256_file(path),
                "prefix_frame_count": int(arrays["prefix_time_s"].size),
                "maximum_cfl_fraction": result.maximum_cfl_fraction,
                "maximum_absolute_relative_volume_drift": (
                    result.maximum_absolute_relative_volume_drift
                ),
                "targets": v02_targets(result),
                "truth_role": "model_generated_not_observation",
            }
        )
    validate_v02_targets([record["targets"] for record in catalog])
    labels = sorted({record["targets"]["transmission_band"] for record in catalog})
    checks = {
        "scenario_count_32": len(catalog) == 32,
        "terrain_count_4": len({row["terrain_family_id"] for row in catalog}) == 4,
        "training_only": {row["split"] for row in catalog} == {"train"},
        "unique_scenario_ids": len({row["scenario_id"] for row in catalog}) == 32,
        "both_labels_present": labels == ["high", "low"],
        "prefix_frame_count_9": all(row["prefix_frame_count"] == 9 for row in catalog),
        "cfl_within_target": all(row["maximum_cfl_fraction"] <= 0.3500001 for row in catalog),
        "volume_drift_below_1e_12": all(
            row["maximum_absolute_relative_volume_drift"] < 1.0e-12 for row in catalog
        ),
    }
    if not all(checks.values()):
        raise RuntimeError(f"Training expansion quality checks failed: {checks}")
    write_json(EXPANSION_CATALOG, catalog)
    write_json(
        EXPANSION_QUALITY,
        {
            "audit_id": "SPATIAL_V02_TRAINING_TERRAIN_EXPANSION_V0_1",
            "terrain_families": list(EXPANDED_TRAINING_TERRAINS),
            "scenario_count": len(catalog),
            "transmission_labels": labels,
            "checks": checks,
            "truth_role": "model_generated_not_observation",
        },
    )
    return catalog


def _load_or_build_expansion() -> list[dict[str, Any]]:
    if not EXPANSION_CATALOG.exists():
        return _build_expansion()
    catalog = json.loads(EXPANSION_CATALOG.read_text(encoding="utf-8"))
    expected = {spec.scenario_id for spec in expanded_training_specs()}
    if {record["scenario_id"] for record in catalog} != expected:
        return _build_expansion()
    for record in catalog:
        path = REPO_ROOT / record["array_uri"]
        if not path.exists() or sha256_file(path) != record["input_sha256"]:
            return _build_expansion()
    return catalog


def _load_arrays(record: dict[str, Any]) -> dict[str, np.ndarray]:
    with np.load(REPO_ROOT / record["array_uri"]) as source:
        return {name: source[name] for name in source.files}


def _target_value(record: dict[str, Any], task_id: str) -> float:
    if task_id == SPATIAL_V02_TASK_IDS[0]:
        return float(record["targets"]["far_field_peak_surface_anomaly_m"])
    if task_id == SPATIAL_V02_TASK_IDS[1]:
        return float(record["targets"]["far_field_arrival_time_s"])
    return 1.0 if record["targets"]["transmission_band"] == "high" else 0.0


def _references(records: list[dict[str, Any]], task_id: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for record in records:
        target: dict[str, Any]
        if task_id == SPATIAL_V02_TASK_IDS[2]:
            target = {"label": record["targets"]["transmission_band"]}
        else:
            target = {"value": _target_value(record, task_id)}
        rows.append(
            {
                "sample_id": f"{task_id}::{record['scenario_id']}",
                "task_id": task_id,
                "target": target,
            }
        )
    return rows


def _predictions(
    references: list[dict[str, Any]], values: np.ndarray, task_id: str
) -> list[dict[str, Any]]:
    rows = []
    for reference, value in zip(references, values, strict=True):
        prediction: Any
        if task_id == SPATIAL_V02_TASK_IDS[2]:
            prediction = "high" if value >= 0.5 else "low"
        else:
            prediction = max(0.0, float(value))
        rows.append({"sample_id": reference["sample_id"], "prediction": prediction})
    return rows


def _render_panel(results: dict[str, Any]) -> None:
    names = list(RASTER_VARIANTS)
    colors = ["#4c78a8", "#f58518", "#9ca3af", "#72b7b2"]
    fig, axes = plt.subplots(1, 3, figsize=(12.2, 3.9), constrained_layout=True)
    specifications = (
        (SPATIAL_V02_TASK_IDS[0], "mae", "Far-field peak MAE (m)", False),
        (SPATIAL_V02_TASK_IDS[1], "mae", "Arrival-time MAE (s)", False),
        (SPATIAL_V02_TASK_IDS[2], "macro_f1", "Transmission Macro-F1", True),
    )
    display = ["Full", "No bathy", "No dynamics", "Last frame"]
    for axis, (task_id, metric, title, higher_is_better) in zip(
        axes, specifications, strict=True
    ):
        values = [
            results["ablations"][name]["tasks"][task_id]["splits"]["test"][metric]
            for name in names
        ]
        bars = axis.bar(display, values, color=colors)
        axis.set_title(title)
        axis.tick_params(axis="x", rotation=24)
        if higher_is_better:
            axis.set_ylim(0.0, 1.05)
        for bar, value in zip(bars, values, strict=True):
            axis.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height(),
                f"{value:.3g}",
                ha="center",
                va="bottom",
                fontsize=9,
            )
    fig.suptitle("Spatial v0.2 raw-raster masking — held-out TERRAIN_D")
    fig.savefig(PANEL_PATH, dpi=180, metadata={"Software": "glof-process-benchmark"})
    plt.close(fig)


def main() -> int:
    base_catalog = json.loads(
        (BENCHMARK_ROOT / "scenario_catalog.json").read_text(encoding="utf-8")
    )
    expansion = _load_or_build_expansion()
    base_train = [record for record in base_catalog if record["split"] == "train"]
    train_records = base_train + expansion
    evaluation_records = {
        "validation": [record for record in base_catalog if record["split"] == "validation"],
        "test": [record for record in base_catalog if record["split"] == "test"],
    }
    train_groups = np.asarray([record["terrain_family_id"] for record in train_records])
    train_terrains = sorted(set(train_groups.tolist()))
    held_out_terrains = sorted(
        {row["terrain_family_id"] for records in evaluation_records.values() for row in records}
    )
    if set(train_terrains) & set(held_out_terrains):
        raise RuntimeError("Training and held-out terrain families overlap.")

    results: dict[str, Any] = {
        "benchmark_id": SPATIAL_V02_BENCHMARK_ID,
        "audit_id": "SPATIAL_V02_RAW_RASTER_MASKING_V0_1",
        "training_scenarios": len(train_records),
        "training_terrain_families": train_terrains,
        "validation_terrain_families": ["TERRAIN_C"],
        "test_terrain_families": ["TERRAIN_D"],
        "raster_contract": {
            "pooled_shape_yx": [3, 6],
            "channel_count": 6,
            "feature_count": 108,
            "channels": [
                "bed_elevation",
                "surface_anomaly_t0.0",
                "surface_anomaly_t0.2",
                "surface_anomaly_t0.4",
                "speed_t0.2",
                "speed_t0.4",
            ],
        },
        "selection_policy": (
            "regularization selected only by leave-one-training-terrain-out validation"
        ),
        "ablations": {},
        "claim_boundary": {
            "transparent_linear_array_baseline_only": True,
            "png_pixels_evaluated": False,
            "multimodal_model_evaluated": False,
            "natural_event_truth": False,
        },
    }

    cached_arrays = {
        record["scenario_id"]: _load_arrays(record)
        for record in train_records
        + evaluation_records["validation"]
        + evaluation_records["test"]
    }
    for variant in RASTER_VARIANTS:
        train_features = np.stack(
            [
                extract_masked_raster_features(cached_arrays[row["scenario_id"]], variant)
                for row in train_records
            ]
        )
        variant_output: dict[str, Any] = {
            "feature_count": int(train_features.shape[1]),
            "nonconstant_feature_count": int(
                np.sum(np.std(train_features, axis=0) > 1.0e-12)
            ),
            "tasks": {},
        }
        for task_id in SPATIAL_V02_TASK_IDS:
            target = np.asarray([_target_value(row, task_id) for row in train_records])
            task_kind = (
                "classification" if task_id == SPATIAL_V02_TASK_IDS[2] else "regression"
            )
            regularization, trials = select_grouped_ridge(
                train_features,
                target,
                train_groups,
                task_kind=task_kind,
                regularizations=(0.01, 0.1, 1.0, 10.0, 100.0, 1000.0),
            )
            fit = fit_ridge(train_features, target, regularization)
            task_output: dict[str, Any] = {
                "selected_regularization": regularization,
                "group_selection_trials": trials,
                "splits": {},
            }
            for split, records in {
                "expanded_train": train_records,
                **evaluation_records,
            }.items():
                features = np.stack(
                    [
                        extract_masked_raster_features(
                            cached_arrays[row["scenario_id"]], variant
                        )
                        for row in records
                    ]
                )
                values = predict_ridge(fit, features)
                references = _references(records, task_id)
                task_output["splits"][split] = score_v02_predictions(
                    references, _predictions(references, values, task_id)
                )
            variant_output["tasks"][task_id] = task_output
        results["ablations"][variant] = variant_output

    results["test_summary"] = {
        name: {
            "far_field_peak_mae_m": output["tasks"][SPATIAL_V02_TASK_IDS[0]]["splits"][
                "test"
            ]["mae"],
            "arrival_time_mae_s": output["tasks"][SPATIAL_V02_TASK_IDS[1]]["splits"][
                "test"
            ]["mae"],
            "transmission_macro_f1": output["tasks"][SPATIAL_V02_TASK_IDS[2]]["splits"][
                "test"
            ]["macro_f1"],
        }
        for name, output in results["ablations"].items()
    }
    full = results["test_summary"]["full_raster"]
    results["masked_vs_full"] = {
        name: {
            "far_field_peak_mae_change_fraction": (
                metrics["far_field_peak_mae_m"] / full["far_field_peak_mae_m"] - 1.0
            ),
            "arrival_time_mae_change_fraction": (
                metrics["arrival_time_mae_s"] / full["arrival_time_mae_s"] - 1.0
            ),
            "transmission_macro_f1_change": (
                metrics["transmission_macro_f1"] - full["transmission_macro_f1"]
            ),
        }
        for name, metrics in results["test_summary"].items()
        if name != "full_raster"
    }
    write_json(RESULT_PATH, results)
    _render_panel(results)
    print(json.dumps(results["test_summary"], ensure_ascii=False, indent=2))
    print(json.dumps(results["masked_vs_full"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
