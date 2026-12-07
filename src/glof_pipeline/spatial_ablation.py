from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

import numpy as np


TaskKind = Literal["regression", "classification"]


@dataclass(frozen=True)
class RidgeFit:
    coefficients: np.ndarray
    feature_mean: np.ndarray
    feature_scale: np.ndarray
    regularization: float


def extract_global_prefix_features(arrays: dict[str, np.ndarray]) -> np.ndarray:
    return np.asarray(
        [
            float(np.max(np.abs(arrays["prefix_surface_anomaly_m"]))),
            float(np.max(arrays["prefix_speed_m_s"])),
        ],
        dtype=float,
    )


def extract_spatial_prefix_features(arrays: dict[str, np.ndarray]) -> np.ndarray:
    source_features = extract_source_geometry_features(arrays)
    x = np.asarray(arrays["x_center_m"], dtype=float)
    y = np.asarray(arrays["y_center_m"], dtype=float)
    bed = np.asarray(arrays["bed_elevation_m"], dtype=float)
    initial = np.maximum(
        np.asarray(arrays["prefix_surface_anomaly_m"], dtype=float)[0], 0.0
    )
    weight_sum = float(np.sum(initial))
    if weight_sum <= 0.0:
        raise ValueError("Initial positive anomaly must have nonzero mass.")
    x_grid = np.broadcast_to(x[None, :], initial.shape)
    y_grid = np.broadcast_to(y[:, None], initial.shape)
    source_x = float(np.sum(initial * x_grid) / weight_sum)
    source_y = float(np.sum(initial * y_grid) / weight_sum)
    path_mask = (x_grid >= source_x) & (np.abs(y_grid - source_y) <= 0.45)
    far_mask = x_grid >= 5.20
    if not np.any(path_mask) or not np.any(far_mask):
        raise ValueError("Spatial masks are empty.")
    return np.concatenate(
        [
            source_features,
            np.asarray(
                [
                    float(np.max(bed)),
                    float(np.mean(bed)),
                    float(np.max(bed[path_mask])),
                    float(np.mean(bed[path_mask])),
                    float(np.max(bed[far_mask])),
                    float(np.mean(bed[far_mask])),
                ]
            ),
        ]
    )


def extract_source_geometry_features(arrays: dict[str, np.ndarray]) -> np.ndarray:
    global_features = extract_global_prefix_features(arrays)
    x = np.asarray(arrays["x_center_m"], dtype=float)
    y = np.asarray(arrays["y_center_m"], dtype=float)
    initial = np.maximum(
        np.asarray(arrays["prefix_surface_anomaly_m"], dtype=float)[0], 0.0
    )
    weight_sum = float(np.sum(initial))
    if weight_sum <= 0.0:
        raise ValueError("Initial positive anomaly must have nonzero mass.")
    x_grid = np.broadcast_to(x[None, :], initial.shape)
    y_grid = np.broadcast_to(y[:, None], initial.shape)
    source_x = float(np.sum(initial * x_grid) / weight_sum)
    source_y = float(np.sum(initial * y_grid) / weight_sum)
    source_spread_x = float(
        np.sqrt(np.sum(initial * (x_grid - source_x) ** 2) / weight_sum)
    )
    source_spread_y = float(
        np.sqrt(np.sum(initial * (y_grid - source_y) ** 2) / weight_sum)
    )
    return np.concatenate(
        [
            global_features,
            np.asarray([source_x, source_y, source_spread_x, source_spread_y]),
        ]
    )


def fit_ridge(features: np.ndarray, target: np.ndarray, regularization: float) -> RidgeFit:
    x = np.asarray(features, dtype=float)
    y = np.asarray(target, dtype=float)
    if x.ndim != 2 or y.ndim != 1 or x.shape[0] != y.size:
        raise ValueError("features and target shapes are incompatible.")
    if not np.all(np.isfinite(x)) or not np.all(np.isfinite(y)):
        raise ValueError("features and target must be finite.")
    if not math.isfinite(regularization) or regularization < 0.0:
        raise ValueError("regularization must be finite and nonnegative.")
    mean = np.mean(x, axis=0)
    scale = np.std(x, axis=0)
    scale = np.where(scale > 1.0e-12, scale, 1.0)
    standardized = (x - mean) / scale
    design = np.column_stack([np.ones(x.shape[0]), standardized])
    penalty = np.eye(design.shape[1]) * regularization
    penalty[0, 0] = 0.0
    coefficients = np.linalg.pinv(design.T @ design + penalty) @ design.T @ y
    return RidgeFit(
        coefficients=coefficients,
        feature_mean=mean,
        feature_scale=scale,
        regularization=regularization,
    )


def predict_ridge(fit: RidgeFit, features: np.ndarray) -> np.ndarray:
    x = np.asarray(features, dtype=float)
    if x.ndim != 2 or x.shape[1] != fit.feature_mean.size:
        raise ValueError("features do not match fitted feature count.")
    standardized = (x - fit.feature_mean) / fit.feature_scale
    design = np.column_stack([np.ones(x.shape[0]), standardized])
    return design @ fit.coefficients


def select_grouped_ridge(
    features: np.ndarray,
    target: np.ndarray,
    groups: np.ndarray,
    *,
    task_kind: TaskKind,
    regularizations: tuple[float, ...] = (0.0, 1.0e-4, 1.0e-2, 0.1, 1.0, 10.0, 100.0),
) -> tuple[float, list[dict[str, float]]]:
    x = np.asarray(features, dtype=float)
    y = np.asarray(target, dtype=float)
    group_values = np.asarray(groups)
    unique_groups = np.unique(group_values)
    if unique_groups.size < 2:
        raise ValueError("At least two groups are required for grouped selection.")
    trials: list[dict[str, float]] = []
    for regularization in regularizations:
        losses = []
        for held_out in unique_groups:
            train = group_values != held_out
            validation = group_values == held_out
            fit = fit_ridge(x[train], y[train], regularization)
            prediction = predict_ridge(fit, x[validation])
            if task_kind == "regression":
                scale = max(float(np.ptp(y[train])), 1.0e-12)
                loss = float(np.mean(np.abs(prediction - y[validation])) / scale)
            else:
                predicted_labels = prediction >= 0.5
                loss = float(np.mean(predicted_labels != (y[validation] >= 0.5)))
            losses.append(loss)
        trials.append(
            {
                "regularization": float(regularization),
                "mean_group_loss": float(np.mean(losses)),
            }
        )
    best = min(trials, key=lambda item: (item["mean_group_loss"], item["regularization"]))
    return best["regularization"], trials
