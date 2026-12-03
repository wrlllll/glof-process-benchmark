from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from html import escape
from pathlib import Path
from typing import Any, Iterable

from .serialization import content_hash, write_json


BENCHMARK_ID = "GLOF_PROCESS_BENCHMARK_V0_1"
SPLIT_BY_VOLUME_SCALE = {
    0.75: "train",
    1.0: "validation",
    1.25: "test",
}
TASK_IDS = (
    "T1_OVERTOPPING_STATE",
    "T2_PEAK_DISCHARGE",
    "T3_COUNTERFACTUAL_TRANSITION",
)
FORBIDDEN_INPUT_FIELDS = {
    "p2_maximum_water_level_elevation_m",
    "p3_overtopping_state",
    "p3_peak_discharge_m3_s",
    "p3_overtopping_volume_m3",
    "p4_erosion_state",
    "p4_erosion_depth_upper_m",
}


def _split_for_scale(scale: float) -> str:
    value = float(scale)
    for key, split in SPLIT_BY_VOLUME_SCALE.items():
        if math.isclose(value, key, abs_tol=1e-12):
            return split
    raise ValueError(f"No frozen split for effective_entry_volume_scale={value}.")


def _scale_token(scale: float) -> str:
    return f"{float(scale):g}".replace(".", "P")


def _input_features(row: dict[str, Any]) -> dict[str, float]:
    return {
        "effective_entry_volume_scale": float(
            row["effective_entry_volume_scale"]
        ),
        "effective_entry_volume_m3": float(row["effective_entry_volume_m3"]),
        "lake_level_lowering_m": float(row["lake_level_lowering_m"]),
        "lake_surface_elevation_m": float(row["lake_surface_elevation_m"]),
        "dam_freeboard_m": float(row["dam_freeboard_m"]),
        "p1_near_field_wave_height_m": float(
            row["p1_near_field_wave_height_m"]
        ),
    }


def _provenance(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "scenario_id": row["scenario_id"],
        "scenario_sha256": row["scenario_sha256"],
        "physical_input_sha256": row["physical_input_sha256"],
        "run_id": row["run_id"],
        "run_uri": row["run_uri"],
        "code_version": row["code_version"],
        "stage_bindings": row["stage_bindings"],
        "source_catalog": "artifacts/s5/scenario_catalog_v0.1.json",
    }


def _scenario_prompt(features: dict[str, float]) -> str:
    return (
        "Given a synthetic GLOF process scenario with effective entry volume "
        f"{features['effective_entry_volume_m3']:.0f} m3 "
        f"(scale {features['effective_entry_volume_scale']:g}), controlled "
        f"lake-level lowering {features['lake_level_lowering_m']:g} m, dam "
        f"freeboard {features['dam_freeboard_m']:g} m, and P1 near-field wave "
        f"height {features['p1_near_field_wave_height_m']:.6f} m, infer the "
        "requested downstream process response under the registered low-cost "
        "model chain."
    )


