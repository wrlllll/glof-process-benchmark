from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

import numpy as np

from .shallow_water_2d import CartesianGrid2D, ShallowWater2DConfig
from .spatiotemporal_field import sample_output_states
from .topographic_shallow_water_2d import TopographicShallowWater2DSolver


SPATIAL_BENCHMARK_ID = "GLOF_SPATIAL_DYNAMICS_PILOT_V0_1"
SPATIAL_TASK_IDS = (
    "ST1_FUTURE_MAX_SPEED",
    "ST2_FUTURE_MAX_SURFACE_ANOMALY",
    "ST3_FUTURE_SPEED_BAND",
)
PREFIX_END_S = 0.40
END_TIME_S = 1.20
SPEED_BAND_THRESHOLD_M_S = 0.018


@dataclass(frozen=True)
class SpatialScenarioSpec:
    scenario_id: str
    family_id: str
    split: str
    source_x_m: float
    source_y_m: float
    initial_amplitude_m: float


@dataclass(frozen=True)
class SpatialScenarioResult:
    spec: SpatialScenarioSpec
    solver_id: str
    x_center_m: np.ndarray
    y_center_m: np.ndarray
    bed_elevation_m: np.ndarray
    equilibrium_surface_m: float
    time_s: np.ndarray
    surface_elevation_m: np.ndarray
    velocity_x_m_s: np.ndarray
    velocity_y_m_s: np.ndarray
    maximum_cfl_fraction: float
    maximum_absolute_relative_volume_drift: float


def default_spatial_scenario_specs() -> list[SpatialScenarioSpec]:
    families = (
        ("FAMILY_A", "train", 1.20, 0.70),
        ("FAMILY_B", "train", 1.20, 1.80),
        ("FAMILY_C", "train", 1.80, 0.90),
        ("FAMILY_D", "train", 1.80, 2.10),
        ("FAMILY_E", "validation", 2.40, 0.70),
        ("FAMILY_F", "test", 2.40, 1.80),
    )
    amplitudes = (0.025, 0.045)
    specs: list[SpatialScenarioSpec] = []
    scenario_number = 0
    for family_id, split, source_x_m, source_y_m in families:
        for amplitude_m in amplitudes:
            scenario_number += 1
            specs.append(
                SpatialScenarioSpec(
                    scenario_id=f"SPATIAL_{scenario_number:03d}",
                    family_id=family_id,
                    split=split,
                    source_x_m=source_x_m,
                    source_y_m=source_y_m,
                    initial_amplitude_m=amplitude_m,
                )
            )
    return specs


def simulate_spatial_scenario(spec: SpatialScenarioSpec) -> SpatialScenarioResult:
    if spec.split not in {"train", "validation", "test"}:
        raise ValueError("Scenario split must be train, validation, or test.")
    if not 0.0 < spec.source_x_m < 6.0 or not 0.0 < spec.source_y_m < 3.0:
        raise ValueError("Source center must lie inside the synthetic domain.")
    if not math.isfinite(spec.initial_amplitude_m) or spec.initial_amplitude_m <= 0.0:
        raise ValueError("initial_amplitude_m must be finite and positive.")

    grid = CartesianGrid2D(nx=60, ny=30, dx_m=0.10, dy_m=0.10)
    x = grid.x_centers_m[None, :]
    y = grid.y_centers_m[:, None]
    bed = (
        0.20 * np.exp(-((x - 3.2) ** 2 + (y - 1.5) ** 2) / 0.75)
        + 0.06 * np.exp(-((x - 4.8) ** 2) / 0.18)
    )
    equilibrium_surface_m = 0.80
    perturbation = spec.initial_amplitude_m * np.exp(
        -((x - spec.source_x_m) ** 2) / 0.14
        - ((y - spec.source_y_m) ** 2) / 0.10
    )
    solver = TopographicShallowWater2DSolver(
        grid,
        bed,
        ShallowWater2DConfig(
            cfl_target=0.35,
            boundary_x="periodic",
            boundary_y="periodic",
            spatial_order=2,
        ),
    )
    initial = solver.state_from_free_surface(equilibrium_surface_m + perturbation)
    output_times = np.linspace(0.0, END_TIME_S, 25)
    states, diagnostics = sample_output_states(solver, initial, output_times)
    surface: list[np.ndarray] = []
    velocity_x: list[np.ndarray] = []
    velocity_y: list[np.ndarray] = []
    volumes: list[float] = []
    for state in states:
        depth, u, v = solver.primitive(state)
        surface.append(solver.free_surface_elevation_m(state))
        velocity_x.append(u)
        velocity_y.append(v)
        volumes.append(float(np.sum(depth) * grid.cell_area_m2))
    initial_volume = volumes[0]
    volume_drift = (np.asarray(volumes) - initial_volume) / initial_volume
    cfl_values = [
        float(item["cfl_fraction"])
        for item in diagnostics
        if "cfl_fraction" in item
    ]
    return SpatialScenarioResult(
        spec=spec,
        solver_id=solver.solver_id,
        x_center_m=grid.x_centers_m,
        y_center_m=grid.y_centers_m,
        bed_elevation_m=bed,
        equilibrium_surface_m=equilibrium_surface_m,
        time_s=output_times,
        surface_elevation_m=np.stack(surface),
        velocity_x_m_s=np.stack(velocity_x),
        velocity_y_m_s=np.stack(velocity_y),
        maximum_cfl_fraction=max(cfl_values),
        maximum_absolute_relative_volume_drift=float(np.max(np.abs(volume_drift))),
    )


