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
from glof_pipeline.spatial_benchmark import (  # noqa: E402
    PREFIX_END_S,
    SPATIAL_BENCHMARK_ID,
    SPATIAL_TASK_IDS,
    default_spatial_scenario_specs,
    score_spatial_predictions,
    sha256_file,
    simulate_spatial_scenario,
    spatial_public_input_arrays,
    spatial_targets,
    spatial_task_definitions,
)


OUTPUT_ROOT = REPO_ROOT / "benchmark" / "spatial_v0.1"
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
    rendered = "".join(
        json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows
    )
    path.write_text(rendered, encoding="utf-8")


def _render_input_card(path: Path, arrays: dict[str, np.ndarray], scenario_id: str) -> None:
    times = arrays["prefix_time_s"]
    anomaly = arrays["prefix_surface_anomaly_m"]
    bed = arrays["bed_elevation_m"]
    selected_times = [0.0, 0.1, 0.2, 0.3, PREFIX_END_S]
    selected_indices = [int(np.argmin(np.abs(times - value))) for value in selected_times]
    scale = float(np.max(np.abs(anomaly)))
    extent = [0.0, 6.0, 0.0, 3.0]
    fig, axes = plt.subplots(2, 3, figsize=(10.2, 5.8), constrained_layout=True)
    bed_image = axes[0, 0].imshow(
        bed, origin="lower", extent=extent, cmap="terrain", aspect="auto"
    )
    axes[0, 0].set_title("Bathymetry input")
    fig.colorbar(bed_image, ax=axes[0, 0], label="m")
    last_image = None
    for ax, index in zip(axes.flat[1:], selected_indices, strict=True):
        last_image = ax.imshow(
            anomaly[index],
            origin="lower",
            extent=extent,
            cmap="RdBu_r",
            vmin=-scale,
            vmax=scale,
            aspect="auto",
        )
        ax.set_title(f"Observed prefix t={times[index]:.2f}s")
    for ax in axes.flat:
        ax.set_xlabel("x (m)")
        ax.set_ylabel("y (m)")
    if last_image is not None:
        fig.colorbar(last_image, ax=axes.flat[1:].tolist(), label="surface anomaly (m)")
    fig.suptitle(
        f"{scenario_id} — input only, future t>{PREFIX_END_S:.2f}s hidden",
        fontsize=13,
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, metadata={"Software": "glof-process-benchmark"})
    plt.close(fig)


def _sample_rows(
    scenario_catalog: list[dict[str, Any]],
) -> dict[str, dict[str, list[dict[str, Any]]]]:
    rows = {
        task_id: {split: [] for split in ("train", "validation", "test")}
        for task_id in SPATIAL_TASK_IDS
    }
    for record in scenario_catalog:
        scenario_id = record["scenario_id"]
        split = record["split"]
        common = {
            "split": split,
            "group_id": record["family_id"],
            "modalities": {
                "structured": {
                    "grid_shape_yx": [30, 60],
                    "prefix_end_s": PREFIX_END_S,
                },
                "text": (
                    "Given the synthetic bathymetry and observed 0.00–0.40 s "
                    "surface-anomaly sequence, predict the requested future "
                    "quantity for t>0.40 s. Treat the fields as simulation, not observation."
                ),
                "image_uri": record["image_uri"],
                "array_uri": record["array_uri"],
            },
            "provenance": {
                "scenario_id": scenario_id,
                "family_id": record["family_id"],
                "solver_id": record["solver_id"],
                "input_sha256": record["input_sha256"],
                "truth_role": "model_generated_not_observation",
            },
        }
        target = record["targets"]
        rows[SPATIAL_TASK_IDS[0]][split].append(
            {
                **common,
                "sample_id": f"{SPATIAL_TASK_IDS[0]}::{scenario_id}",
                "task_id": SPATIAL_TASK_IDS[0],
                "target": {
                    "value": target["future_maximum_speed_m_s"],
                    "unit": "m s-1",
                },
            }
        )
        rows[SPATIAL_TASK_IDS[1]][split].append(
            {
                **common,
                "sample_id": f"{SPATIAL_TASK_IDS[1]}::{scenario_id}",
                "task_id": SPATIAL_TASK_IDS[1],
                "target": {
                    "value": target["future_maximum_absolute_surface_anomaly_m"],
                    "unit": "m",
                },
            }
        )
        rows[SPATIAL_TASK_IDS[2]][split].append(
            {
                **common,
                "sample_id": f"{SPATIAL_TASK_IDS[2]}::{scenario_id}",
                "task_id": SPATIAL_TASK_IDS[2],
                "target": {"label": target["future_speed_band"]},
            }
        )
    return rows


