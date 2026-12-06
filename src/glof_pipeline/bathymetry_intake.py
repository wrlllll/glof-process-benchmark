from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from scipy.spatial import Delaunay, cKDTree

from .serialization import content_hash
from .tsho_visualization import (
    BATHYMETRY_SHA256,
    read_tsho_bathymetry_points,
)


@dataclass(frozen=True, slots=True)
class BathymetryGridSpec:
    cell_size_m: float = 50.0
    inverse_distance_neighbor_count: int = 8
    inverse_distance_power: float = 2.0
    maximum_nearest_point_distance_m: float = 150.0

    def __post_init__(self) -> None:
        if not math.isfinite(self.cell_size_m) or self.cell_size_m <= 0:
            raise ValueError("cell_size_m must be finite and positive.")
        if self.inverse_distance_neighbor_count < 1:
            raise ValueError("inverse_distance_neighbor_count must be positive.")
        if (
            not math.isfinite(self.inverse_distance_power)
            or self.inverse_distance_power <= 0
        ):
            raise ValueError("inverse_distance_power must be finite and positive.")
        if (
            not math.isfinite(self.maximum_nearest_point_distance_m)
            or self.maximum_nearest_point_distance_m <= 0
        ):
            raise ValueError(
                "maximum_nearest_point_distance_m must be finite and positive."
            )


def _idw_values(
    source_xy: np.ndarray,
    source_values: np.ndarray,
    target_xy: np.ndarray,
    *,
    neighbor_count: int,
    power: float,
) -> tuple[np.ndarray, np.ndarray]:
    tree = cKDTree(source_xy)
    count = min(neighbor_count, source_xy.shape[0])
    distances, indices = tree.query(target_xy, k=count)
    if count == 1:
        distances = distances[:, None]
        indices = indices[:, None]
    exact = distances[:, 0] <= 1.0e-12
    safe_distances = np.maximum(distances, 1.0e-12)
    weights = 1.0 / safe_distances**power
    values = np.sum(weights * source_values[indices], axis=1) / np.sum(
        weights, axis=1
    )
    values[exact] = source_values[indices[exact, 0]]
    return values, distances[:, 0]


