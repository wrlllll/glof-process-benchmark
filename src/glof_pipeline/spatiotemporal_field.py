from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

import numpy as np

from .serialization import write_json
from .shallow_water_2d import ShallowWater2DState
from .topographic_shallow_water_2d import TopographicShallowWater2DSolver


_ARRAY_METADATA: dict[str, tuple[str, list[str], str]] = {
    "x_center_m": ("m", ["x"], "x cell-center coordinate"),
    "y_center_m": ("m", ["y"], "y cell-center coordinate"),
    "bed_elevation_m": ("m", ["y", "x"], "fixed bed elevation"),
    "equilibrium_surface_m": ("m", ["y", "x"], "reference free surface"),
    "initial_depth_m": ("m", ["y", "x"], "initial water depth"),
    "initial_velocity_x_m_s": ("m s-1", ["y", "x"], "initial x velocity"),
    "initial_velocity_y_m_s": ("m s-1", ["y", "x"], "initial y velocity"),
    "initial_surface_elevation_m": (
        "m",
        ["y", "x"],
        "initial free-surface elevation",
    ),
    "time_s": ("s", ["time"], "output time"),
    "depth_m": ("m", ["time", "y", "x"], "water depth"),
    "velocity_x_m_s": ("m s-1", ["time", "y", "x"], "x velocity"),
    "velocity_y_m_s": ("m s-1", ["time", "y", "x"], "y velocity"),
    "surface_elevation_m": (
        "m",
        ["time", "y", "x"],
        "free-surface elevation",
    ),
    "maximum_depth_m": ("m", ["y", "x"], "maximum water depth over time"),
    "maximum_speed_m_s": ("m s-1", ["y", "x"], "maximum speed over time"),
    "maximum_absolute_surface_anomaly_m": (
        "m",
        ["y", "x"],
        "maximum absolute surface anomaly over time",
    ),
    "arrival_time_s": ("s", ["y", "x"], "first threshold-crossing time"),
    "arrival_mask": ("1", ["y", "x"], "finite-arrival indicator"),
}


@dataclass(frozen=True)
class SpatiotemporalFieldBundle:
    manifest_path: Path
    context_path: Path
    trajectory_path: Path
    targets_path: Path
    manifest: dict[str, Any]


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _array_sha256(array: np.ndarray) -> str:
    value = np.ascontiguousarray(array)
    digest = hashlib.sha256()
    digest.update(str(value.dtype).encode("ascii"))
    digest.update(str(value.shape).encode("ascii"))
    digest.update(value.tobytes(order="C"))
    return digest.hexdigest()


