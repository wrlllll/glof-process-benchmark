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
    extract_global_prefix_features,
    extract_source_geometry_features,
    extract_spatial_prefix_features,
    fit_ridge,
    predict_ridge,
    select_grouped_ridge,
)
from glof_pipeline.spatial_benchmark_v0_2 import (  # noqa: E402
    SPATIAL_V02_BENCHMARK_ID,
    SPATIAL_V02_TASK_IDS,
    score_v02_predictions,
)


BENCHMARK_ROOT = REPO_ROOT / "benchmark" / "spatial_v0.2"
RESULT_PATH = BENCHMARK_ROOT / "ablation_results.json"
PANEL_PATH = BENCHMARK_ROOT / "ablation_overview.png"


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _features(record: dict[str, Any], feature_set: str) -> np.ndarray:
    with np.load(REPO_ROOT / record["array_uri"]) as source:
        arrays = {name: source[name] for name in source.files}
    if feature_set == "global_prefix":
        return extract_global_prefix_features(arrays)
    if feature_set == "source_geometry":
        return extract_source_geometry_features(arrays)
    if feature_set == "spatial_engineered":
        return extract_spatial_prefix_features(arrays)
    raise ValueError(f"Unknown feature set: {feature_set}")


def _target_value(record: dict[str, Any], task_id: str) -> float:
    if task_id == SPATIAL_V02_TASK_IDS[0]:
        return float(record["targets"]["far_field_peak_surface_anomaly_m"])
    if task_id == SPATIAL_V02_TASK_IDS[1]:
        return float(record["targets"]["far_field_arrival_time_s"])
    return 1.0 if record["targets"]["transmission_band"] == "high" else 0.0


def _metric_predictions(
    references: list[dict[str, Any]], values: np.ndarray, task_id: str
) -> list[dict[str, Any]]:
    predictions = []
    for reference, value in zip(references, values, strict=True):
        prediction: Any
        if task_id == SPATIAL_V02_TASK_IDS[2]:
            prediction = "high" if value >= 0.5 else "low"
        else:
            prediction = max(0.0, float(value))
        predictions.append(
            {"sample_id": reference["sample_id"], "prediction": prediction}
        )
    return predictions


def _render_panel(results: dict[str, Any]) -> None:
    baseline_names = [
        "constant",
        "global_prefix",
        "source_geometry",
        "spatial_engineered",
    ]
    colors = ["#9ca3af", "#ef8a62", "#72b7b2", "#4c78a8"]
    fig, axes = plt.subplots(1, 3, figsize=(12.0, 3.8), constrained_layout=True)
    specifications = (
        (SPATIAL_V02_TASK_IDS[0], "mae", "Far-field peak MAE (m)", False),
        (SPATIAL_V02_TASK_IDS[1], "mae", "Arrival-time MAE (s)", False),
        (SPATIAL_V02_TASK_IDS[2], "macro_f1", "Transmission Macro-F1", True),
    )
    for ax, (task_id, metric, title, higher_is_better) in zip(
        axes, specifications, strict=True
    ):
        values = [
            results["ablations"][name]["tasks"][task_id]["splits"]["test"][metric]
            for name in baseline_names
        ]
        bars = ax.bar(baseline_names, values, color=colors)
        ax.set_title(title)
        ax.tick_params(axis="x", rotation=25)
        if higher_is_better:
            ax.set_ylim(0.0, 1.05)
        for bar, value in zip(bars, values, strict=True):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height(),
                f"{value:.3g}",
                ha="center",
                va="bottom",
                fontsize=9,
            )
    fig.suptitle("Spatial v0.2 shortcut and modality ablation — held-out terrain test")
    fig.savefig(PANEL_PATH, dpi=180, metadata={"Software": "glof-process-benchmark"})
    plt.close(fig)