def spatial_targets(result: SpatialScenarioResult) -> dict[str, Any]:
    future = result.time_s > PREFIX_END_S + 1.0e-12
    speed = np.sqrt(result.velocity_x_m_s**2 + result.velocity_y_m_s**2)
    anomaly = np.abs(
        result.surface_elevation_m - result.equilibrium_surface_m
    )
    maximum_speed = float(np.max(speed[future]))
    maximum_anomaly = float(np.max(anomaly[future]))
    return {
        "future_maximum_speed_m_s": maximum_speed,
        "future_maximum_absolute_surface_anomaly_m": maximum_anomaly,
        "future_speed_band": (
            "high" if maximum_speed >= SPEED_BAND_THRESHOLD_M_S else "low"
        ),
    }


def spatial_public_input_arrays(
    result: SpatialScenarioResult,
) -> dict[str, np.ndarray]:
    prefix = result.time_s <= PREFIX_END_S + 1.0e-12
    speed = np.sqrt(result.velocity_x_m_s**2 + result.velocity_y_m_s**2)
    return {
        "x_center_m": result.x_center_m.astype(np.float64),
        "y_center_m": result.y_center_m.astype(np.float64),
        "bed_elevation_m": result.bed_elevation_m.astype(np.float64),
        "prefix_time_s": result.time_s[prefix].astype(np.float64),
        "prefix_surface_anomaly_m": (
            result.surface_elevation_m[prefix] - result.equilibrium_surface_m
        ).astype(np.float64),
        "prefix_speed_m_s": speed[prefix].astype(np.float64),
    }


