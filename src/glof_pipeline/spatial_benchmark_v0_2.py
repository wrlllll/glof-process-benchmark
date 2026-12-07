from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

from .shallow_water_2d import CartesianGrid2D, ShallowWater2DConfig
from .spatiotemporal_field import sample_output_states
from .topographic_shallow_water_2d import TopographicShallowWater2DSolver


SPATIAL_V02_BENCHMARK_ID = "GLOF_SPATIAL_DYNAMICS_PILOT_V0_2"
SPATIAL_V02_TASK_IDS = (
    "SV2_T1_FAR_FIELD_PEAK",
    "SV2_T2_FAR_FIELD_ARRIVAL",
    "SV2_T3_TRANSMISSION_BAND",
)
V02_PREFIX_END_S = 0.40
V02_END_TIME_S = 1.80
FAR_FIELD_X_MIN_M = 5.20
ARRIVAL_THRESHOLD_M = 0.001
TRANSMISSION_BAND_THRESHOLD = 0.16


@dataclass(frozen=True)
class SpatialV02Spec:
    scenario_id: str
    terrain_family_id: str
    split: str
    source_x_m: float
    source_y_m: float
    source_width_scale: float
    initial_amplitude_m: float


@dataclass(frozen=True)
class SpatialV02Result:
    spec: SpatialV02Spec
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


def default_v02_specs() -> list[SpatialV02Spec]:
    terrains = (
        ("TERRAIN_A", "train"),
        ("TERRAIN_B", "train"),
        ("TERRAIN_C", "validation"),
        ("TERRAIN_D", "test"),
    )
    sources = ((1.20, 0.80), (2.20, 2.00))
    widths = (0.70, 1.40)
    amplitudes = (0.025, 0.045)
    specs: list[SpatialV02Spec] = []
    number = 0
    for terrain_family_id, split in terrains:
        for source_x_m, source_y_m in sources:
            for width in widths:
                for amplitude in amplitudes:
                    number += 1
                    specs.append(
                        SpatialV02Spec(
                            scenario_id=f"SPATIAL_V2_{number:03d}",
                            terrain_family_id=terrain_family_id,
                            split=split,
                            source_x_m=source_x_m,
                            source_y_m=source_y_m,
                            source_width_scale=width,
                            initial_amplitude_m=amplitude,
                        )
                    )
    return specs


def terrain_bed(
    terrain_family_id: str, x: np.ndarray, y: np.ndarray
) -> np.ndarray:
    if terrain_family_id == "TERRAIN_A":
        return (
            0.20 * np.exp(-((x - 3.2) ** 2 + (y - 1.5) ** 2) / 0.75)
            + 0.06 * np.exp(-((x - 4.8) ** 2) / 0.18)
        )
    if terrain_family_id == "TERRAIN_B":
        return (
            0.24 * np.exp(-((x - 3.0) ** 2 + (y - 1.1) ** 2) / 0.55)
            + 0.35 * np.exp(-((x - 4.35) ** 2) / 0.12)
        )
    if terrain_family_id == "TERRAIN_C":
        slanted_center = 4.45 + 0.28 * (y - 1.5)
        return (
            0.28 * np.exp(-((x - 3.15) ** 2 + (y - 1.8) ** 2) / 0.65)
            + 0.45 * np.exp(-((x - slanted_center) ** 2) / 0.10)
        )
    if terrain_family_id == "TERRAIN_D":
        return (
            0.22 * np.exp(-((x - 2.9) ** 2 + (y - 1.5) ** 2) / 0.50)
            + 0.30 * np.exp(-((x - 3.95) ** 2) / 0.11)
            + 0.25 * np.exp(-((x - 4.85) ** 2) / 0.09)
        )
    if terrain_family_id == "TERRAIN_E":
        transverse_gap = 1.0 - 0.70 * np.exp(-((y - 0.75) ** 2) / 0.18)
        return (
            0.18 * np.exp(-((x - 2.75) ** 2 + (y - 2.05) ** 2) / 0.62)
            + 0.38 * transverse_gap * np.exp(-((x - 4.30) ** 2) / 0.13)
        )
    if terrain_family_id == "TERRAIN_F":
        curved_center = 4.10 + 0.22 * np.sin(1.8 * (y - 1.5))
        return (
            0.16 * np.exp(-((x - 2.55) ** 2 + (y - 0.70) ** 2) / 0.48)
            + 0.33 * np.exp(-((x - curved_center) ** 2) / 0.14)
        )
    if terrain_family_id == "TERRAIN_G":
        return (
            0.17 * np.exp(-((x - 2.75) ** 2 + (y - 0.75) ** 2) / 0.40)
            + 0.21 * np.exp(-((x - 3.25) ** 2 + (y - 2.20) ** 2) / 0.42)
            + 0.31 * np.exp(-((x - 4.55) ** 2) / 0.16)
        )
    if terrain_family_id == "TERRAIN_H":
        upper_gap = 1.0 - 0.62 * np.exp(-((y - 2.25) ** 2) / 0.16)
        return (
            0.20 * np.exp(-((x - 3.10) ** 2 + (y - 1.45) ** 2) / 0.82)
            + 0.36 * upper_gap * np.exp(-((x - 4.65) ** 2) / 0.11)
        )
    raise ValueError(f"Unknown terrain family: {terrain_family_id}")