def _public_features(record: dict[str, Any]) -> np.ndarray:
    path = REPO_ROOT / record["array_uri"]
    with np.load(path) as arrays:
        return np.asarray(
            [
                1.0,
                float(np.max(np.abs(arrays["prefix_surface_anomaly_m"]))),
                float(np.max(arrays["prefix_speed_m_s"])),
            ],
            dtype=float,
        )


def _baseline_results(
    catalog: list[dict[str, Any]],
    rows: dict[str, dict[str, list[dict[str, Any]]]],
) -> dict[str, Any]:
    record_by_scenario = {record["scenario_id"]: record for record in catalog}
    train_records = [record for record in catalog if record["split"] == "train"]
    design = np.stack([_public_features(record) for record in train_records])
    result: dict[str, Any] = {
        "benchmark_id": SPATIAL_BENCHMARK_ID,
        "baseline": "linear_prefix_summary_for_regression_and_train_threshold_for_classification",
        "features": ["intercept", "prefix_max_abs_surface_anomaly", "prefix_max_speed"],
        "tasks": {},
    }
    for task_id, target_key in (
        (SPATIAL_TASK_IDS[0], "future_maximum_speed_m_s"),
        (SPATIAL_TASK_IDS[1], "future_maximum_absolute_surface_anomaly_m"),
    ):
        target = np.asarray(
            [record["targets"][target_key] for record in train_records], dtype=float
        )
        coefficients, *_ = np.linalg.lstsq(design, target, rcond=None)
        task_result = {"coefficients": coefficients.tolist(), "splits": {}}
        for split in ("train", "validation", "test"):
            predictions = []
            for reference in rows[task_id][split]:
                scenario_id = reference["provenance"]["scenario_id"]
                prediction = float(
                    _public_features(record_by_scenario[scenario_id]) @ coefficients
                )
                predictions.append(
                    {
                        "sample_id": reference["sample_id"],
                        "prediction": max(0.0, prediction),
                    }
                )
            task_result["splits"][split] = score_spatial_predictions(
                rows[task_id][split], predictions
            )
        result["tasks"][task_id] = task_result

    train_feature = {
        record["scenario_id"]: _public_features(record)[2]
        for record in train_records
    }
    candidates = sorted(train_feature.values())
    thresholds = [
        (left + right) / 2.0 for left, right in zip(candidates[:-1], candidates[1:])
    ]
    if not thresholds:
        thresholds = [candidates[0]]
    best_threshold = thresholds[0]
    best_accuracy = -1.0
    for threshold in thresholds:
        correct = 0
        for record in train_records:
            predicted = "high" if train_feature[record["scenario_id"]] >= threshold else "low"
            correct += predicted == record["targets"]["future_speed_band"]
        accuracy = correct / len(train_records)
        if accuracy > best_accuracy:
            best_accuracy = accuracy
            best_threshold = threshold
    classification_result = {
        "prefix_max_speed_threshold_m_s": best_threshold,
        "train_selection_accuracy": best_accuracy,
        "splits": {},
    }
    for split in ("train", "validation", "test"):
        predictions = []
        for reference in rows[SPATIAL_TASK_IDS[2]][split]:
            scenario_id = reference["provenance"]["scenario_id"]
            feature = _public_features(record_by_scenario[scenario_id])[2]
            predictions.append(
                {
                    "sample_id": reference["sample_id"],
                    "prediction": "high" if feature >= best_threshold else "low",
                }
            )
        classification_result["splits"][split] = score_spatial_predictions(
            rows[SPATIAL_TASK_IDS[2]][split], predictions
        )
    result["tasks"][SPATIAL_TASK_IDS[2]] = classification_result
    return result