def main() -> int:
    catalog = json.loads(
        (BENCHMARK_ROOT / "scenario_catalog.json").read_text(encoding="utf-8")
    )
    record_by_id = {record["scenario_id"]: record for record in catalog}
    train_records = [record for record in catalog if record["split"] == "train"]
    train_groups = np.asarray(
        [record["terrain_family_id"] for record in train_records]
    )
    references = {
        task_id: {
            split: _read_jsonl(BENCHMARK_ROOT / "data" / task_id / f"{split}.jsonl")
            for split in ("train", "validation", "test")
        }
        for task_id in SPATIAL_V02_TASK_IDS
    }
    results: dict[str, Any] = {
        "benchmark_id": SPATIAL_V02_BENCHMARK_ID,
        "audit_id": "SPATIAL_V02_MODALITY_ABLATION_V0_1",
        "selection_policy": (
            "regularization selected only by leave-one-training-terrain-out validation"
        ),
        "ablations": {},
        "claim_boundary": {
            "transparent_baselines_only": True,
            "multimodal_model_evaluated": False,
            "causal_modality_importance_proven": False,
        },
    }

    constant_output: dict[str, Any] = {"tasks": {}}
    for task_id in SPATIAL_V02_TASK_IDS:
        train_target = np.asarray(
            [_target_value(record, task_id) for record in train_records]
        )
        constant = (
            float(np.mean(train_target))
            if task_id != SPATIAL_V02_TASK_IDS[2]
            else float(np.mean(train_target) >= 0.5)
        )
        task_output = {"constant": constant, "splits": {}}
        for split in ("train", "validation", "test"):
            refs = references[task_id][split]
            values = np.full(len(refs), constant)
            task_output["splits"][split] = score_v02_predictions(
                refs, _metric_predictions(refs, values, task_id)
            )
        constant_output["tasks"][task_id] = task_output
    results["ablations"]["constant"] = constant_output

    for feature_set in ("global_prefix", "source_geometry", "spatial_engineered"):
        train_features = np.stack(
            [_features(record, feature_set) for record in train_records]
        )
        ablation_output: dict[str, Any] = {
            "feature_count": int(train_features.shape[1]),
            "tasks": {},
        }
        for task_id in SPATIAL_V02_TASK_IDS:
            train_target = np.asarray(
                [_target_value(record, task_id) for record in train_records]
            )
            task_kind = (
                "classification"
                if task_id == SPATIAL_V02_TASK_IDS[2]
                else "regression"
            )
            regularization, trials = select_grouped_ridge(
                train_features,
                train_target,
                train_groups,
                task_kind=task_kind,
            )
            fit = fit_ridge(train_features, train_target, regularization)
            task_output = {
                "selected_regularization": regularization,
                "group_selection_trials": trials,
                "coefficients": fit.coefficients.tolist(),
                "splits": {},
            }
            for split in ("train", "validation", "test"):
                refs = references[task_id][split]
                split_records = [
                    record_by_id[reference["provenance"]["scenario_id"]]
                    for reference in refs
                ]
                split_features = np.stack(
                    [_features(record, feature_set) for record in split_records]
                )
                values = predict_ridge(fit, split_features)
                task_output["splits"][split] = score_v02_predictions(
                    refs, _metric_predictions(refs, values, task_id)
                )
            ablation_output["tasks"][task_id] = task_output
        results["ablations"][feature_set] = ablation_output

    test_metrics = {
        name: {
            "far_field_peak_mae_m": value["tasks"][SPATIAL_V02_TASK_IDS[0]][
                "splits"
            ]["test"]["mae"],
            "arrival_time_mae_s": value["tasks"][SPATIAL_V02_TASK_IDS[1]][
                "splits"
            ]["test"]["mae"],
            "transmission_macro_f1": value["tasks"][SPATIAL_V02_TASK_IDS[2]][
                "splits"
            ]["test"]["macro_f1"],
        }
        for name, value in results["ablations"].items()
    }
    results["test_summary"] = test_metrics
    global_metrics = test_metrics["global_prefix"]
    source_metrics = test_metrics["source_geometry"]
    spatial_metrics = test_metrics["spatial_engineered"]
    results["source_geometry_vs_global"] = {
        "far_field_peak_mae_change_fraction": (
            source_metrics["far_field_peak_mae_m"]
            / global_metrics["far_field_peak_mae_m"]
            - 1.0
        ),
        "arrival_time_mae_change_fraction": (
            source_metrics["arrival_time_mae_s"]
            / global_metrics["arrival_time_mae_s"]
            - 1.0
        ),
        "transmission_macro_f1_change": (
            source_metrics["transmission_macro_f1"]
            - global_metrics["transmission_macro_f1"]
        ),
    }
    results["spatial_vs_global"] = {
        "far_field_peak_mae_change_fraction": (
            spatial_metrics["far_field_peak_mae_m"]
            / global_metrics["far_field_peak_mae_m"]
            - 1.0
        ),
        "arrival_time_mae_change_fraction": (
            spatial_metrics["arrival_time_mae_s"]
            / global_metrics["arrival_time_mae_s"]
            - 1.0
        ),
        "transmission_macro_f1_change": (
            spatial_metrics["transmission_macro_f1"]
            - global_metrics["transmission_macro_f1"]
        ),
    }
    write_json(RESULT_PATH, results)
    _render_panel(results)
    print(json.dumps(results["test_summary"], ensure_ascii=False, indent=2))
    print(json.dumps(results["source_geometry_vs_global"], ensure_ascii=False, indent=2))
    print(json.dumps(results["spatial_vs_global"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
