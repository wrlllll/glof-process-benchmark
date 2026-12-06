from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np


REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.serialization import write_json  # noqa: E402
from glof_pipeline.spatial_benchmark import sha256_file  # noqa: E402
from glof_pipeline.spatial_benchmark_v0_2 import (  # noqa: E402
    FAR_FIELD_X_MIN_M,
    SPATIAL_V02_BENCHMARK_ID,
    SPATIAL_V02_TASK_IDS,
    V02_PREFIX_END_S,
    default_v02_specs,
    score_v02_predictions,
    simulate_v02_scenario,
    v02_public_input_arrays,
    v02_targets,
    v02_task_definitions,
    validate_v02_targets,
)


OUTPUT_ROOT = REPO_ROOT / "benchmark" / "spatial_v0.2"
INPUT_DIR = OUTPUT_ROOT / "inputs"
CARD_DIR = OUTPUT_ROOT / "assets" / "input_cards"
DATA_DIR = OUTPUT_ROOT / "data"


def _write_npz(path: Path, arrays: dict[str, np.ndarray]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("wb") as handle:
        np.savez_compressed(handle, **arrays)
    temporary.replace(path)


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows),
        encoding="utf-8",
    )


def _render_card(path: Path, arrays: dict[str, np.ndarray], scenario_id: str) -> None:
    times = arrays["prefix_time_s"]
    anomaly = arrays["prefix_surface_anomaly_m"]
    indices = [int(np.argmin(np.abs(times - value))) for value in (0.0, 0.20, 0.40)]
    scale = float(np.max(np.abs(anomaly)))
    extent = [0.0, 6.0, 0.0, 3.0]
    fig, axes = plt.subplots(2, 2, figsize=(8.5, 6.3), constrained_layout=True)
    bed_image = axes[0, 0].imshow(
        arrays["bed_elevation_m"],
        origin="lower",
        extent=extent,
        cmap="terrain",
        aspect="auto",
    )
    axes[0, 0].axvline(FAR_FIELD_X_MIN_M, color="cyan", linestyle="--", linewidth=1.5)
    axes[0, 0].set_title("Bathymetry + far-field boundary")
    fig.colorbar(bed_image, ax=axes[0, 0], label="bed elevation (m)")
    last_image = None
    for ax, index in zip(axes.flat[1:], indices, strict=True):
        last_image = ax.imshow(
            anomaly[index],
            origin="lower",
            extent=extent,
            cmap="RdBu_r",
            vmin=-scale,
            vmax=scale,
            aspect="auto",
        )
        ax.axvline(FAR_FIELD_X_MIN_M, color="black", linestyle="--", linewidth=1.0)
        ax.set_title(f"Observed prefix t={times[index]:.2f}s")
    for ax in axes.flat:
        ax.set_xlabel("x (m)")
        ax.set_ylabel("y (m)")
    if last_image is not None:
        fig.colorbar(last_image, ax=axes.flat[1:].tolist(), label="surface anomaly (m)")
    fig.suptitle(f"{scenario_id} — future far-field response hidden", fontsize=13)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=145, metadata={"Software": "glof-process-benchmark"})
    plt.close(fig)


def _build_rows(catalog: list[dict[str, Any]]) -> dict[str, dict[str, list[dict[str, Any]]]]:
    rows = {
        task: {split: [] for split in ("train", "validation", "test")}
        for task in SPATIAL_V02_TASK_IDS
    }
    for record in catalog:
        common = {
            "split": record["split"],
            "group_id": record["terrain_family_id"],
            "modalities": {
                "structured": {
                    "grid_shape_yx": [30, 60],
                    "prefix_end_s": V02_PREFIX_END_S,
                    "far_field_x_min_m": FAR_FIELD_X_MIN_M,
                },
                "text": (
                    "Use the synthetic bathymetry and 0.00–0.40 s prefix fields to "
                    "predict the requested response in x>=5.20 m. Future states are hidden."
                ),
                "array_uri": record["array_uri"],
                "image_uri": record["image_uri"],
            },
            "provenance": {
                "scenario_id": record["scenario_id"],
                "terrain_family_id": record["terrain_family_id"],
                "solver_id": record["solver_id"],
                "input_sha256": record["input_sha256"],
                "truth_role": "model_generated_not_observation",
            },
        }
        targets = record["targets"]
        definitions = (
            (
                SPATIAL_V02_TASK_IDS[0],
                {"value": targets["far_field_peak_surface_anomaly_m"], "unit": "m"},
            ),
            (
                SPATIAL_V02_TASK_IDS[1],
                {"value": targets["far_field_arrival_time_s"], "unit": "s"},
            ),
            (
                SPATIAL_V02_TASK_IDS[2],
                {"label": targets["transmission_band"]},
            ),
        )
        for task_id, target in definitions:
            rows[task_id][record["split"]].append(
                {
                    **common,
                    "sample_id": f"{task_id}::{record['scenario_id']}",
                    "task_id": task_id,
                    "target": target,
                }
            )
    return rows