def spatial_task_definitions() -> dict[str, Any]:
    common_input = {
        "structured": [
            "grid_shape",
            "prefix_end_s",
        ],
        "array": [
            "bed_elevation_m",
            "prefix_time_s",
            "prefix_surface_anomaly_m",
            "prefix_speed_m_s",
        ],
        "image": "input card rendered only from bathymetry and prefix frames",
    }
    return {
        "benchmark_id": SPATIAL_BENCHMARK_ID,
        "version": "0.1",
        "data_scope": "synthetic_spatial_dynamics_protocol_pilot",
        "prefix_end_s": PREFIX_END_S,
        "forecast_end_s": END_TIME_S,
        "split_policy": {
            "group_key": "source_family_id",
            "train_families": ["FAMILY_A", "FAMILY_B", "FAMILY_C", "FAMILY_D"],
            "validation_families": ["FAMILY_E"],
            "test_families": ["FAMILY_F"],
            "rule": "All amplitude variants of a source center stay in one split.",
            "frame_rule": "Split complete trajectories before extracting frames.",
        },
        "tasks": [
            {
                "task_id": SPATIAL_TASK_IDS[0],
                "type": "nonnegative_regression",
                "question": "Predict maximum speed after the observed prefix.",
                "input_modalities": common_input,
                "target": "future_maximum_speed_m_s",
                "target_unit": "m s-1",
                "primary_metric": "mae_m_s",
                "secondary_metrics": ["rmse_m_s", "r2"],
            },
            {
                "task_id": SPATIAL_TASK_IDS[1],
                "type": "nonnegative_regression",
                "question": "Predict maximum absolute surface anomaly after the prefix.",
                "input_modalities": common_input,
                "target": "future_maximum_absolute_surface_anomaly_m",
                "target_unit": "m",
                "primary_metric": "mae_m",
                "secondary_metrics": ["rmse_m", "r2"],
            },
            {
                "task_id": SPATIAL_TASK_IDS[2],
                "type": "binary_classification",
                "question": "Classify future speed as low or high.",
                "input_modalities": common_input,
                "target": "future_speed_band",
                "labels": ["low", "high"],
                "threshold_m_s": SPEED_BAND_THRESHOLD_M_S,
                "primary_metric": "macro_f1",
                "secondary_metrics": ["accuracy", "confusion_matrix"],
            },
        ],
        "forbidden_inputs": [
            "any_state_after_prefix_end_s",
            "future_maximum_speed_m_s",
            "future_maximum_absolute_surface_anomaly_m",
            "future_speed_band",
        ],
        "truth_role": "model_generated_not_observation",
        "limitations": [
            "Twelve synthetic scenarios from one bathymetry family.",
            "Validation and test contain one held-out source family each.",
            "Targets are v0.4 solver outputs, not physical observations.",
            "The pilot validates spatial task and leakage protocols, not model superiority.",
        ],
    }


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def score_spatial_predictions(
    references: Sequence[dict[str, Any]],
    predictions: Sequence[dict[str, Any]],
) -> dict[str, Any]:
    if not references:
        raise ValueError("references cannot be empty.")
    task_ids = {row["task_id"] for row in references}
    if len(task_ids) != 1:
        raise ValueError("references must contain exactly one task.")
    task_id = next(iter(task_ids))
    prediction_by_id: dict[str, Any] = {}
    for row in predictions:
        sample_id = row.get("sample_id")
        if not isinstance(sample_id, str) or sample_id in prediction_by_id:
            raise ValueError("Prediction sample_id values must be unique strings.")
        prediction_by_id[sample_id] = row.get("prediction")
    reference_ids = {row["sample_id"] for row in references}
    if set(prediction_by_id) != reference_ids:
        raise ValueError("Prediction IDs must exactly match reference IDs.")

    if task_id == SPATIAL_TASK_IDS[2]:
        labels = ["low", "high"]
        truth = [row["target"]["label"] for row in references]
        predicted = [prediction_by_id[row["sample_id"]] for row in references]
        if any(value not in labels for value in predicted):
            raise ValueError("Classification prediction contains an invalid label.")
        accuracy = float(np.mean(np.asarray(truth) == np.asarray(predicted)))
        f1_values = []
        confusion = {actual: {guess: 0 for guess in labels} for actual in labels}
        for actual, guess in zip(truth, predicted, strict=True):
            confusion[actual][guess] += 1
        for label in labels:
            tp = confusion[label][label]
            fp = sum(confusion[other][label] for other in labels if other != label)
            fn = sum(confusion[label][other] for other in labels if other != label)
            denominator = 2 * tp + fp + fn
            f1_values.append(0.0 if denominator == 0 else 2 * tp / denominator)
        return {
            "task_id": task_id,
            "sample_count": len(references),
            "macro_f1": float(np.mean(f1_values)),
            "accuracy": accuracy,
            "confusion_matrix": confusion,
        }

    truth = np.asarray([row["target"]["value"] for row in references], dtype=float)
    predicted_values: list[float] = []
    for row in references:
        value = prediction_by_id[row["sample_id"]]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("Regression predictions must be numeric.")
        value = float(value)
        if not math.isfinite(value) or value < 0.0:
            raise ValueError("Regression predictions must be finite and nonnegative.")
        predicted_values.append(value)
    predicted = np.asarray(predicted_values)
    residual = predicted - truth
    ss_res = float(np.sum(residual**2))
    ss_tot = float(np.sum((truth - np.mean(truth)) ** 2))
    return {
        "task_id": task_id,
        "sample_count": len(references),
        "mae": float(np.mean(np.abs(residual))),
        "rmse": float(np.sqrt(np.mean(residual**2))),
        "r2": None if ss_tot == 0.0 else 1.0 - ss_res / ss_tot,
    }
