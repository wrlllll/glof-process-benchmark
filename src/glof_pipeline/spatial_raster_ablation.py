from __future__ import annotations

from typing import Literal

import numpy as np

from .spatial_benchmark_v0_2 import SpatialV02Spec


RasterVariant = Literal[
    "full_raster",
    "no_bathymetry",
    "no_dynamics",
    "last_frame_only",
]
RASTER_VARIANTS: tuple[RasterVariant, ...] = (
    "full_raster",
    "no_bathymetry",
    "no_dynamics",
    "last_frame_only",
)
EXPANDED_TRAINING_TERRAINS = (
    "TERRAIN_E",
    "TERRAIN_F",
    "TERRAIN_G",
    "TERRAIN_H",
)


def expanded_training_specs() -> list[SpatialV02Spec]:
    """Return new training-only terrains while leaving C/D untouched for evaluation."""
    sources = ((1.20, 0.80), (2.20, 2.00))
    widths = (0.70, 1.40)
    amplitudes = (0.025, 0.045)
    specs: list[SpatialV02Spec] = []
    number = 0
    for terrain_family_id in EXPANDED_TRAINING_TERRAINS:
        for source_x_m, source_y_m in sources:
            for width in widths:
                for amplitude in amplitudes:
                    number += 1
                    specs.append(
                        SpatialV02Spec(
                            scenario_id=f"SPATIAL_XTRAIN_{number:03d}",
                            terrain_family_id=terrain_family_id,
                            split="train",
                            source_x_m=source_x_m,
                            source_y_m=source_y_m,
                            source_width_scale=width,
                            initial_amplitude_m=amplitude,
                        )
                    )
    return specs


def block_average(field: np.ndarray, output_shape: tuple[int, int] = (3, 6)) -> np.ndarray:
    values = np.asarray(field, dtype=float)
    if values.ndim != 2:
        raise ValueError("field must be two-dimensional.")
    out_y, out_x = output_shape
    if out_y <= 0 or out_x <= 0:
        raise ValueError("output_shape values must be positive.")
    ny, nx = values.shape
    if ny % out_y or nx % out_x:
        raise ValueError("field shape must be divisible by output_shape.")
    return values.reshape(out_y, ny // out_y, out_x, nx // out_x).mean(axis=(1, 3))


def raster_channels(arrays: dict[str, np.ndarray]) -> np.ndarray:
    """Build six low-resolution channels directly from the public prefix arrays."""
    times = np.asarray(arrays["prefix_time_s"], dtype=float)
    anomaly = np.asarray(arrays["prefix_surface_anomaly_m"], dtype=float)
    speed = np.asarray(arrays["prefix_speed_m_s"], dtype=float)
    bed = np.asarray(arrays["bed_elevation_m"], dtype=float)
    if anomaly.shape != speed.shape or anomaly.ndim != 3:
        raise ValueError("Prefix anomaly and speed must have matching time-y-x shapes.")
    if anomaly.shape[1:] != bed.shape or times.size != anomaly.shape[0]:
        raise ValueError("Public array shapes are inconsistent.")
    indices = [int(np.argmin(np.abs(times - value))) for value in (0.0, 0.20, 0.40)]
    fields = [
        bed,
        anomaly[indices[0]],
        anomaly[indices[1]],
        anomaly[indices[2]],
        speed[indices[1]],
        speed[indices[2]],
    ]
    return np.stack([block_average(field) for field in fields])


def extract_masked_raster_features(
    arrays: dict[str, np.ndarray], variant: RasterVariant
) -> np.ndarray:
    channels = raster_channels(arrays).copy()
    if variant == "no_bathymetry":
        channels[0] = 0.0
    elif variant == "no_dynamics":
        channels[1:] = 0.0
    elif variant == "last_frame_only":
        channels[1] = 0.0
        channels[2] = 0.0
        channels[4] = 0.0
    elif variant != "full_raster":
        raise ValueError(f"Unknown raster variant: {variant}")
    return channels.reshape(-1)