def _global_prefix_features(record: dict[str, Any]) -> np.ndarray:
    with np.load(REPO_ROOT / record["array_uri"]) as arrays:
        return np.asarray(
            [
                1.0,
                float(np.max(np.abs(arrays["prefix_surface_anomaly_m"]))),
                float(np.max(arrays["prefix_speed_m_s"])),
            ]
        )


def _baseline(
    catalog: list[dict[str, Any]],
    rows: dict[str, dict[str, list[dict[str, Any]]]],
) -> dict[str, Any]:
    by_id = {record["scenario_id"]: record for record in catalog}
    train = [record for record in catalog if record["split"] == "train"]
    design = np.stack([_global_prefix_features(record) for record in train])
    output: dict[str, Any] = {
        "benchmark_id": SPATIAL_V02_BENCHMARK_ID,
        "baseline": "bathymetry_agnostic_global_prefix_summary",
        "features": ["intercept", "prefix_max_abs_surface_anomaly", "prefix_max_speed"],
        "tasks": {},
    }
    for task_id, target_name in (
        (SPATIAL_V02_TASK_IDS[0], "far_field_peak_surface_anomaly_m"),
        (SPATIAL_V02_TASK_IDS[1], "far_field_arrival_time_s"),
    ):
        truth = np.asarray([record["targets"][target_name] for record in train])
        coefficients, *_ = np.linalg.lstsq(design, truth, rcond=None)
        task_output = {"coefficients": coefficients.tolist(), "splits": {}}
        for split in ("train", "validation", "test"):
            predictions = []
            for reference in rows[task_id][split]:
                record = by_id[reference["provenance"]["scenario_id"]]
                prediction = float(_global_prefix_features(record) @ coefficients)
                predictions.append(
                    {"sample_id": reference["sample_id"], "prediction": max(0.0, prediction)}
                )
            task_output["splits"][split] = score_v02_predictions(
                rows[task_id][split], predictions
            )
        output["tasks"][task_id] = task_output

    train_features = {
        record["scenario_id"]: _global_prefix_features(record)[2] for record in train
    }
    candidates = sorted(set(train_features.values()))
    thresholds = [(a + b) / 2 for a, b in zip(candidates[:-1], candidates[1:])]
    best_threshold = thresholds[0]
    best_accuracy = -1.0
    for threshold in thresholds:
        correct = sum(
            (
                "high" if train_features[record["scenario_id"]] >= threshold else "low"
            )
            == record["targets"]["transmission_band"]
            for record in train
        )
        accuracy = correct / len(train)
        if accuracy > best_accuracy:
            best_accuracy = accuracy
            best_threshold = threshold
    classification = {
        "prefix_max_speed_threshold_m_s": best_threshold,
        "train_selection_accuracy": best_accuracy,
        "splits": {},
    }
    for split in ("train", "validation", "test"):
        predictions = []
        for reference in rows[SPATIAL_V02_TASK_IDS[2]][split]:
            record = by_id[reference["provenance"]["scenario_id"]]
            value = _global_prefix_features(record)[2]
            predictions.append(
                {
                    "sample_id": reference["sample_id"],
                    "prediction": "high" if value >= best_threshold else "low",
                }
            )
        classification["splits"][split] = score_v02_predictions(
            rows[SPATIAL_V02_TASK_IDS[2]][split], predictions
        )
    output["tasks"][SPATIAL_V02_TASK_IDS[2]] = classification
    return output