def build_relative_bathymetry_grid(
    source_path: Path,
    *,
    spec: BathymetryGridSpec | None = None,
    expected_sha256: str = BATHYMETRY_SHA256,
) -> dict[str, Any]:
    selected = spec or BathymetryGridSpec()
    source = read_tsho_bathymetry_points(
        source_path,
        expected_sha256=expected_sha256,
    )
    points = source["points"]
    source_xy = np.asarray(
        [[item["east_m"], item["north_m"]] for item in points], dtype=float
    )
    source_values = np.asarray(
        [item["relative_elevation_m"] for item in points], dtype=float
    )
    bounds = source["bounds"]
    nx = int(
        math.ceil(
            (bounds["east_max_m"] - bounds["east_min_m"])
            / selected.cell_size_m
        )
    )
    ny = int(
        math.ceil(
            (bounds["north_max_m"] - bounds["north_min_m"])
            / selected.cell_size_m
        )
    )
    x_centers = bounds["east_min_m"] + (
        np.arange(nx, dtype=float) + 0.5
    ) * selected.cell_size_m
    y_centers = bounds["north_min_m"] + (
        np.arange(ny, dtype=float) + 0.5
    ) * selected.cell_size_m
    xx, yy = np.meshgrid(x_centers, y_centers)
    target_xy = np.column_stack([xx.ravel(), yy.ravel()])

    triangulation = Delaunay(source_xy)
    inside_convex_hull = triangulation.find_simplex(target_xy) >= 0
    interpolated, nearest_distance = _idw_values(
        source_xy,
        source_values,
        target_xy,
        neighbor_count=selected.inverse_distance_neighbor_count,
        power=selected.inverse_distance_power,
    )
    valid = inside_convex_hull & (
        nearest_distance <= selected.maximum_nearest_point_distance_m
    )
    grid = np.full(target_xy.shape[0], np.nan, dtype=float)
    grid[valid] = interpolated[valid]
    grid = grid.reshape((ny, nx))
    nearest_grid = nearest_distance.reshape((ny, nx))
    valid_grid = valid.reshape((ny, nx))
    valid_values = grid[valid_grid]
    valid_nearest = nearest_grid[valid_grid]
    if valid_values.size == 0:
        raise ValueError("Interpolation produced no valid bathymetry cells.")

    blocking_reasons = [
        "absolute_vertical_datum_unresolved",
        "shoreline_polygon_and_wet_dry_mask_unresolved",
        "relative_zero_not_proven_to_equal_solver_initial_water_surface",
        "point_only_interpolation_not_harmonized_with_surface_dem",
    ]
    cells: list[list[float | None]] = [
        [None if not math.isfinite(value) else float(value) for value in row]
        for row in grid
    ]
    payload = {
        "schema_version": "0.1",
        "grid_id": "TSHO_ROLPA_RELATIVE_BATHYMETRY_IDW_50M_V0_1",
        "semantics": (
            "measured_relative_bathymetry_interpolation_preview_not_solver_ready"
        ),
        "source": {
            **source["source"],
            "point_count": source["point_count"],
            "observation_date_fields": source["date_fields"],
            "horizontal_crs": source["crs"],
            "vertical_semantics": source["vertical_semantics"],
        },
        "grid": {
            "horizontal_crs": source["crs"],
            "vertical_reference_status": "unresolved_relative_field",
            "vertical_unit": "m",
            "value_role": "relative_bed_elevation_or_depth_field",
            "x0_lower_left_m": float(bounds["east_min_m"]),
            "y0_lower_left_m": float(bounds["north_min_m"]),
            "cell_size_m": selected.cell_size_m,
            "nx": nx,
            "ny": ny,
            "x_centers_m": x_centers.tolist(),
            "y_centers_m": y_centers.tolist(),
            "relative_bed_value_m": cells,
            "nodata_value": None,
        },
        "interpolation": {
            "method": "inverse_distance_weighting_inside_point_convex_hull",
            "neighbor_count": selected.inverse_distance_neighbor_count,
            "power": selected.inverse_distance_power,
            "maximum_nearest_point_distance_m": (
                selected.maximum_nearest_point_distance_m
            ),
            "valid_cell_count": int(np.count_nonzero(valid_grid)),
            "total_cell_count": int(grid.size),
            "valid_cell_fraction": float(np.mean(valid_grid)),
            "nearest_point_distance_m": {
                "minimum": float(np.min(valid_nearest)),
                "median": float(np.median(valid_nearest)),
                "maximum": float(np.max(valid_nearest)),
            },
        },
        "value_summary": {
            "source_minimum_m": float(np.min(source_values)),
            "source_maximum_m": float(np.max(source_values)),
            "grid_minimum_m": float(np.min(valid_values)),
            "grid_maximum_m": float(np.max(valid_values)),
            "positive_grid_cell_fraction": float(np.mean(valid_values > 0.0)),
        },
        "solver_readiness": {
            "ready": False,
            "blocking_reasons": blocking_reasons,
            "permitted_use": [
                "relative_bathymetry_visualization",
                "grid_contract_and_nodata_pipeline_test",
                "interpolation_sensitivity_design",
            ],
            "prohibited_use": [
                "absolute_elevation_initialization",
                "natural_lake_hazard_prediction",
                "benchmark_ground_truth",
            ],
        },
        "quality_checks": {
            "source_hash_matches": source["source"]["sha256"]
            == expected_sha256,
            "source_point_count_is_6651": source["point_count"] == 6651,
            "horizontal_crs_is_epsg_32645": source["crs"] == "EPSG:32645",
            "valid_cells_present": bool(np.any(valid_grid)),
            "nodata_cells_present": bool(np.any(~valid_grid)),
            "all_valid_values_finite": bool(np.all(np.isfinite(valid_values))),
            "vertical_reference_remains_unresolved": True,
            "solver_ready_remains_false": True,
        },
    }
    payload["grid_content_sha256"] = content_hash(
        {
            "grid": payload["grid"],
            "interpolation": payload["interpolation"],
        }
    )
    payload["all_quality_checks_passed"] = all(
        payload["quality_checks"].values()
    )
    return payload
