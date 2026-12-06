from __future__ import annotations

import csv
import math
from pathlib import Path
from typing import Any, Iterable

import numpy as np

from .shallow_water_2d import (
    CartesianGrid2D,
    ShallowWater2DConfig,
    ShallowWater2DSolver,
)


BULLARD_PROBE_DISTANCES_M = {
    "P1": 1.9,
    "P2": 3.1,
    "P3": 6.0,
    "P4": 8.8,
    "P5": 11.3,
    "P6": 16.8,
    "P7": 22.0,
}


def simple_wave_boundary_primitive(
    *,
    elevation_m: float,
    still_water_depth_m: float,
    gravity_m_s2: float = 9.81,
    minimum_depth_m: float = 1.0e-6,
) -> tuple[float, float, float]:
    """Map a measured elevation to a right-going nonlinear SWE boundary.

    The velocity follows the positive simple-wave Riemann invariant,
    u = 2(sqrt(g h) - sqrt(g h0)). No coefficient is fitted.
    """

    values = (elevation_m, still_water_depth_m, gravity_m_s2, minimum_depth_m)
    if not all(math.isfinite(float(value)) for value in values):
        raise ValueError("Boundary inputs must be finite.")
    if still_water_depth_m <= 0 or gravity_m_s2 <= 0 or minimum_depth_m <= 0:
        raise ValueError("Depth, gravity, and minimum depth must be positive.")
    depth_m = still_water_depth_m + elevation_m
    if depth_m < minimum_depth_m:
        raise ValueError("Measured elevation would create a dry boundary.")
    velocity_x_m_s = 2.0 * (
        math.sqrt(gravity_m_s2 * depth_m)
        - math.sqrt(gravity_m_s2 * still_water_depth_m)
    )
    return depth_m, velocity_x_m_s, 0.0


def load_bullard_probe_window(
    path: Path,
    *,
    end_time_s: float,
    probes: Iterable[str] = ("P1", "P2", "P3", "P4", "P5", "P6", "P7"),
    baseline_start_s: float = -1.0,
) -> dict[str, np.ndarray]:
    """Load only the baseline and direct-wave portion needed by a solver run."""

    probe_names = tuple(probes)
    columns = {probe: f"{probe}(m)" for probe in probe_names}
    times: list[float] = []
    signals: dict[str, list[float]] = {probe: [] for probe in probe_names}
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        available = set(reader.fieldnames or [])
        required = {"Time(s)", *columns.values()}
        if not required.issubset(available):
            raise ValueError(f"Missing Bullard columns in {path.name}: {required - available}")
        for row in reader:
            time_s = float(row["Time(s)"])
            if time_s < baseline_start_s:
                continue
            if time_s > end_time_s:
                break
            times.append(time_s)
            for probe, column in columns.items():
                signals[probe].append(float(row[column]))
    time_array = np.asarray(times, dtype=float)
    if time_array.size < 10 or np.any(np.diff(time_array) <= 0):
        raise ValueError(f"Insufficient or unordered samples in {path.name}.")
    result = {"time_s": time_array}
    for probe, values in signals.items():
        result[probe] = np.asarray(values, dtype=float)
    return result


def _baseline_correct(
    time_s: np.ndarray,
    signal_m: np.ndarray,
    *,
    start_s: float = -1.0,
    end_s: float = 0.0,
) -> tuple[np.ndarray, float, int]:
    mask = (time_s >= start_s) & (time_s < end_s)
    count = int(np.count_nonzero(mask))
    if count < 10:
        raise ValueError("At least ten baseline samples are required.")
    baseline = float(np.mean(signal_m[mask]))
    return signal_m - baseline, baseline, count


def regression_metrics(observed: list[float], predicted: list[float]) -> dict[str, float]:
    if len(observed) != len(predicted) or not observed:
        raise ValueError("Observed and predicted values must have equal nonzero length.")
    obs = np.asarray(observed, dtype=float)
    pred = np.asarray(predicted, dtype=float)
    if not np.all(np.isfinite(obs)) or not np.all(np.isfinite(pred)):
        raise ValueError("Metric inputs must be finite.")
    error = pred - obs
    ss_res = float(np.sum(error**2))
    ss_tot = float(np.sum((obs - np.mean(obs)) ** 2))
    return {
        "count": int(obs.size),
        "mae_m": float(np.mean(np.abs(error))),
        "rmse_m": float(np.sqrt(np.mean(error**2))),
        "mean_bias_m": float(np.mean(error)),
        "mape": float(np.mean(np.abs(error) / obs)),
        "r2": float(1.0 - ss_res / ss_tot) if ss_tot > 0 else float("nan"),
        "within_30_percent_fraction": float(np.mean(np.abs(error) / obs <= 0.30)),
    }