def simulate_v02_scenario(spec: SpatialV02Spec) -> SpatialV02Result:
    if spec.split not in {"train", "validation", "test"}:
        raise ValueError("Invalid split.")
    if spec.source_width_scale <= 0.0 or spec.initial_amplitude_m <= 0.0:
        raise ValueError("Source width and amplitude must be positive.")
    grid = CartesianGrid2D(nx=60, ny=30, dx_m=0.10, dy_m=0.10)
    x = grid.x_centers_m[None, :]
    y = grid.y_centers_m[:, None]
    bed = terrain_bed(spec.terrain_family_id, x, y)
    equilibrium_surface_m = 0.80
    perturbation = spec.initial_amplitude_m * np.exp(
        -((x - spec.source_x_m) ** 2) / (0.14 * spec.source_width_scale)
        - ((y - spec.source_y_m) ** 2) / (0.10 * spec.source_width_scale)
    )
    solver = TopographicShallowWater2DSolver(
        grid,
        bed,
        ShallowWater2DConfig(
            cfl_target=0.35,
            boundary_x="reflective",
            boundary_y="reflective",
            spatial_order=2,
        ),
    )
    initial = solver.state_from_free_surface(equilibrium_surface_m + perturbation)
    output_times = np.linspace(0.0, V02_END_TIME_S, 37)
    states, diagnostics = sample_output_states(solver, initial, output_times)
    surfaces: list[np.ndarray] = []
    velocity_x: list[np.ndarray] = []
    velocity_y: list[np.ndarray] = []
    volumes: list[float] = []
    for state in states:
        depth, u, v = solver.primitive(state)
        surfaces.append(solver.free_surface_elevation_m(state))
        velocity_x.append(u)
        velocity_y.append(v)
        volumes.append(float(np.sum(depth) * grid.cell_area_m2))
    initial_volume = volumes[0]
    relative_drift = (np.asarray(volumes) - initial_volume) / initial_volume
    cfl_values = [
        float(item["cfl_fraction"])
        for item in diagnostics
        if "cfl_fraction" in item
    ]
    return SpatialV02Result(
        spec=spec,
        solver_id=solver.solver_id,
        x_center_m=grid.x_centers_m,
        y_center_m=grid.y_centers_m,
        bed_elevation_m=bed,
        equilibrium_surface_m=equilibrium_surface_m,
        time_s=output_times,
        surface_elevation_m=np.stack(surfaces),
        velocity_x_m_s=np.stack(velocity_x),
        velocity_y_m_s=np.stack(velocity_y),
        maximum_cfl_fraction=max(cfl_values),
        maximum_absolute_relative_volume_drift=float(np.max(np.abs(relative_drift))),
    )


def v02_targets(result: SpatialV02Result) -> dict[str, Any]:
    future = result.time_s > V02_PREFIX_END_S + 1.0e-12
    far_x = result.x_center_m >= FAR_FIELD_X_MIN_M
    anomaly = np.abs(result.surface_elevation_m - result.equilibrium_surface_m)
    far_series = np.max(anomaly[:, :, far_x], axis=(1, 2))
    far_future_peak = float(np.max(far_series[future]))
    crossing = np.flatnonzero(far_series >= ARRIVAL_THRESHOLD_M)
    arrived = bool(crossing.size)
    arrival_time = float(result.time_s[crossing[0]]) if arrived else None
    transmission_ratio = far_future_peak / result.spec.initial_amplitude_m
    return {
        "far_field_peak_surface_anomaly_m": far_future_peak,
        "far_field_arrival_time_s": arrival_time,
        "far_field_arrived_by_end": arrived,
        "transmission_ratio": transmission_ratio,
        "transmission_band": (
            "high"
            if transmission_ratio >= TRANSMISSION_BAND_THRESHOLD
            else "low"
        ),
    }