def _write_input_card(
    path: Path,
    *,
    scenario_id: str,
    features: dict[str, float],
) -> None:
    lowering = features["lake_level_lowering_m"]
    lake_y = 165.0 + min(lowering * 8.0, 42.0)
    volume_width = 185.0 * min(
        max(features["effective_entry_volume_scale"], 0.5), 1.5
    ) / 1.5
    lines = [
        "<?xml version=\"1.0\" encoding=\"UTF-8\"?>",
        (
            "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"720\" "
            "height=\"360\" viewBox=\"0 0 720 360\" role=\"img\" "
            f"aria-label=\"Input-only process card for {escape(scenario_id)}\">"
        ),
        "<rect width=\"720\" height=\"360\" fill=\"#f7fafc\"/>",
        "<text x=\"28\" y=\"38\" font-family=\"Arial\" font-size=\"20\" font-weight=\"700\" fill=\"#172033\">GLOF process input card</text>",
        f"<text x=\"28\" y=\"62\" font-family=\"Arial\" font-size=\"12\" fill=\"#4b5875\">{escape(scenario_id)}</text>",
        "<path d=\"M25 255 Q125 185 245 244 Q355 292 470 240 L470 300 L25 300 Z\" fill=\"#d8c49a\" stroke=\"#82704d\" stroke-width=\"2\"/>",
        f"<rect x=\"42\" y=\"{lake_y:.1f}\" width=\"390\" height=\"{300.0-lake_y:.1f}\" fill=\"#79bfe8\" opacity=\"0.82\"/>",
        "<path d=\"M470 300 L535 112 L600 300 Z\" fill=\"#8a806d\" stroke=\"#514a40\" stroke-width=\"2\"/>",
        f"<path d=\"M{70 + volume_width:.1f} 92 L{70 + volume_width + 34:.1f} 120 L{70 + volume_width - 12:.1f} 136 Z\" fill=\"#b66c4c\" stroke=\"#6f3827\" stroke-width=\"2\"/>",
        "<path d=\"M235 112 C280 125 310 145 340 174\" fill=\"none\" stroke=\"#d4483f\" stroke-width=\"4\" stroke-dasharray=\"8 6\"/>",
        "<text x=\"506\" y=\"104\" font-family=\"Arial\" font-size=\"12\" fill=\"#514a40\">moraine dam</text>",
        "<text x=\"55\" y=\"322\" font-family=\"Arial\" font-size=\"11\" fill=\"#4b5875\">Schematic process coordinates; not DEM/CFD</text>",
        "<rect x=\"455\" y=\"168\" width=\"238\" height=\"132\" rx=\"8\" fill=\"#ffffff\" stroke=\"#cad2df\"/>",
        f"<text x=\"472\" y=\"195\" font-family=\"Arial\" font-size=\"13\" fill=\"#172033\">Entry volume: {features['effective_entry_volume_m3']:.0f} m3</text>",
        f"<text x=\"472\" y=\"221\" font-family=\"Arial\" font-size=\"13\" fill=\"#172033\">Volume scale: {features['effective_entry_volume_scale']:g}</text>",
        f"<text x=\"472\" y=\"247\" font-family=\"Arial\" font-size=\"13\" fill=\"#172033\">Lake lowering: {lowering:g} m</text>",
        f"<text x=\"472\" y=\"273\" font-family=\"Arial\" font-size=\"13\" fill=\"#172033\">Freeboard: {features['dam_freeboard_m']:g} m</text>",
        "<text x=\"472\" y=\"291\" font-family=\"Arial\" font-size=\"10\" fill=\"#718096\">Input variables only; no target rendered</text>",
        "</svg>",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def task_definitions() -> dict[str, Any]:
    common_features = [
        "effective_entry_volume_scale",
        "effective_entry_volume_m3",
        "lake_level_lowering_m",
        "lake_surface_elevation_m",
        "dam_freeboard_m",
        "p1_near_field_wave_height_m",
    ]
    return {
        "benchmark_id": BENCHMARK_ID,
        "version": "0.1",
        "data_scope": "synthetic_deterministic_protocol_pilot",
        "split_policy": {
            "group_key": "effective_entry_volume_scale",
            "mapping": {
                str(key): value for key, value in SPLIT_BY_VOLUME_SCALE.items()
            },
            "rationale": (
                "All lowering variants from one effective-volume stratum remain "
                "in one split, preventing near-duplicate counterfactual leakage."
            ),
            "intended_test": "held-out higher-volume stress stratum",
        },
        "modalities": {
            "structured": "numeric upstream scenario inputs",
            "text": "deterministic natural-language rendering of the same inputs",
            "image": (
                "input-only SVG process card; schematic coordinates, not DEM/CFD"
            ),
        },
        "tasks": [
            {
                "task_id": TASK_IDS[0],
                "type": "binary_classification",
                "question": "Will the registered P3 adapter reach pulse overtopping?",
                "input_features": common_features,
                "target": "p3_overtopping_state",
                "labels": ["no_overtopping", "pulse_overtopping"],
                "primary_metric": "macro_f1",
                "secondary_metrics": ["accuracy", "confusion_matrix"],
            },
            {
                "task_id": TASK_IDS[1],
                "type": "nonnegative_regression",
                "question": "What P3 peak overtopping discharge does the chain produce?",
                "input_features": common_features,
                "target": "p3_peak_discharge_m3_s",
                "target_unit": "m3 s-1",
                "primary_metric": "mae_m3_s",
                "secondary_metrics": ["rmse_m3_s", "r2"],
            },
            {
                "task_id": TASK_IDS[2],
                "type": "paired_binary_classification",
                "question": (
                    "Does a controlled lake-level lowering retain or eliminate "
                    "overtopping relative to the zero-lowering scenario?"
                ),
                "input_features": [
                    "effective_entry_volume_scale",
                    "effective_entry_volume_m3",
                    "baseline_dam_freeboard_m",
                    "intervention_dam_freeboard_m",
                    "lake_level_lowering_m",
                ],
                "target": "overtopping_transition",
                "labels": ["overtopping_eliminated", "overtopping_retained"],
                "primary_metric": "macro_f1",
                "secondary_metrics": ["accuracy", "confusion_matrix"],
            },
        ],
        "forbidden_input_fields": sorted(FORBIDDEN_INPUT_FIELDS),
        "limitations": [
            "Only 18 deterministic synthetic scenarios from one source case are included.",
            "The split validates protocol isolation, not geographic generalization.",
            "Targets are low-cost model-chain outputs, not field-observed truth.",
            "SVG cards redundantly encode structured inputs and do not establish visual reasoning ability.",
        ],
    }


def _single_sample(
    row: dict[str, Any],
    *,
    task_id: str,
    target: Any,
    image_uri: str,
) -> dict[str, Any]:
    features = _input_features(row)
    return {
        "sample_id": f"{task_id}::{row['scenario_id']}",
        "task_id": task_id,
        "split": _split_for_scale(row["effective_entry_volume_scale"]),
        "group_id": f"VOLUME_SCALE_{_scale_token(row['effective_entry_volume_scale'])}",
        "modalities": {
            "structured": features,
            "text": _scenario_prompt(features),
            "image_uri": image_uri,
        },
        "target": target,
        "provenance": _provenance(row),
    }


def build_task_samples(
    rows: list[dict[str, Any]],
    *,
    asset_prefix: str = "benchmark/v0.1/assets/input_cards",
) -> dict[str, list[dict[str, Any]]]:
    if not rows:
        raise ValueError("Scenario catalog rows cannot be empty.")
    ordered = sorted(
        rows,
        key=lambda row: (
            float(row["effective_entry_volume_scale"]),
            float(row["lake_level_lowering_m"]),
        ),
    )
    samples: dict[str, list[dict[str, Any]]] = {task: [] for task in TASK_IDS}
    for row in ordered:
        image_uri = f"{asset_prefix}/{row['scenario_id']}.svg"
        samples[TASK_IDS[0]].append(
            _single_sample(
                row,
                task_id=TASK_IDS[0],
                target={"label": row["p3_overtopping_state"]},
                image_uri=image_uri,
            )
        )
        samples[TASK_IDS[1]].append(
            _single_sample(
                row,
                task_id=TASK_IDS[1],
                target={
                    "value": float(row["p3_peak_discharge_m3_s"]),
                    "unit": "m3 s-1",
                },
                image_uri=image_uri,
            )
        )

    grouped: dict[float, list[dict[str, Any]]] = defaultdict(list)
    for row in ordered:
        grouped[float(row["effective_entry_volume_scale"])].append(row)
    for scale, group in sorted(grouped.items()):
        base_matches = [
            row
            for row in group
            if math.isclose(float(row["lake_level_lowering_m"]), 0.0)
        ]
        if len(base_matches) != 1:
            raise ValueError(f"Expected one zero-lowering baseline for scale {scale}.")
        base = base_matches[0]
        if base["p3_overtopping_state"] == "no_overtopping":
            raise ValueError(f"Counterfactual baseline does not overtop for scale {scale}.")
        for row in group:
            lowering = float(row["lake_level_lowering_m"])
            if lowering == 0.0:
                continue
            retained = row["p3_overtopping_state"] != "no_overtopping"
            samples[TASK_IDS[2]].append(
                {
                    "sample_id": (
                        f"{TASK_IDS[2]}::{base['scenario_id']}::{row['scenario_id']}"
                    ),
                    "task_id": TASK_IDS[2],
                    "split": _split_for_scale(scale),
                    "group_id": f"VOLUME_SCALE_{_scale_token(scale)}",
                    "modalities": {
                        "structured": {
                            "effective_entry_volume_scale": scale,
                            "effective_entry_volume_m3": float(
                                row["effective_entry_volume_m3"]
                            ),
                            "baseline_dam_freeboard_m": float(
                                base["dam_freeboard_m"]
                            ),
                            "intervention_dam_freeboard_m": float(
                                row["dam_freeboard_m"]
                            ),
                            "lake_level_lowering_m": lowering,
                        },
                        "text": (
                            f"Compare the zero-lowering baseline with a {lowering:g} m "
                            f"controlled lowering at effective entry volume scale {scale:g}. "
                            "Determine whether P3 overtopping is retained or eliminated."
                        ),
                        "image_uris": [
                            f"{asset_prefix}/{base['scenario_id']}.svg",
                            f"{asset_prefix}/{row['scenario_id']}.svg",
                        ],
                    },
                    "target": {
                        "label": (
                            "overtopping_retained"
                            if retained
                            else "overtopping_eliminated"
                        )
                    },
                    "provenance": {
                        "baseline": _provenance(base),
                        "intervention": _provenance(row),
                        "pair_sha256": content_hash(
                            {
                                "baseline": base["scenario_sha256"],
                                "intervention": row["scenario_sha256"],
                            }
                        ),
                    },
                }
            )
    return samples


def _write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    materialized = list(rows)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in materialized:
            handle.write(
                json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
                + "\n"
            )
    return len(materialized)


def _classification_metrics(
    references: list[str], predictions: list[str]
) -> dict[str, Any]:
    if len(references) != len(predictions) or not references:
        raise ValueError("Classification references and predictions must align.")
    labels = sorted(set(references) | set(predictions))
    confusion = {
        actual: {
            predicted: sum(
                ref == actual and pred == predicted
                for ref, pred in zip(references, predictions)
            )
            for predicted in labels
        }
        for actual in labels
    }
    f1_values = []
    for label in labels:
        tp = confusion[label][label]
        fp = sum(confusion[other][label] for other in labels if other != label)
        fn = sum(confusion[label][other] for other in labels if other != label)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1_values.append(
            2.0 * precision * recall / (precision + recall)
            if precision + recall
            else 0.0
        )
    return {
        "sample_count": len(references),
        "accuracy": sum(a == b for a, b in zip(references, predictions))
        / len(references),
        "macro_f1": sum(f1_values) / len(f1_values),
        "confusion_matrix": confusion,
    }


def _regression_metrics(
    references: list[float], predictions: list[float]
) -> dict[str, Any]:
    if len(references) != len(predictions) or not references:
        raise ValueError("Regression references and predictions must align.")
    errors = [prediction - reference for reference, prediction in zip(references, predictions)]
    mean_reference = sum(references) / len(references)
    residual_sum = sum(error * error for error in errors)
    total_sum = sum((reference - mean_reference) ** 2 for reference in references)
    return {
        "sample_count": len(references),
        "mae_m3_s": sum(abs(error) for error in errors) / len(errors),
        "rmse_m3_s": math.sqrt(residual_sum / len(errors)),
        "r2": 1.0 - residual_sum / total_sum if total_sum else None,
    }


def _fit_lowering_stump(
    samples: list[dict[str, Any]],
    *,
    positive_label: str,
) -> float:
    pairs = [
        (
            float(sample["modalities"]["structured"]["lake_level_lowering_m"]),
            sample["target"]["label"],
        )
        for sample in samples
    ]
    values = sorted({value for value, _ in pairs})
    candidates = [values[0] - 1e-9, values[-1] + 1e-9]
    candidates.extend((left + right) / 2.0 for left, right in zip(values, values[1:]))
    scored = []
    for threshold in candidates:
        correct = sum((value <= threshold) == (label == positive_label) for value, label in pairs)
        scored.append((correct / len(pairs), -threshold, threshold))
    return max(scored)[2]


def evaluate_baselines(
    samples: dict[str, list[dict[str, Any]]]
) -> dict[str, Any]:
    results: dict[str, Any] = {
        "benchmark_id": BENCHMARK_ID,
        "fit_split": "train",
        "evaluation_splits": ["validation", "test"],
        "tasks": {},
    }

    t1_train = [item for item in samples[TASK_IDS[0]] if item["split"] == "train"]
    majority = Counter(item["target"]["label"] for item in t1_train).most_common(1)[0][0]
    t1_threshold = _fit_lowering_stump(
        t1_train,
        positive_label="pulse_overtopping",
    )
    results["tasks"][TASK_IDS[0]] = {
        "majority_label": majority,
        "lowering_stump_threshold_m": t1_threshold,
        "baselines": {},
    }
    for split in ("validation", "test"):
        subset = [item for item in samples[TASK_IDS[0]] if item["split"] == split]
        refs = [item["target"]["label"] for item in subset]
        results["tasks"][TASK_IDS[0]]["baselines"][split] = {
            "train_majority": _classification_metrics(refs, [majority] * len(refs)),
            "lowering_stump": _classification_metrics(
                refs,
                [
                    "pulse_overtopping"
                    if item["modalities"]["structured"]["lake_level_lowering_m"]
                    <= t1_threshold
                    else "no_overtopping"
                    for item in subset
                ],
            ),
        }

    t2_train = [item for item in samples[TASK_IDS[1]] if item["split"] == "train"]
    mean_target = sum(item["target"]["value"] for item in t2_train) / len(t2_train)
    reference_scale = sum(
        item["modalities"]["structured"]["effective_entry_volume_scale"]
        for item in t2_train
    ) / len(t2_train)
    results["tasks"][TASK_IDS[1]] = {
        "train_target_mean_m3_s": mean_target,
        "scaled_nearest_reference_scale": reference_scale,
        "baselines": {},
    }
    for split in ("validation", "test"):
        subset = [item for item in samples[TASK_IDS[1]] if item["split"] == split]
        refs = [float(item["target"]["value"]) for item in subset]
        nearest_predictions = []
        for item in subset:
            features = item["modalities"]["structured"]
            nearest = min(
                t2_train,
                key=lambda train_item: abs(
                    train_item["modalities"]["structured"]["lake_level_lowering_m"]
                    - features["lake_level_lowering_m"]
                ),
            )
            scale_ratio = features["effective_entry_volume_scale"] / reference_scale
            nearest_predictions.append(
                max(0.0, float(nearest["target"]["value"]) * scale_ratio)
            )
        results["tasks"][TASK_IDS[1]]["baselines"][split] = {
            "train_mean": _regression_metrics(refs, [mean_target] * len(refs)),
            "scaled_nearest_lowering": _regression_metrics(
                refs,
                nearest_predictions,
            ),
        }

    t3_train = [item for item in samples[TASK_IDS[2]] if item["split"] == "train"]
    t3_majority = Counter(
        item["target"]["label"] for item in t3_train
    ).most_common(1)[0][0]
    t3_threshold = _fit_lowering_stump(
        t3_train,
        positive_label="overtopping_retained",
    )
    results["tasks"][TASK_IDS[2]] = {
        "majority_label": t3_majority,
        "lowering_stump_threshold_m": t3_threshold,
        "baselines": {},
    }
    for split in ("validation", "test"):
        subset = [item for item in samples[TASK_IDS[2]] if item["split"] == split]
        refs = [item["target"]["label"] for item in subset]
        results["tasks"][TASK_IDS[2]]["baselines"][split] = {
            "train_majority": _classification_metrics(
                refs,
                [t3_majority] * len(refs),
            ),
            "lowering_stump": _classification_metrics(
                refs,
                [
                    "overtopping_retained"
                    if item["modalities"]["structured"]["lake_level_lowering_m"]
                    <= t3_threshold
                    else "overtopping_eliminated"
                    for item in subset
                ],
            ),
        }
    return results


def score_prediction_rows(
    reference_samples: list[dict[str, Any]],
    prediction_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    if not reference_samples:
        raise ValueError("Reference samples cannot be empty.")
    task_ids = {sample["task_id"] for sample in reference_samples}
    splits = {sample["split"] for sample in reference_samples}
    if len(task_ids) != 1 or len(splits) != 1:
        raise ValueError("Reference samples must belong to one task and one split.")
    prediction_ids = [row.get("sample_id") for row in prediction_rows]
    if None in prediction_ids or len(prediction_ids) != len(set(prediction_ids)):
        raise ValueError("Prediction sample_id values must be present and unique.")
    by_id = {row["sample_id"]: row for row in prediction_rows}
    expected_ids = {sample["sample_id"] for sample in reference_samples}
    actual_ids = set(by_id)
    if actual_ids != expected_ids:
        missing = sorted(expected_ids - actual_ids)
        unexpected = sorted(actual_ids - expected_ids)
        raise ValueError(
            f"Prediction IDs do not match references; missing={missing}, "
            f"unexpected={unexpected}."
        )
    task_id = next(iter(task_ids))
    if task_id == TASK_IDS[1]:
        references = [float(sample["target"]["value"]) for sample in reference_samples]
        try:
            predictions = [
                float(by_id[sample["sample_id"]]["prediction"])
                for sample in reference_samples
            ]
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError("Regression predictions must be numeric.") from error
        if not all(math.isfinite(value) and value >= 0.0 for value in predictions):
            raise ValueError("Regression predictions must be finite and nonnegative.")
        metrics = _regression_metrics(references, predictions)
    else:
        references = [sample["target"]["label"] for sample in reference_samples]
        try:
            predictions = [
                str(by_id[sample["sample_id"]]["prediction"])
                for sample in reference_samples
            ]
        except KeyError as error:
            raise ValueError("Classification prediction is missing.") from error
        allowed = set(references)
        invalid = sorted(set(predictions) - allowed)
        if invalid:
            raise ValueError(f"Predictions contain labels outside this split: {invalid}.")
        metrics = _classification_metrics(references, predictions)
    return {
        "benchmark_id": BENCHMARK_ID,
        "task_id": task_id,
        "split": next(iter(splits)),
        "metrics": metrics,
    }


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(f"Invalid JSONL at line {line_number}: {error}.") from error
            if not isinstance(value, dict):
                raise ValueError(f"JSONL line {line_number} must contain an object.")
            rows.append(value)
    return rows


def audit_benchmark(
    samples: dict[str, list[dict[str, Any]]],
    *,
    output_root: Path | None = None,
) -> dict[str, Any]:
    sample_ids = [item["sample_id"] for rows in samples.values() for item in rows]
    split_groups: dict[str, set[str]] = defaultdict(set)
    split_hashes: dict[str, set[str]] = defaultdict(set)
    provenance_complete = True
    leakage_fields: list[dict[str, str]] = []
    missing_assets: list[str] = []
    for task_rows in samples.values():
        for sample in task_rows:
            split_groups[sample["split"]].add(sample["group_id"])
            structured = sample["modalities"]["structured"]
            for field in structured:
                if field in FORBIDDEN_INPUT_FIELDS:
                    leakage_fields.append(
                        {"sample_id": sample["sample_id"], "field": field}
                    )
            provenance = sample["provenance"]
            records = (
                [provenance]
                if "scenario_sha256" in provenance
                else [provenance.get("baseline", {}), provenance.get("intervention", {})]
            )
            for record in records:
                scenario_hash = record.get("scenario_sha256")
                if scenario_hash:
                    split_hashes[sample["split"]].add(scenario_hash)
                provenance_complete = provenance_complete and all(
                    record.get(field)
                    for field in (
                        "scenario_id",
                        "scenario_sha256",
                        "physical_input_sha256",
                        "run_id",
                        "run_uri",
                        "code_version",
                        "stage_bindings",
                    )
                )
            if output_root is not None:
                image_uris = []
                if "image_uri" in sample["modalities"]:
                    image_uris.append(sample["modalities"]["image_uri"])
                image_uris.extend(sample["modalities"].get("image_uris", []))
                for uri in image_uris:
                    relative = Path(uri)
                    parts = relative.parts
                    asset_path = (
                        output_root / Path(*parts[2:])
                        if len(parts) >= 3 and parts[:2] == ("benchmark", "v0.1")
                        else output_root / relative
                    )
                    if not asset_path.exists():
                        missing_assets.append(uri)
    splits = sorted(split_groups)
    group_overlap = {
        f"{left}__{right}": sorted(split_groups[left] & split_groups[right])
        for index, left in enumerate(splits)
        for right in splits[index + 1 :]
    }
    hash_overlap = {
        f"{left}__{right}": sorted(split_hashes[left] & split_hashes[right])
        for index, left in enumerate(splits)
        for right in splits[index + 1 :]
    }
    class_coverage = {}
    for task_id in (TASK_IDS[0], TASK_IDS[2]):
        class_coverage[task_id] = {
            split: sorted(
                {
                    item["target"]["label"]
                    for item in samples[task_id]
                    if item["split"] == split
                }
            )
            for split in ("train", "validation", "test")
        }
    counts = {
        task_id: {
            split: sum(item["split"] == split for item in task_rows)
            for split in ("train", "validation", "test")
        }
        for task_id, task_rows in samples.items()
    }
    checks = {
        "three_tasks_present": set(samples) == set(TASK_IDS),
        "sample_ids_unique": len(sample_ids) == len(set(sample_ids)),
        "all_splits_nonempty": all(
            count > 0 for task_counts in counts.values() for count in task_counts.values()
        ),
        "groups_disjoint_across_splits": not any(group_overlap.values()),
        "scenario_hashes_disjoint_across_splits": not any(hash_overlap.values()),
        "no_target_fields_in_structured_inputs": not leakage_fields,
        "provenance_complete": provenance_complete,
        "classification_labels_covered_in_every_split": all(
            len(labels) == 2
            for task_splits in class_coverage.values()
            for labels in task_splits.values()
        ),
        "all_referenced_assets_exist": not missing_assets,
    }
    return {
        "benchmark_id": BENCHMARK_ID,
        "sample_counts": counts,
        "total_task_samples": len(sample_ids),
        "group_overlap": group_overlap,
        "scenario_hash_overlap": hash_overlap,
        "classification_label_coverage": class_coverage,
        "input_leakage_fields": leakage_fields,
        "missing_assets": sorted(set(missing_assets)),
        "checks": checks,
        "all_checks_passed": all(checks.values()),
    }


def export_benchmark(
    catalog: dict[str, Any],
    *,
    output_root: Path,
) -> dict[str, Any]:
    rows = catalog.get("rows", [])
    samples = build_task_samples(rows)
    definitions = task_definitions()

    assets_root = output_root / "assets" / "input_cards"
    for row in rows:
        _write_input_card(
            assets_root / f"{row['scenario_id']}.svg",
            scenario_id=row["scenario_id"],
            features=_input_features(row),
        )

    files = []
    for task_id, task_rows in samples.items():
        for split in ("train", "validation", "test"):
            subset = [item for item in task_rows if item["split"] == split]
            relative = Path("data") / task_id / f"{split}.jsonl"
            count = _write_jsonl(output_root / relative, subset)
            files.append(
                {
                    "task_id": task_id,
                    "split": split,
                    "path": relative.as_posix(),
                    "sample_count": count,
                    "sha256": content_hash(subset),
                }
            )

    baselines = evaluate_baselines(samples)
    quality = audit_benchmark(samples, output_root=output_root)
    manifest = {
        "benchmark_id": BENCHMARK_ID,
        "version": "0.1",
        "source_catalog_sha256": content_hash(catalog),
        "source_catalog_path": "artifacts/s5/scenario_catalog_v0.1.json",
        "task_definition_path": "task_definitions.json",
        "files": files,
        "asset_count": len(rows),
        "asset_pattern": "assets/input_cards/{scenario_id}.svg",
        "quality_report_path": "quality_report.json",
        "baseline_results_path": "baseline_results.json",
    }
    write_json(output_root / "task_definitions.json", definitions)
    write_json(output_root / "dataset_manifest.json", manifest)
    write_json(output_root / "baseline_results.json", baselines)
    write_json(output_root / "quality_report.json", quality)
    return {
        "task_definitions": definitions,
        "samples": samples,
        "manifest": manifest,
        "baseline_results": baselines,
        "quality_report": quality,
    }