def timing_error_metrics(predictions: list[dict[str, Any]]) -> dict[str, float]:
    if not predictions:
        raise ValueError("At least one timed prediction is required.")
    observed = np.asarray(
        [float(item["observed_peak_time_s"]) for item in predictions], dtype=float
    )
    predicted = np.asarray(
        [float(item["predicted_peak_time_s"]) for item in predictions], dtype=float
    )
    if not np.all(np.isfinite(observed)) or not np.all(np.isfinite(predicted)):
        raise ValueError("Timing inputs must be finite.")
    error = predicted - observed
    return {
        "count": int(error.size),
        "mae_s": float(np.mean(np.abs(error))),
        "rmse_s": float(np.sqrt(np.mean(error**2))),
        "mean_bias_s": float(np.mean(error)),
        "within_1_s_fraction": float(np.mean(np.abs(error) <= 1.0)),
    }


def evaluate_bullard_solver_run(
    *,
    raw_path: Path,
    cases: list[dict[str, Any]],
    dx_m: float = 0.20,
    transverse_cells: int = 4,
    channel_width_m: float = 2.10,
    right_buffer_m: float = 2.0,
    cfl_target: float = 0.35,
    spatial_order: int = 1,
) -> dict[str, Any]:
    """Run one untuned, P1-boundary-conditioned Bullard solver diagnostic."""

    if not cases:
        raise ValueError("At least one Bullard target case is required.")
    filenames = {case["provenance"]["source_filename"] for case in cases}
    depths = {float(case["inputs"]["impact_water_depth_m"]) for case in cases}
    if filenames != {raw_path.name} or len(depths) != 1:
        raise ValueError("Cases must belong to one raw run and one water depth.")
    targets = {case["observed_auxiliary"]["target_probe"] for case in cases}
    if len(targets) != len(cases):
        raise ValueError("Each target probe may appear only once per solver run.")
    still_water_depth_m = depths.pop()
    end_time_s = max(
        float(case["preprocessing"]["target_direct_wave_search_window_s"][1])
        for case in cases
    )
    data = load_bullard_probe_window(
        raw_path,
        end_time_s=end_time_s + 0.05,
        probes=("P1",),
    )
    p1_elevation, p1_baseline, p1_baseline_count = _baseline_correct(
        data["time_s"], data["P1"]
    )
    nonnegative = data["time_s"] >= 0.0
    forcing_time = data["time_s"][nonnegative]
    forcing_elevation = p1_elevation[nonnegative]
    if forcing_time.size < 10:
        raise ValueError("Insufficient nonnegative-time P1 forcing samples.")

    left_x_m = BULLARD_PROBE_DISTANCES_M["P1"]
    right_x_m = max(BULLARD_PROBE_DISTANCES_M[target] for target in targets)
    domain_length_m = right_x_m + right_buffer_m - left_x_m
    nx = int(math.ceil(domain_length_m / dx_m))
    dy_m = channel_width_m / transverse_cells
    grid = CartesianGrid2D(
        nx=nx,
        ny=transverse_cells,
        dx_m=dx_m,
        dy_m=dy_m,
        x0_m=left_x_m,
        y0_m=0.0,
    )
    config = ShallowWater2DConfig(
        cfl_target=cfl_target,
        boundary_x="transmissive",
        boundary_y="reflective",
        spatial_order=spatial_order,
    )
    solver = ShallowWater2DSolver(grid, config)
    state = solver.state_from_primitive(still_water_depth_m)
    y_probe_m = channel_width_m / 2.0

    def boundary(time_s: float) -> tuple[float, float, float]:
        elevation = float(
            np.interp(
                time_s,
                forcing_time,
                forcing_elevation,
                left=float(forcing_elevation[0]),
                right=0.0,
            )
        )
        return simple_wave_boundary_primitive(
            elevation_m=elevation,
            still_water_depth_m=still_water_depth_m,
            gravity_m_s2=config.gravity_m_s2,
            minimum_depth_m=config.minimum_depth_m,
        )

    trace_time_s = [0.0]
    trace_elevation_m = {target: [0.0] for target in sorted(targets)}
    maximum_cfl = 0.0
    minimum_depth = still_water_depth_m
    while state.time_s < end_time_s:
        boundary_primitive = boundary(state.time_s)
        stable_step = solver.stable_time_step_s(
            state, left_boundary_primitive=boundary_primitive
        )
        selected_step = min(stable_step, end_time_s - state.time_s)
        for _ in range(8):
            boundary_primitive_end = boundary(state.time_s + selected_step)
            endpoint_stable = solver.stable_time_step_s(
                state,
                left_boundary_primitive=boundary_primitive_end,
            )
            revised_step = min(
                stable_step,
                endpoint_stable,
                end_time_s - state.time_s,
            )
            if revised_step >= selected_step * (1.0 - 1.0e-12):
                selected_step = min(selected_step, revised_step)
                break
            selected_step = revised_step
        boundary_primitive_end = boundary(state.time_s + selected_step)
        state, diagnostic = solver.step(
            state,
            time_step_s=selected_step,
            left_boundary_primitive=boundary_primitive,
            left_boundary_primitive_end=boundary_primitive_end,
        )
        trace_time_s.append(float(state.time_s))
        maximum_cfl = max(maximum_cfl, diagnostic["cfl_fraction"])
        minimum_depth = min(minimum_depth, diagnostic["minimum_depth_m"])
        for target in sorted(targets):
            sample = solver.probe(
                state,
                x_m=BULLARD_PROBE_DISTANCES_M[target],
                y_m=y_probe_m,
            )
            trace_elevation_m[target].append(
                float(sample["depth_m"] - still_water_depth_m)
            )

    time_array = np.asarray(trace_time_s, dtype=float)
    predictions: list[dict[str, Any]] = []
    for case in sorted(cases, key=lambda item: item["case_id"]):
        target = case["observed_auxiliary"]["target_probe"]
        start_s, stop_s = (
            float(value)
            for value in case["preprocessing"]["target_direct_wave_search_window_s"]
        )
        mask = (time_array >= start_s) & (time_array <= stop_s)
        if not np.any(mask):
            raise RuntimeError(f"No solver samples in scoring window for {case['case_id']}.")
        signal = np.asarray(trace_elevation_m[target], dtype=float)
        local_indices = np.flatnonzero(mask)
        peak_index = int(local_indices[np.argmax(signal[mask])])
        predicted = float(signal[peak_index])
        observed = float(case["target"]["value"])
        predictions.append(
            {
                "case_id": case["case_id"],
                "target_probe": target,
                "observed_amplitude_m": observed,
                "predicted_amplitude_m": predicted,
                "predicted_peak_time_s": float(time_array[peak_index]),
                "observed_peak_time_s": float(
                    case["observed_auxiliary"]["target_peak_time_s"]
                ),
                "signed_error_m": predicted - observed,
                "absolute_error_m": abs(predicted - observed),
                "absolute_percentage_error": abs(predicted - observed) / observed,
                "scoring_window_s": [start_s, stop_s],
            }
        )

    metrics = regression_metrics(
        [item["observed_amplitude_m"] for item in predictions],
        [item["predicted_amplitude_m"] for item in predictions],
    )
    probe_cells = {
        target: solver.probe(
            state,
            x_m=BULLARD_PROBE_DISTANCES_M[target],
            y_m=y_probe_m,
        )["cell_x_m"]
        for target in sorted(targets)
    }
    return {
        "schema_version": "0.1",
        "evaluation_semantics": (
            "post_hoc_solver_development_diagnostic_not_independent_validation"
        ),
        "solver_id": solver.solver_id,
        "source_filename": raw_path.name,
        "source_sha256": cases[0]["provenance"]["source_sha256"],
        "still_water_depth_m": still_water_depth_m,
        "forcing": {
            "boundary_probe": "P1",
            "boundary_x_m": left_x_m,
            "measured_elevation_baseline_m": p1_baseline,
            "baseline_sample_count": p1_baseline_count,
            "velocity_closure": "u=2*(sqrt(g*h)-sqrt(g*h0)); v=0; no fitted coefficient",
        },
        "grid": {
            "nx": grid.nx,
            "ny": grid.ny,
            "dx_m": grid.dx_m,
            "dy_m": grid.dy_m,
            "spatial_order": config.spatial_order,
            "x0_m": grid.x0_m,
            "channel_width_m": channel_width_m,
            "probe_cell_x_m": probe_cells,
        },
        "time": {
            "end_time_s": end_time_s,
            "step_count": state.step,
            "sample_count": len(trace_time_s),
        },
        "numerical_checks": {
            "maximum_cfl_fraction": maximum_cfl,
            "cfl_target": config.cfl_target,
            "minimum_depth_m": minimum_depth,
            "depth_positive": minimum_depth >= config.minimum_depth_m,
            "cfl_within_target": maximum_cfl
            <= config.cfl_target * (1.0 + 1.0e-12),
        },
        "metrics": metrics,
        "timing_metrics": timing_error_metrics(predictions),
        "predictions": predictions,
        "trace": {
            "time_s": trace_time_s,
            "elevation_m": trace_elevation_m,
        },
        "claim_boundary": {
            "physical_experiment_data_used": True,
            "independent_validation": False,
            "parameter_fitting_performed": False,
            "p1_generation_error_included": False,
            "bathymetry_supported": False,
            "dispersion_supported": False,
            "flume_geometry_represented": True,
            "transverse_solution_is_uniform": True,
        },
    }