def v02_public_input_arrays(result: SpatialV02Result) -> dict[str, np.ndarray]:
    prefix = result.time_s <= V02_PREFIX_END_S + 1.0e-12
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


def validate_v02_targets(targets: list[dict[str, Any]]) -> None:
    if not targets:
        raise ValueError("targets cannot be empty.")
    for target in targets:
        if target["far_field_peak_surface_anomaly_m"] < 0.0:
            raise ValueError("Far-field peak must be nonnegative.")
        if not math.isfinite(target["transmission_ratio"]):
            raise ValueError("Transmission ratio must be finite.")
        if target["far_field_arrival_time_s"] is None:
            raise ValueError("All frozen v0.2 scenarios must reach the far field.")


def v02_task_definitions() -> dict[str, Any]:
    modalities = {
        "structured": ["grid_shape", "prefix_end_s", "far_field_x_min_m"],
        "array": [
            "bed_elevation_m",
            "prefix_time_s",
            "prefix_surface_anomaly_m",
            "prefix_speed_m_s",
        ],
        "image": "bathymetry plus prefix fields only",
    }
    return {
        "benchmark_id": SPATIAL_V02_BENCHMARK_ID,
        "version": "0.2",
        "data_scope": "synthetic_cross_bathymetry_spatial_dynamics_pilot",
        "prefix_end_s": V02_PREFIX_END_S,
        "forecast_end_s": V02_END_TIME_S,
        "far_field_x_min_m": FAR_FIELD_X_MIN_M,
        "arrival_threshold_m": ARRIVAL_THRESHOLD_M,
        "split_policy": {
            "group_key": "terrain_family_id",
            "train_terrain_families": ["TERRAIN_A", "TERRAIN_B"],
            "validation_terrain_families": ["TERRAIN_C"],
            "test_terrain_families": ["TERRAIN_D"],
            "rule": "Every source, width, and amplitude variant of one terrain remains in one split.",
            "frame_rule": "Split full trajectories before prefix extraction or rendering.",
        },
        "tasks": [
            {
                "task_id": SPATIAL_V02_TASK_IDS[0],
                "type": "nonnegative_regression",
                "question": "Predict the future peak absolute surface anomaly in x>=5.2m.",
                "input_modalities": modalities,
                "target": "far_field_peak_surface_anomaly_m",
                "target_unit": "m",
                "primary_metric": "mae_m",
                "secondary_metrics": ["rmse_m", "r2"],
            },
            {
                "task_id": SPATIAL_V02_TASK_IDS[1],
                "type": "nonnegative_regression",
                "question": "Predict first 1mm far-field arrival time.",
                "input_modalities": modalities,
                "target": "far_field_arrival_time_s",
                "target_unit": "s",
                "primary_metric": "mae_s",
                "secondary_metrics": ["rmse_s", "r2"],
            },
            {
                "task_id": SPATIAL_V02_TASK_IDS[2],
                "type": "binary_classification",
                "question": "Classify low or high far-field transmission.",
                "input_modalities": modalities,
                "target": "transmission_band",
                "labels": ["low", "high"],
                "threshold": TRANSMISSION_BAND_THRESHOLD,
                "primary_metric": "macro_f1",
                "secondary_metrics": ["accuracy", "confusion_matrix"],
            },
        ],
        "forbidden_inputs": [
            "any_state_after_prefix_end_s",
            "far_field_peak_surface_anomaly_m",
            "far_field_arrival_time_s",
            "transmission_ratio",
            "transmission_band",
        ],
        "truth_role": "model_generated_not_observation",
        "limitations": [
            "Four synthetic terrain families are not natural bathymetry observations.",
            "Validation and test each contain one terrain family.",
            "Targets inherit v0.4 solver assumptions and are not physical truth.",
        ],
    }


def score_v02_predictions(
    references: list[dict[str, Any]], predictions: list[dict[str, Any]]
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

    if task_id == SPATIAL_V02_TASK_IDS[2]:
        labels = ["low", "high"]
        truth = [row["target"]["label"] for row in references]
        predicted = [prediction_by_id[row["sample_id"]] for row in references]
        if any(value not in labels for value in predicted):
            raise ValueError("Invalid transmission label.")
        confusion = {actual: {guess: 0 for guess in labels} for actual in labels}
        for actual, guess in zip(truth, predicted, strict=True):
            confusion[actual][guess] += 1
        f1_values = []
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
            "accuracy": float(np.mean(np.asarray(truth) == np.asarray(predicted))),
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