def main() -> int:
    scenario_catalog: list[dict[str, Any]] = []
    for spec in default_spatial_scenario_specs():
        result = simulate_spatial_scenario(spec)
        arrays = spatial_public_input_arrays(result)
        array_path = INPUT_DIR / f"{spec.scenario_id}.npz"
        image_path = CARD_DIR / f"{spec.scenario_id}.png"
        _write_npz(array_path, arrays)
        _render_input_card(image_path, arrays, spec.scenario_id)
        scenario_catalog.append(
            {
                "scenario_id": spec.scenario_id,
                "family_id": spec.family_id,
                "split": spec.split,
                "source_x_m": spec.source_x_m,
                "source_y_m": spec.source_y_m,
                "initial_amplitude_m": spec.initial_amplitude_m,
                "solver_id": result.solver_id,
                "input_uri": str(array_path.relative_to(REPO_ROOT)).replace("\\", "/"),
                "array_uri": str(array_path.relative_to(REPO_ROOT)).replace("\\", "/"),
                "image_uri": str(image_path.relative_to(REPO_ROOT)).replace("\\", "/"),
                "input_sha256": sha256_file(array_path),
                "image_sha256": sha256_file(image_path),
                "prefix_frame_count": int(np.sum(result.time_s <= PREFIX_END_S + 1e-12)),
                "full_frame_count": int(result.time_s.size),
                "maximum_cfl_fraction": result.maximum_cfl_fraction,
                "maximum_absolute_relative_volume_drift": (
                    result.maximum_absolute_relative_volume_drift
                ),
                "targets": spatial_targets(result),
                "truth_role": "model_generated_not_observation",
            }
        )

    rows = _sample_rows(scenario_catalog)
    for task_id, split_rows in rows.items():
        for split, values in split_rows.items():
            _write_jsonl(DATA_DIR / task_id / f"{split}.jsonl", values)

    write_json(OUTPUT_ROOT / "task_definitions.json", spatial_task_definitions())
    write_json(OUTPUT_ROOT / "scenario_catalog.json", scenario_catalog)
    baseline = _baseline_results(scenario_catalog, rows)
    write_json(OUTPUT_ROOT / "baseline_results.json", baseline)

    family_splits: dict[str, set[str]] = defaultdict(set)
    for record in scenario_catalog:
        family_splits[record["family_id"]].add(record["split"])
    split_families = {
        split: {
            record["family_id"]
            for record in scenario_catalog
            if record["split"] == split
        }
        for split in ("train", "validation", "test")
    }
    label_counts = {
        split: dict(
            Counter(
                record["targets"]["future_speed_band"]
                for record in scenario_catalog
                if record["split"] == split
            )
        )
        for split in ("train", "validation", "test")
    }
    checks = {
        "scenario_count_is_12": len(scenario_catalog) == 12,
        "each_family_stays_in_one_split": all(
            len(splits) == 1 for splits in family_splits.values()
        ),
        "family_sets_are_disjoint": not (
            split_families["train"] & split_families["validation"]
            or split_families["train"] & split_families["test"]
            or split_families["validation"] & split_families["test"]
        ),
        "all_splits_cover_both_speed_labels": all(
            set(label_counts[split]) == {"low", "high"}
            for split in ("train", "validation", "test")
        ),
        "all_inputs_stop_at_prefix": all(
            record["prefix_frame_count"] == 9 for record in scenario_catalog
        ),
        "all_cfl_values_within_target": all(
            record["maximum_cfl_fraction"] <= 0.35 * (1 + 1e-12)
            for record in scenario_catalog
        ),
        "all_volume_drifts_below_1e_12": all(
            record["maximum_absolute_relative_volume_drift"] <= 1e-12
            for record in scenario_catalog
        ),
        "all_input_and_image_hashes_verify": all(
            sha256_file(REPO_ROOT / record["array_uri"]) == record["input_sha256"]
            and sha256_file(REPO_ROOT / record["image_uri"])
            == record["image_sha256"]
            for record in scenario_catalog
        ),
    }
    quality = {
        "benchmark_id": SPATIAL_BENCHMARK_ID,
        "scenario_count": len(scenario_catalog),
        "task_sample_count": sum(
            len(values) for split_rows in rows.values() for values in split_rows.values()
        ),
        "split_scenario_counts": dict(Counter(record["split"] for record in scenario_catalog)),
        "split_family_counts": {key: len(value) for key, value in split_families.items()},
        "speed_band_label_counts": label_counts,
        "target_ranges": {
            "future_maximum_speed_m_s": [
                min(record["targets"]["future_maximum_speed_m_s"] for record in scenario_catalog),
                max(record["targets"]["future_maximum_speed_m_s"] for record in scenario_catalog),
            ],
            "future_maximum_absolute_surface_anomaly_m": [
                min(
                    record["targets"]["future_maximum_absolute_surface_anomaly_m"]
                    for record in scenario_catalog
                ),
                max(
                    record["targets"]["future_maximum_absolute_surface_anomaly_m"]
                    for record in scenario_catalog
                ),
            ],
        },
        "quality_checks": checks,
        "all_quality_checks_passed": all(checks.values()),
        "claim_boundary": {
            "spatial_benchmark_protocol_pilot": True,
            "multimodal_model_evaluated": False,
            "physical_observation_truth": False,
            "natural_site_generalization": False,
        },
    }
    write_json(OUTPUT_ROOT / "quality_report.json", quality)
    print(json.dumps(quality, ensure_ascii=False, indent=2))
    return 0 if quality["all_quality_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