def _write_npz(path: Path, arrays: dict[str, np.ndarray]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("wb") as handle:
        np.savez_compressed(handle, **arrays)
    temporary.replace(path)


def sample_output_states(
    solver: TopographicShallowWater2DSolver,
    initial_state: ShallowWater2DState,
    output_times_s: Sequence[float],
) -> tuple[list[ShallowWater2DState], list[dict[str, float]]]:
    times = np.asarray(output_times_s, dtype=float)
    if times.ndim != 1 or times.size < 2 or not np.all(np.isfinite(times)):
        raise ValueError("output_times_s must contain at least two finite values.")
    if not math.isclose(times[0], initial_state.time_s, abs_tol=1.0e-12):
        raise ValueError("The first output time must equal initial_state.time_s.")
    if np.any(np.diff(times) <= 0.0):
        raise ValueError("output_times_s must be strictly increasing.")

    states = [initial_state.copy()]
    diagnostics = [solver.diagnostics(initial_state)]
    current = initial_state.copy()
    for target_time_s in times[1:]:
        current, segment = solver.run(current, end_time_s=float(target_time_s))
        states.append(current.copy())
        diagnostics.extend(segment[1:])
    return states, diagnostics


def export_spatiotemporal_field_bundle(
    solver: TopographicShallowWater2DSolver,
    states: Sequence[ShallowWater2DState],
    output_dir: Path,
    *,
    bundle_id: str,
    scenario_id: str,
    equilibrium_surface_m: float | np.ndarray,
    arrival_threshold_m: float,
    diagnostics: Sequence[dict[str, float]] = (),
    code_revision: str | None = None,
    source_semantics: str = "synthetic_numerical_simulation",
) -> SpatiotemporalFieldBundle:
    if not bundle_id or not scenario_id:
        raise ValueError("bundle_id and scenario_id must be non-empty.")
    if len(states) < 2:
        raise ValueError("At least two states are required for a trajectory bundle.")
    if not math.isfinite(arrival_threshold_m) or arrival_threshold_m <= 0.0:
        raise ValueError("arrival_threshold_m must be finite and positive.")

    times = np.asarray([state.time_s for state in states], dtype=np.float64)
    if not np.all(np.isfinite(times)) or np.any(np.diff(times) <= 0.0):
        raise ValueError("State times must be finite and strictly increasing.")
    expected_shape = (solver.grid.ny, solver.grid.nx, 3)
    for state in states:
        if state.conserved.shape != expected_shape:
            raise ValueError("A state has a conserved array incompatible with the solver grid.")
        if not np.all(np.isfinite(state.conserved)):
            raise ValueError("State arrays must be finite.")

    depths: list[np.ndarray] = []
    velocities_x: list[np.ndarray] = []
    velocities_y: list[np.ndarray] = []
    surfaces: list[np.ndarray] = []
    for state in states:
        depth, velocity_x, velocity_y = solver.primitive(state)
        depths.append(depth.copy())
        velocities_x.append(velocity_x.copy())
        velocities_y.append(velocity_y.copy())
        surfaces.append(solver.free_surface_elevation_m(state).copy())
    depth_array = np.stack(depths).astype(np.float64)
    velocity_x_array = np.stack(velocities_x).astype(np.float64)
    velocity_y_array = np.stack(velocities_y).astype(np.float64)
    surface_array = np.stack(surfaces).astype(np.float64)
    speed_array = np.sqrt(velocity_x_array**2 + velocity_y_array**2)

    equilibrium = np.asarray(equilibrium_surface_m, dtype=np.float64)
    try:
        equilibrium_grid = np.broadcast_to(
            equilibrium, (solver.grid.ny, solver.grid.nx)
        ).copy()
    except ValueError as error:
        raise ValueError(
            "equilibrium_surface_m must be scalar or broadcastable to the solver grid."
        ) from error
    if not np.all(np.isfinite(equilibrium_grid)):
        raise ValueError("equilibrium_surface_m must be finite.")

    absolute_anomaly = np.abs(surface_array - equilibrium_grid[None, ...])
    arrival_mask_over_time = absolute_anomaly >= arrival_threshold_m
    ever_arrived = np.any(arrival_mask_over_time, axis=0)
    first_indices = np.argmax(arrival_mask_over_time, axis=0)
    arrival_time = np.full(ever_arrived.shape, np.nan, dtype=np.float64)
    arrival_time[ever_arrived] = times[first_indices[ever_arrived]]

    context_arrays = {
        "x_center_m": solver.grid.x_centers_m.astype(np.float64),
        "y_center_m": solver.grid.y_centers_m.astype(np.float64),
        "bed_elevation_m": solver.bed_elevation_m.astype(np.float64),
        "equilibrium_surface_m": equilibrium_grid,
        "initial_depth_m": depth_array[0],
        "initial_velocity_x_m_s": velocity_x_array[0],
        "initial_velocity_y_m_s": velocity_y_array[0],
        "initial_surface_elevation_m": surface_array[0],
    }
    trajectory_arrays = {
        "time_s": times,
        "depth_m": depth_array,
        "velocity_x_m_s": velocity_x_array,
        "velocity_y_m_s": velocity_y_array,
        "surface_elevation_m": surface_array,
    }
    target_arrays = {
        "maximum_depth_m": np.max(depth_array, axis=0),
        "maximum_speed_m_s": np.max(speed_array, axis=0),
        "maximum_absolute_surface_anomaly_m": np.max(absolute_anomaly, axis=0),
        "arrival_time_s": arrival_time,
        "arrival_mask": ever_arrived.astype(np.uint8),
    }

    output_dir = Path(output_dir)
    context_path = output_dir / f"{bundle_id}_context.npz"
    trajectory_path = output_dir / f"{bundle_id}_trajectory.npz"
    targets_path = output_dir / f"{bundle_id}_targets.npz"
    manifest_path = output_dir / f"{bundle_id}_manifest.json"
    _write_npz(context_path, context_arrays)
    _write_npz(trajectory_path, trajectory_arrays)
    _write_npz(targets_path, target_arrays)

    cell_area = solver.grid.cell_area_m2
    volumes = np.sum(depth_array, axis=(1, 2)) * cell_area
    initial_volume = float(volumes[0])
    relative_volume_drift = (volumes - initial_volume) / initial_volume
    cfl_values = [
        float(item["cfl_fraction"])
        for item in diagnostics
        if "cfl_fraction" in item
    ]
    packages = {
        "context": {
            "path": context_path.name,
            "sha256": _sha256_file(context_path),
            "visibility": "public_input",
            "arrays": _array_catalog(context_arrays),
        },
        "trajectory": {
            "path": trajectory_path.name,
            "sha256": _sha256_file(trajectory_path),
            "visibility": "task_dependent_input_or_hidden_target",
            "arrays": _array_catalog(trajectory_arrays),
        },
        "targets": {
            "path": targets_path.name,
            "sha256": _sha256_file(targets_path),
            "visibility": "hidden_evaluation_default",
            "arrays": _array_catalog(target_arrays),
        },
    }
    manifest: dict[str, Any] = {
        "schema_version": "0.1",
        "bundle_id": bundle_id,
        "scenario_id": scenario_id,
        "solver_id": solver.solver_id,
        "source_semantics": source_semantics,
        "truth_role": "model_generated_not_observation",
        "code_revision": code_revision,
        "coordinate_system": {
            "horizontal": "synthetic_local_cartesian_m",
            "vertical": "synthetic_local_elevation_m",
            "axis_order": ["time", "y", "x"],
        },
        "grid": {
            "nx": solver.grid.nx,
            "ny": solver.grid.ny,
            "dx_m": solver.grid.dx_m,
            "dy_m": solver.grid.dy_m,
            "cell_centered": True,
        },
        "time": {
            "frame_count": int(times.size),
            "start_s": float(times[0]),
            "end_s": float(times[-1]),
            "strictly_increasing": True,
        },
        "arrival_definition": {
            "quantity": "absolute_surface_anomaly",
            "threshold_m": float(arrival_threshold_m),
            "reference": "equilibrium_surface_m",
            "never_arrived_representation": "NaN_plus_arrival_mask_0",
        },
        "packages": packages,
        "quality": {
            "all_dynamic_arrays_finite": True,
            "minimum_depth_m": float(np.min(depth_array)),
            "initial_volume_m3": initial_volume,
            "maximum_absolute_relative_volume_drift": float(
                np.max(np.abs(relative_volume_drift))
            ),
            "maximum_cfl_fraction": max(cfl_values) if cfl_values else None,
            "arrived_cell_fraction": float(np.mean(ever_arrived)),
        },
        "benchmark_policy": {
            "context_is_public_input": True,
            "targets_are_hidden_by_default": True,
            "trajectory_visibility_must_be_declared_per_task": True,
            "no_package_is_observational_ground_truth": True,
            "split_before_rendering_or_frame_extraction": True,
        },
        "claim_boundary": {
            "software_verification": True,
            "synthetic_spatiotemporal_solver_output": True,
            "physical_experiment_validation": False,
            "natural_site_prediction": False,
            "benchmark_performance_result": False,
        },
    }
    write_json(manifest_path, manifest)
    return SpatiotemporalFieldBundle(
        manifest_path=manifest_path,
        context_path=context_path,
        trajectory_path=trajectory_path,
        targets_path=targets_path,
        manifest=manifest,
    )


def verify_bundle_file_hashes(manifest_path: Path) -> bool:
    import json

    manifest_path = Path(manifest_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for package in manifest["packages"].values():
        path = manifest_path.parent / package["path"]
        if not path.is_file() or _sha256_file(path) != package["sha256"]:
            return False
    return True


def _array_catalog(arrays: dict[str, np.ndarray]) -> dict[str, dict[str, Any]]:
    catalog: dict[str, dict[str, Any]] = {}
    for name, array in arrays.items():
        unit, dimensions, description = _ARRAY_METADATA[name]
        catalog[name] = {
            "shape": list(array.shape),
            "dtype": str(array.dtype),
            "unit": unit,
            "dimensions": dimensions,
            "description": description,
            "array_sha256": _array_sha256(array),
        }
    return catalog