def main() -> int:
    catalog: list[dict[str, Any]] = []
    for spec in default_v02_specs():
        result = simulate_v02_scenario(spec)
        arrays = v02_public_input_arrays(result)
        input_path = INPUT_DIR / f"{spec.scenario_id}.npz"
        image_path = CARD_DIR / f"{spec.scenario_id}.png"
        _write_npz(input_path, arrays)
        _render_card(image_path, arrays, spec.scenario_id)
        catalog.append(
            {
                "scenario_id": spec.scenario_id,
                "terrain_family_id": spec.terrain_family_id,
                "split": spec.split,
                "source_x_m": spec.source_x_m,
                "source_y_m": spec.source_y_m,
                "source_width_scale": spec.source_width_scale,
                "initial_amplitude_m": spec.initial_amplitude_m,
                "solver_id": result.solver_id,
                "boundary_x": "reflective",
                "boundary_y": "reflective",
                "array_uri": str(input_path.relative_to(REPO_ROOT)).replace("\\", "/"),
                "image_uri": str(image_path.relative_to(REPO_ROOT)).replace("\\", "/"),
                "input_sha256": sha256_file(input_path),
                "image_sha256": sha256_file(image_path),
                "prefix_frame_count": int(np.sum(result.time_s <= V02_PREFIX_END_S + 1e-12)),
                "full_frame_count": int(result.time_s.size),
                "maximum_cfl_fraction": result.maximum_cfl_fraction,
                "maximum_absolute_relative_volume_drift": result.maximum_absolute_relative_volume_drift,
                "targets": v02_targets(result),
                "truth_role": "model_generated_not_observation",
            }
        )
    validate_v02_targets([record["targets"] for record in catalog])
    rows = _build_rows(catalog)
    for task_id, split_rows in rows.items():
        for split, values in split_rows.items():
            _write_jsonl(DATA_DIR / task_id / f"{split}.jsonl", values)
    write_json(OUTPUT_ROOT / "task_definitions.json", v02_task_definitions())
    write_json(OUTPUT_ROOT / "scenario_catalog.json", catalog)
    write_json(OUTPUT_ROOT / "baseline_results.json", _baseline(catalog, rows))

    terrain_splits: dict[str, set[str]] = defaultdict(set)
    for record in catalog:
        terrain_splits[record["terrain_family_id"]].add(record["split"])
    split_terrains = {
        split: {record["terrain_family_id"] for record in catalog if record["split"] == split}
        for split in ("train", "validation", "test")
    }
    labels = {
        split: dict(
            Counter(
                record["targets"]["transmission_band"]
                for record in catalog
                if record["split"] == split
            )
        )
        for split in ("train", "validation", "test")
    }
    paired_by_design: dict[tuple[float, float, float, float], list[dict[str, Any]]] = defaultdict(list)
    for record in catalog:
        key = (
            record["source_x_m"],
            record["source_y_m"],
            record["source_width_scale"],
            record["initial_amplitude_m"],
        )
        paired_by_design[key].append(record)
    terrain_peak_ranges = [
        max(item["targets"]["far_field_peak_surface_anomaly_m"] for item in group)
        - min(item["targets"]["far_field_peak_surface_anomaly_m"] for item in group)
        for group in paired_by_design.values()
    ]
    checks = {
        "scenario_count_is_32": len(catalog) == 32,
        "each_terrain_stays_in_one_split": all(len(value) == 1 for value in terrain_splits.values()),
        "terrain_sets_are_disjoint": not (
            split_terrains["train"] & split_terrains["validation"]
            or split_terrains["train"] & split_terrains["test"]
            or split_terrains["validation"] & split_terrains["test"]
        ),
        "all_splits_cover_both_transmission_labels": all(
            set(labels[split]) == {"low", "high"} for split in labels
        ),
        "all_inputs_stop_at_prefix": all(record["prefix_frame_count"] == 9 for record in catalog),
        "all_far_field_arrivals_are_observed": all(
            record["targets"]["far_field_arrival_time_s"] is not None for record in catalog
        ),
        "terrain_changes_paired_far_field_peak": max(terrain_peak_ranges) > 2e-4,
        "all_cfl_values_within_target": all(
            record["maximum_cfl_fraction"] <= 0.35 * (1 + 1e-12) for record in catalog
        ),
        "all_volume_drifts_below_1e_12": all(
            record["maximum_absolute_relative_volume_drift"] <= 1e-12 for record in catalog
        ),
        "all_asset_hashes_verify": all(
            sha256_file(REPO_ROOT / record["array_uri"]) == record["input_sha256"]
            and sha256_file(REPO_ROOT / record["image_uri"]) == record["image_sha256"]
            for record in catalog
        ),
    }
    target_names = (
        "far_field_peak_surface_anomaly_m",
        "far_field_arrival_time_s",
        "transmission_ratio",
    )
    quality = {
        "benchmark_id": SPATIAL_V02_BENCHMARK_ID,
        "scenario_count": len(catalog),
        "task_sample_count": sum(
            len(values) for split_rows in rows.values() for values in split_rows.values()
        ),
        "split_scenario_counts": dict(Counter(record["split"] for record in catalog)),
        "split_terrain_counts": {split: len(value) for split, value in split_terrains.items()},
        "transmission_label_counts": labels,
        "target_ranges": {
            name: [
                min(record["targets"][name] for record in catalog),
                max(record["targets"][name] for record in catalog),
            ]
            for name in target_names
        },
        "maximum_paired_terrain_peak_range_m": max(terrain_peak_ranges),
        "quality_checks": checks,
        "all_quality_checks_passed": all(checks.values()),
        "claim_boundary": {
            "cross_bathymetry_protocol_pilot": True,
            "synthetic_terrain_only": True,
            "multimodal_model_evaluated": False,
            "physical_observation_truth": False,
        },
    }
    write_json(OUTPUT_ROOT / "quality_report.json", quality)
    print(json.dumps(quality, ensure_ascii=False, indent=2))
    return 0 if quality["all_quality_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
