from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any, Iterable

import numpy as np

from .serialization import content_hash
from .shallow_water_2d import CartesianGrid2D, ShallowWater2DConfig
from .spatiotemporal_field import sample_output_states
from .topographic_shallow_water_2d import TopographicShallowWater2DSolver


CAUSAL_PAIR_PILOT_ID = "GLOF_EARLY_CUTOFF_CAUSAL_PAIR_PILOT_V0_1"
CAUSAL_PAIR_DESIGN_ITERATION = "downstream_blocking_v3"
INTERVENTION_X_MIN_M = 3.80
PREFIX_END_S = 0.25
FORECAST_END_S = 2.50
FAR_FIELD_X_MIN_M = 5.20
EQUILIBRIUM_SURFACE_M = 0.80
GRAVITY_M_S2 = 9.81
CONTACT_SPEED_SAFETY_FACTOR = 1.50
OUTPUT_INTERVAL_S = 0.05
CONTACT_ANOMALY_THRESHOLD_M = 1.0e-4
FAR_FIELD_ARRIVAL_THRESHOLD_M = 1.0e-3
PREFIX_SURFACE_SIMILARITY_TOLERANCE_M = 1.0e-8
PREFIX_SPEED_SIMILARITY_TOLERANCE_M_S = 1.0e-8
MINIMUM_MEANINGFUL_PAIR_FRACTION = 0.70
MINIMUM_RELATIVE_PEAK_DIFFERENCE = 0.20
MINIMUM_ARRIVAL_INTERVAL_DIFFERENCE = 2


@dataclass(frozen=True)
class CausalPairScenarioSpec:
    scenario_id: str
    pair_id: str
    terrain_family_id: str
    member_id: str
    terrain_variant_id: str
    split: str
    source_x_m: float
    source_y_m: float
    source_width_scale: float
    initial_amplitude_m: float


@dataclass(frozen=True)
class CausalPairSimulationResult:
    spec: CausalPairScenarioSpec
    solver_id: str
    x_center_m: np.ndarray
    y_center_m: np.ndarray
    bed_elevation_m: np.ndarray
    time_s: np.ndarray
    surface_elevation_m: np.ndarray
    velocity_x_m_s: np.ndarray
    velocity_y_m_s: np.ndarray
    grid_spacing_m: float
    cfl_target: float
    minimum_depth_m: float
    maximum_cfl_fraction: float
    maximum_absolute_relative_volume_drift: float
    final_state_sha256: str


def pilot_grid(grid_spacing_m: float = 0.10) -> CartesianGrid2D:
    if not math.isfinite(grid_spacing_m) or grid_spacing_m <= 0.0:
        raise ValueError("grid_spacing_m must be finite and positive.")
    nx = int(round(6.0 / grid_spacing_m))
    ny = int(round(3.0 / grid_spacing_m))
    if not math.isclose(nx * grid_spacing_m, 6.0, abs_tol=1.0e-12):
        raise ValueError("grid_spacing_m must divide the 6 m x-domain.")
    if not math.isclose(ny * grid_spacing_m, 3.0, abs_tol=1.0e-12):
        raise ValueError("grid_spacing_m must divide the 3 m y-domain.")
    return CartesianGrid2D(
        nx=nx,
        ny=ny,
        dx_m=grid_spacing_m,
        dy_m=grid_spacing_m,
    )


def default_causal_pair_specs() -> list[CausalPairScenarioSpec]:
    """Return four development-only terrain pairs for the R037 geometry gate."""
    families = (
        ("PAIR_FAMILY_A", 1.05, 0.75, 0.80, 0.030),
        ("PAIR_FAMILY_B", 1.35, 2.15, 1.00, 0.035),
        ("PAIR_FAMILY_C", 1.15, 1.65, 1.20, 0.040),
        ("PAIR_FAMILY_D", 1.40, 1.05, 0.90, 0.045),
    )
    variants = {
        "PAIR_FAMILY_A": ("LOW_RIDGE", "HIGH_RIDGE"),
        "PAIR_FAMILY_B": ("OPEN_GAP", "RESTRICTED_GAP"),
        "PAIR_FAMILY_C": ("SINGLE_RIDGE", "DOUBLE_RIDGE"),
        "PAIR_FAMILY_D": ("ALIGNED_GAP", "BLOCKED_PATH"),
    }
    specs: list[CausalPairScenarioSpec] = []
    for pair_number, (family, source_x, source_y, width, amplitude) in enumerate(
        families, start=1
    ):
        pair_id = f"CAUSAL_PAIR_{pair_number:02d}"
        for member_id, variant in zip(("A", "B"), variants[family], strict=True):
            specs.append(
                CausalPairScenarioSpec(
                    scenario_id=f"{pair_id}_{member_id}",
                    pair_id=pair_id,
                    terrain_family_id=family,
                    member_id=member_id,
                    terrain_variant_id=variant,
                    split="development_pilot",
                    source_x_m=source_x,
                    source_y_m=source_y,
                    source_width_scale=width,
                    initial_amplitude_m=amplitude,
                )
            )
    return specs


def group_pair_specs(
    specs: Iterable[CausalPairScenarioSpec],
) -> dict[str, tuple[CausalPairScenarioSpec, CausalPairScenarioSpec]]:
    grouped: dict[str, list[CausalPairScenarioSpec]] = {}
    for spec in specs:
        grouped.setdefault(spec.pair_id, []).append(spec)
    result: dict[str, tuple[CausalPairScenarioSpec, CausalPairScenarioSpec]] = {}
    for pair_id, members in grouped.items():
        if len(members) != 2:
            raise ValueError(f"{pair_id} must contain exactly two members.")
        ordered = sorted(members, key=lambda item: item.member_id)
        if [item.member_id for item in ordered] != ["A", "B"]:
            raise ValueError(f"{pair_id} must contain member IDs A and B.")
        result[pair_id] = (ordered[0], ordered[1])
    if not result:
        raise ValueError("At least one causal pair is required.")
    return result


def _smooth_downstream_gate(x: np.ndarray) -> np.ndarray:
    normalized = np.clip((x - INTERVENTION_X_MIN_M) / 0.20, 0.0, 1.0)
    return normalized**2 * (3.0 - 2.0 * normalized)


def _shared_family_bed(
    terrain_family_id: str, x: np.ndarray, y: np.ndarray
) -> np.ndarray:
    if terrain_family_id == "PAIR_FAMILY_A":
        return 0.055 * np.exp(-((x - 2.55) ** 2 + (y - 1.45) ** 2) / 0.62)
    if terrain_family_id == "PAIR_FAMILY_B":
        return 0.045 * np.exp(-((x - 2.70) ** 2 + (y - 0.85) ** 2) / 0.50)
    if terrain_family_id == "PAIR_FAMILY_C":
        return (
            0.035 * np.exp(-((x - 2.35) ** 2 + (y - 2.10) ** 2) / 0.48)
            + 0.025 * np.exp(-((x - 3.10) ** 2 + (y - 0.65) ** 2) / 0.36)
        )
    if terrain_family_id == "PAIR_FAMILY_D":
        return 0.050 * np.exp(-((x - 2.75) ** 2 + (y - 1.55) ** 2) / 0.75)
    raise ValueError(f"Unknown terrain family: {terrain_family_id}")


def causal_pair_bed(
    spec: CausalPairScenarioSpec, x: np.ndarray, y: np.ndarray
) -> np.ndarray:
    """Return a wet synthetic bed whose pair differences start downstream only."""
    x_values = np.asarray(x, dtype=float)
    y_values = np.asarray(y, dtype=float)
    try:
        broadcast_shape = np.broadcast_shapes(x_values.shape, y_values.shape)
    except ValueError as error:
        raise ValueError("x and y must be broadcast-compatible.") from error
    x_grid = np.broadcast_to(x_values, broadcast_shape)
    y_grid = np.broadcast_to(y_values, broadcast_shape)
    shared = _shared_family_bed(spec.terrain_family_id, x_grid, y_grid)
    gate = _smooth_downstream_gate(x_grid)
    variant = spec.terrain_variant_id
    if variant == "LOW_RIDGE":
        changed = 0.04 * np.exp(-((x_grid - 4.45) ** 2) / 0.12)
    elif variant == "HIGH_RIDGE":
        changed = 0.76 * np.exp(-((x_grid - 4.45) ** 2) / 0.12)
    elif variant in {"OPEN_GAP", "RESTRICTED_GAP"}:
        gap_strength = 0.98 if variant == "OPEN_GAP" else 0.0
        transverse_gap = 1.0 - gap_strength * np.exp(
            -((y_grid - spec.source_y_m) ** 2) / 0.16
        )
        changed = (
            0.76
            * transverse_gap
            * np.exp(-((x_grid - 4.45) ** 2) / 0.11)
        )
    elif variant == "SINGLE_RIDGE":
        changed = 0.24 * np.exp(-((x_grid - 4.35) ** 2) / 0.14)
    elif variant == "DOUBLE_RIDGE":
        changed = (
            0.24 * np.exp(-((x_grid - 4.35) ** 2) / 0.14)
            + 0.74 * np.exp(-((x_grid - 4.95) ** 2) / 0.10)
        )
    elif variant in {"ALIGNED_GAP", "BLOCKED_PATH"}:
        transverse_gap = (
            1.0
            - 0.98 * np.exp(-((y_grid - spec.source_y_m) ** 2) / 0.14)
            if variant == "ALIGNED_GAP"
            else np.ones_like(y_grid)
        )
        changed = 0.76 * transverse_gap * np.exp(
            -((x_grid - 4.55) ** 2) / 0.12
        )
    else:
        raise ValueError(f"Unknown terrain variant: {variant}")
    bed = shared + gate * changed
    if not np.all(np.isfinite(bed)):
        raise FloatingPointError("Generated bed contains non-finite values.")
    if np.min(bed) < 0.0 or np.max(bed) >= EQUILIBRIUM_SURFACE_M:
        raise ValueError("Pilot bed must remain nonnegative and fully wet.")
    return bed


def source_support_radius_x_m(spec: CausalPairScenarioSpec) -> float:
    if spec.source_width_scale <= 0.0:
        raise ValueError("source_width_scale must be positive.")
    return 0.32 * math.sqrt(spec.source_width_scale)


def compact_source_perturbation(
    spec: CausalPairScenarioSpec, x: np.ndarray, y: np.ndarray
) -> np.ndarray:
    """Return a compact C1 bump so the initial source is exactly zero downstream."""
    radius_x = source_support_radius_x_m(spec)
    radius_y = 0.26 * math.sqrt(spec.source_width_scale)
    radius_squared = (
        (np.asarray(x, dtype=float) - spec.source_x_m) ** 2 / radius_x**2
        + (np.asarray(y, dtype=float) - spec.source_y_m) ** 2 / radius_y**2
    )
    bump = np.where(radius_squared < 1.0, (1.0 - radius_squared) ** 2, 0.0)
    return spec.initial_amplitude_m * bump


def conservative_contact_lower_bound_s(spec: CausalPairScenarioSpec) -> float:
    if spec.initial_amplitude_m <= 0.0:
        raise ValueError("initial_amplitude_m must be positive.")
    source_edge = spec.source_x_m + source_support_radius_x_m(spec)
    clearance = INTERVENTION_X_MIN_M - source_edge
    if clearance <= 0.0:
        return 0.0
    maximum_depth = EQUILIBRIUM_SURFACE_M + spec.initial_amplitude_m
    speed_bound = CONTACT_SPEED_SAFETY_FACTOR * math.sqrt(
        GRAVITY_M_S2 * maximum_depth
    )
    return clearance / speed_bound


def assess_pair_geometry(
    specs: Iterable[CausalPairScenarioSpec],
) -> dict[str, Any]:
    """Check causal-pair invariants without running the PDE solver."""
    grouped = group_pair_specs(specs)
    grid = pilot_grid()
    x = grid.x_centers_m[None, :]
    y = grid.y_centers_m[:, None]
    upstream = grid.x_centers_m < INTERVENTION_X_MIN_M
    downstream = ~upstream
    reports: list[dict[str, Any]] = []
    for pair_id, (first, second) in sorted(grouped.items()):
        invariant_fields = (
            "terrain_family_id",
            "split",
            "source_x_m",
            "source_y_m",
            "source_width_scale",
            "initial_amplitude_m",
        )
        mismatched = [
            field
            for field in invariant_fields
            if getattr(first, field) != getattr(second, field)
        ]
        if mismatched:
            raise ValueError(f"{pair_id} changes non-terrain fields: {mismatched}")
        first_bed = causal_pair_bed(first, x, y)
        second_bed = causal_pair_bed(second, x, y)
        difference = np.abs(first_bed - second_bed)
        upstream_max = float(np.max(difference[:, upstream]))
        downstream_max = float(np.max(difference[:, downstream]))
        if upstream_max > 1.0e-14:
            raise ValueError(f"{pair_id} changes bed upstream of the intervention.")
        if downstream_max <= 1.0e-3:
            raise ValueError(f"{pair_id} lacks a material downstream intervention.")
        contact_lower_bound = min(
            conservative_contact_lower_bound_s(first),
            conservative_contact_lower_bound_s(second),
        )
        if PREFIX_END_S >= contact_lower_bound:
            raise ValueError(
                f"{pair_id} prefix is not safely before the conservative contact bound."
            )
        reports.append(
            {
                "pair_id": pair_id,
                "terrain_family_id": first.terrain_family_id,
                "member_ids": [first.member_id, second.member_id],
                "upstream_maximum_bed_difference_m": upstream_max,
                "downstream_maximum_bed_difference_m": downstream_max,
                "conservative_contact_lower_bound_s": contact_lower_bound,
                "prefix_end_s": PREFIX_END_S,
                "prefix_margin_s": contact_lower_bound - PREFIX_END_S,
            }
        )
    return {
        "pilot_id": CAUSAL_PAIR_PILOT_ID,
        "design_iteration": CAUSAL_PAIR_DESIGN_ITERATION,
        "pair_count": len(reports),
        "scenario_count": 2 * len(reports),
        "intervention_x_min_m": INTERVENTION_X_MIN_M,
        "prefix_end_s": PREFIX_END_S,
        "all_pairs_geometry_valid": True,
        "pairs": reports,
    }


def simulate_causal_pair_scenario(
    spec: CausalPairScenarioSpec,
    *,
    output_times_s: np.ndarray | None = None,
    grid_spacing_m: float = 0.10,
    cfl_target: float = 0.35,
) -> CausalPairSimulationResult:
    """Run one fixed-topography R037 scenario without changing the solver core."""
    if spec.split != "development_pilot":
        raise ValueError("R037 smoke scenarios must remain development-only.")
    if spec.initial_amplitude_m <= 0.0:
        raise ValueError("initial_amplitude_m must be positive.")
    if not math.isfinite(cfl_target) or not 0.0 < cfl_target <= 0.35:
        raise ValueError("cfl_target must be finite and in (0, 0.35].")
    grid = pilot_grid(grid_spacing_m)
    x = grid.x_centers_m[None, :]
    y = grid.y_centers_m[:, None]
    bed = causal_pair_bed(spec, x, y)
    perturbation = compact_source_perturbation(spec, x, y)
    solver = TopographicShallowWater2DSolver(
        grid,
        bed,
        ShallowWater2DConfig(
            cfl_target=cfl_target,
            boundary_x="reflective",
            boundary_y="reflective",
            spatial_order=2,
        ),
    )
    initial = solver.state_from_free_surface(
        EQUILIBRIUM_SURFACE_M + perturbation
    )
    if output_times_s is None:
        output_times = np.arange(
            0.0,
            FORECAST_END_S + 0.5 * OUTPUT_INTERVAL_S,
            OUTPUT_INTERVAL_S,
            dtype=float,
        )
    else:
        output_times = np.asarray(output_times_s, dtype=float)
    states, diagnostics = sample_output_states(solver, initial, output_times)
    surfaces: list[np.ndarray] = []
    velocities_x: list[np.ndarray] = []
    velocities_y: list[np.ndarray] = []
    depths: list[np.ndarray] = []
    volumes: list[float] = []
    for state in states:
        depth, velocity_x, velocity_y = solver.primitive(state)
        depths.append(depth)
        velocities_x.append(velocity_x)
        velocities_y.append(velocity_y)
        surfaces.append(solver.free_surface_elevation_m(state))
        volumes.append(float(np.sum(depth) * grid.cell_area_m2))
    initial_volume = volumes[0]
    relative_volume_drift = (
        np.asarray(volumes, dtype=float) - initial_volume
    ) / initial_volume
    cfl_values = [
        float(item["cfl_fraction"])
        for item in diagnostics
        if "cfl_fraction" in item
    ]
    return CausalPairSimulationResult(
        spec=spec,
        solver_id=solver.solver_id,
        x_center_m=grid.x_centers_m.copy(),
        y_center_m=grid.y_centers_m.copy(),
        bed_elevation_m=bed.copy(),
        time_s=output_times.copy(),
        surface_elevation_m=np.stack(surfaces),
        velocity_x_m_s=np.stack(velocities_x),
        velocity_y_m_s=np.stack(velocities_y),
        grid_spacing_m=grid_spacing_m,
        cfl_target=cfl_target,
        minimum_depth_m=float(np.min(np.stack(depths))),
        maximum_cfl_fraction=max(cfl_values) if cfl_values else 0.0,
        maximum_absolute_relative_volume_drift=float(
            np.max(np.abs(relative_volume_drift))
        ),
        final_state_sha256=solver.state_sha256(states[-1]),
    )


def scenario_smoke_metrics(result: CausalPairSimulationResult) -> dict[str, Any]:
    if result.time_s[-1] < FORECAST_END_S - 1.0e-12:
        raise ValueError("Smoke metrics require the complete forecast horizon.")
    anomaly = np.abs(result.surface_elevation_m - EQUILIBRIUM_SURFACE_M)
    speed = np.sqrt(result.velocity_x_m_s**2 + result.velocity_y_m_s**2)
    intervention = result.x_center_m >= INTERVENTION_X_MIN_M
    far_field = result.x_center_m >= FAR_FIELD_X_MIN_M
    intervention_series = np.max(anomaly[:, :, intervention], axis=(1, 2))
    contact_indices = np.flatnonzero(
        intervention_series >= CONTACT_ANOMALY_THRESHOLD_M
    )
    contact_time = (
        float(result.time_s[contact_indices[0]])
        if contact_indices.size
        else None
    )
    far_series = np.max(anomaly[:, :, far_field], axis=(1, 2))
    arrival_indices = np.flatnonzero(
        far_series >= FAR_FIELD_ARRIVAL_THRESHOLD_M
    )
    arrival_time = (
        float(result.time_s[arrival_indices[0]])
        if arrival_indices.size
        else None
    )
    future = result.time_s > PREFIX_END_S + 1.0e-12
    future_peak = float(np.max(far_series[future]))
    prefix = result.time_s <= PREFIX_END_S + 1.0e-12
    return {
        "scenario_id": result.spec.scenario_id,
        "pair_id": result.spec.pair_id,
        "member_id": result.spec.member_id,
        "terrain_variant_id": result.spec.terrain_variant_id,
        "spec_sha256": content_hash(asdict(result.spec)),
        "solver_id": result.solver_id,
        "grid_spacing_m": result.grid_spacing_m,
        "cfl_target": result.cfl_target,
        "frame_count": int(result.time_s.size),
        "actual_intervention_contact_time_s": contact_time,
        "far_field_arrival_time_s": arrival_time,
        "far_field_future_peak_surface_anomaly_m": future_peak,
        "transmission_ratio": future_peak / result.spec.initial_amplitude_m,
        "prefix_maximum_surface_anomaly_m": float(np.max(anomaly[prefix])),
        "prefix_maximum_speed_m_s": float(np.max(speed[prefix])),
        "minimum_depth_m": result.minimum_depth_m,
        "maximum_cfl_fraction": result.maximum_cfl_fraction,
        "maximum_absolute_relative_volume_drift": (
            result.maximum_absolute_relative_volume_drift
        ),
        "final_state_sha256": result.final_state_sha256,
    }


def assess_pde_smoke(
    results: Iterable[CausalPairSimulationResult],
) -> dict[str, Any]:
    result_list = list(results)
    if not result_list:
        raise ValueError("At least one simulation result is required.")
    if len({item.spec.scenario_id for item in result_list}) != len(result_list):
        raise ValueError("Simulation scenario IDs must be unique.")
    grouped_specs = group_pair_specs(item.spec for item in result_list)
    by_id = {item.spec.scenario_id: item for item in result_list}
    scenario_rows = [scenario_smoke_metrics(item) for item in result_list]
    pair_rows: list[dict[str, Any]] = []
    for pair_id, (first_spec, second_spec) in sorted(grouped_specs.items()):
        first = by_id[first_spec.scenario_id]
        second = by_id[second_spec.scenario_id]
        if not np.array_equal(first.time_s, second.time_s):
            raise ValueError(f"{pair_id} members have different output times.")
        prefix = first.time_s <= PREFIX_END_S + 1.0e-12
        first_anomaly = first.surface_elevation_m - EQUILIBRIUM_SURFACE_M
        second_anomaly = second.surface_elevation_m - EQUILIBRIUM_SURFACE_M
        first_speed = np.sqrt(first.velocity_x_m_s**2 + first.velocity_y_m_s**2)
        second_speed = np.sqrt(second.velocity_x_m_s**2 + second.velocity_y_m_s**2)
        prefix_surface_difference = float(
            np.max(np.abs(first_anomaly[prefix] - second_anomaly[prefix]))
        )
        prefix_speed_difference = float(
            np.max(np.abs(first_speed[prefix] - second_speed[prefix]))
        )
        first_metrics = scenario_smoke_metrics(first)
        second_metrics = scenario_smoke_metrics(second)
        contacts = [
            first_metrics["actual_intervention_contact_time_s"],
            second_metrics["actual_intervention_contact_time_s"],
        ]
        contact_pass = all(
            value is not None and value > PREFIX_END_S for value in contacts
        )
        prefix_pass = (
            prefix_surface_difference <= PREFIX_SURFACE_SIMILARITY_TOLERANCE_M
            and prefix_speed_difference <= PREFIX_SPEED_SIMILARITY_TOLERANCE_M_S
        )
        first_peak = first_metrics["far_field_future_peak_surface_anomaly_m"]
        second_peak = second_metrics["far_field_future_peak_surface_anomaly_m"]
        relative_peak_difference = abs(first_peak - second_peak) / max(
            first_peak, second_peak, 1.0e-12
        )
        first_arrival = first_metrics["far_field_arrival_time_s"]
        second_arrival = second_metrics["far_field_arrival_time_s"]
        arrival_difference = (
            abs(first_arrival - second_arrival)
            if first_arrival is not None and second_arrival is not None
            else None
        )
        arrival_pass = (
            arrival_difference is not None
            and arrival_difference
            >= MINIMUM_ARRIVAL_INTERVAL_DIFFERENCE * OUTPUT_INTERVAL_S
            - 1.0e-12
        )
        target_difference_pass = (
            relative_peak_difference >= MINIMUM_RELATIVE_PEAK_DIFFERENCE
            or arrival_pass
        )
        pair_rows.append(
            {
                "pair_id": pair_id,
                "terrain_family_id": first_spec.terrain_family_id,
                "member_scenario_ids": [
                    first_spec.scenario_id,
                    second_spec.scenario_id,
                ],
                "actual_contact_times_s": contacts,
                "contact_after_prefix_pass": contact_pass,
                "prefix_maximum_surface_difference_m": prefix_surface_difference,
                "prefix_maximum_speed_difference_m_s": prefix_speed_difference,
                "prefix_similarity_pass": prefix_pass,
                "far_field_peak_values_m": [first_peak, second_peak],
                "relative_far_field_peak_difference": relative_peak_difference,
                "far_field_arrival_times_s": [first_arrival, second_arrival],
                "far_field_arrival_difference_s": arrival_difference,
                "meaningful_target_difference_pass": target_difference_pass,
            }
        )
    numerical_quality_pass = all(
        item.minimum_depth_m > 0.0
        and item.maximum_cfl_fraction <= 0.35 + 1.0e-12
        and item.maximum_absolute_relative_volume_drift <= 1.0e-10
        for item in result_list
    )
    meaningful_count = sum(
        row["meaningful_target_difference_pass"] for row in pair_rows
    )
    meaningful_fraction = meaningful_count / len(pair_rows)
    smoke_gate_pass = (
        numerical_quality_pass
        and all(row["contact_after_prefix_pass"] for row in pair_rows)
        and all(row["prefix_similarity_pass"] for row in pair_rows)
        and meaningful_fraction >= MINIMUM_MEANINGFUL_PAIR_FRACTION
    )
    blockers: list[str] = []
    if not numerical_quality_pass:
        blockers.append("numerical_quality_failed")
    if not all(row["contact_after_prefix_pass"] for row in pair_rows):
        blockers.append("prefix_reaches_intervention")
    if not all(row["prefix_similarity_pass"] for row in pair_rows):
        blockers.append("prefix_pair_similarity_failed")
    if meaningful_fraction < MINIMUM_MEANINGFUL_PAIR_FRACTION:
        blockers.append("insufficient_meaningful_pair_fraction")
    if smoke_gate_pass:
        blockers.append("grid_and_time_step_sensitivity_not_run")
    return {
        "pilot_id": CAUSAL_PAIR_PILOT_ID,
        "design_iteration": CAUSAL_PAIR_DESIGN_ITERATION,
        "truth_role": "synthetic_model_generated_not_observation",
        "pair_count": len(pair_rows),
        "scenario_count": len(result_list),
        "prefix_end_s": PREFIX_END_S,
        "forecast_end_s": FORECAST_END_S,
        "output_interval_s": OUTPUT_INTERVAL_S,
        "thresholds": {
            "contact_anomaly_threshold_m": CONTACT_ANOMALY_THRESHOLD_M,
            "far_field_arrival_threshold_m": FAR_FIELD_ARRIVAL_THRESHOLD_M,
            "prefix_surface_similarity_tolerance_m": (
                PREFIX_SURFACE_SIMILARITY_TOLERANCE_M
            ),
            "prefix_speed_similarity_tolerance_m_s": (
                PREFIX_SPEED_SIMILARITY_TOLERANCE_M_S
            ),
            "minimum_meaningful_pair_fraction": (
                MINIMUM_MEANINGFUL_PAIR_FRACTION
            ),
            "minimum_relative_peak_difference": (
                MINIMUM_RELATIVE_PEAK_DIFFERENCE
            ),
            "minimum_arrival_difference_s": (
                MINIMUM_ARRIVAL_INTERVAL_DIFFERENCE * OUTPUT_INTERVAL_S
            ),
        },
        "numerical_quality_pass": numerical_quality_pass,
        "meaningful_pair_count": meaningful_count,
        "meaningful_pair_fraction": meaningful_fraction,
        "smoke_gate_pass": smoke_gate_pass,
        "grid_and_time_step_sensitivity_run": False,
        "g1_final_pass": None,
        "blocking_requirements": blockers,
        "scenarios": scenario_rows,
        "pairs": pair_rows,
    }


def assess_numerical_sensitivity(
    baseline_results: Iterable[CausalPairSimulationResult],
    refined_grid_results: Iterable[CausalPairSimulationResult],
    tighter_cfl_results: Iterable[CausalPairSimulationResult],
) -> dict[str, Any]:
    """Compare pair signals with grid and adaptive-step sensitivity envelopes."""
    result_sets = {
        "baseline": list(baseline_results),
        "refined_grid": list(refined_grid_results),
        "tighter_cfl": list(tighter_cfl_results),
    }
    id_sets = [
        {item.spec.scenario_id for item in values}
        for values in result_sets.values()
    ]
    if not id_sets[0] or any(ids != id_sets[0] for ids in id_sets[1:]):
        raise ValueError("Sensitivity result sets must contain identical scenarios.")
    by_variant = {
        name: {item.spec.scenario_id: item for item in values}
        for name, values in result_sets.items()
    }
    baseline_smoke = assess_pde_smoke(result_sets["baseline"])
    baseline_pairs = group_pair_specs(
        item.spec for item in result_sets["baseline"]
    )
    scenario_rows: list[dict[str, Any]] = []
    metrics_by_variant: dict[str, dict[str, dict[str, Any]]] = {}
    for variant_name, items in by_variant.items():
        metrics_by_variant[variant_name] = {
            scenario_id: scenario_smoke_metrics(result)
            for scenario_id, result in items.items()
        }
    for scenario_id in sorted(id_sets[0]):
        base = metrics_by_variant["baseline"][scenario_id]
        refined = metrics_by_variant["refined_grid"][scenario_id]
        tighter = metrics_by_variant["tighter_cfl"][scenario_id]
        base_peak = base["far_field_future_peak_surface_anomaly_m"]
        grid_peak_error = abs(
            refined["far_field_future_peak_surface_anomaly_m"] - base_peak
        )
        cfl_peak_error = abs(
            tighter["far_field_future_peak_surface_anomaly_m"] - base_peak
        )
        base_arrival = base["far_field_arrival_time_s"]
        arrival_errors: list[float] = []
        if base_arrival is not None:
            for other in (refined, tighter):
                if other["far_field_arrival_time_s"] is not None:
                    arrival_errors.append(
                        abs(other["far_field_arrival_time_s"] - base_arrival)
                    )
        scenario_rows.append(
            {
                "scenario_id": scenario_id,
                "baseline_peak_m": base_peak,
                "refined_grid_peak_m": refined[
                    "far_field_future_peak_surface_anomaly_m"
                ],
                "tighter_cfl_peak_m": tighter[
                    "far_field_future_peak_surface_anomaly_m"
                ],
                "peak_sensitivity_envelope_m": max(
                    grid_peak_error, cfl_peak_error
                ),
                "baseline_arrival_s": base_arrival,
                "refined_grid_arrival_s": refined["far_field_arrival_time_s"],
                "tighter_cfl_arrival_s": tighter["far_field_arrival_time_s"],
                "arrival_sensitivity_envelope_s": (
                    max(arrival_errors) if arrival_errors else None
                ),
            }
        )
    scenario_by_id = {row["scenario_id"]: row for row in scenario_rows}
    pair_rows: list[dict[str, Any]] = []
    for pair_id, (first, second) in sorted(baseline_pairs.items()):
        first_row = scenario_by_id[first.scenario_id]
        second_row = scenario_by_id[second.scenario_id]
        peak_signal = abs(
            first_row["baseline_peak_m"] - second_row["baseline_peak_m"]
        )
        peak_noise = max(
            first_row["peak_sensitivity_envelope_m"],
            second_row["peak_sensitivity_envelope_m"],
        )
        peak_signal_to_sensitivity = (
            math.inf if peak_noise == 0.0 else peak_signal / peak_noise
        )
        arrivals = [
            first_row["baseline_arrival_s"],
            second_row["baseline_arrival_s"],
        ]
        arrival_signal = (
            abs(arrivals[0] - arrivals[1])
            if arrivals[0] is not None and arrivals[1] is not None
            else None
        )
        arrival_noise_values = [
            value
            for value in (
                first_row["arrival_sensitivity_envelope_s"],
                second_row["arrival_sensitivity_envelope_s"],
            )
            if value is not None
        ]
        arrival_noise = (
            max(arrival_noise_values) if arrival_noise_values else None
        )
        arrival_signal_to_sensitivity = (
            None
            if arrival_signal is None or arrival_noise is None
            else (
                math.inf
                if arrival_noise == 0.0
                else arrival_signal / arrival_noise
            )
        )
        arrival_states_by_variant: dict[str, list[bool]] = {}
        for variant_name in ("baseline", "refined_grid", "tighter_cfl"):
            arrival_states_by_variant[variant_name] = [
                metrics_by_variant[variant_name][first.scenario_id][
                    "far_field_arrival_time_s"
                ]
                is not None,
                metrics_by_variant[variant_name][second.scenario_id][
                    "far_field_arrival_time_s"
                ]
                is not None,
            ]
        baseline_states = arrival_states_by_variant["baseline"]
        stable_arrival_state_contrast = (
            baseline_states[0] != baseline_states[1]
            and all(
                states == baseline_states
                for states in arrival_states_by_variant.values()
            )
        )
        five_times_pass = peak_signal_to_sensitivity >= 5.0 or (
            arrival_signal_to_sensitivity is not None
            and arrival_signal_to_sensitivity >= 5.0
        )
        robust_task_signal_pass = (
            five_times_pass or stable_arrival_state_contrast
        )
        pair_rows.append(
            {
                "pair_id": pair_id,
                "peak_signal_m": peak_signal,
                "peak_sensitivity_envelope_m": peak_noise,
                "peak_signal_to_sensitivity": peak_signal_to_sensitivity,
                "arrival_signal_s": arrival_signal,
                "arrival_sensitivity_envelope_s": arrival_noise,
                "arrival_signal_to_sensitivity": arrival_signal_to_sensitivity,
                "five_times_sensitivity_pass": five_times_pass,
                "arrival_states_by_variant": arrival_states_by_variant,
                "stable_arrival_state_contrast_pass": (
                    stable_arrival_state_contrast
                ),
                "robust_task_signal_pass": robust_task_signal_pass,
            }
        )
    gate_summary = summarize_sensitivity_gates(
        pair_rows, baseline_smoke_gate_pass=baseline_smoke["smoke_gate_pass"]
    )
    return {
        "pilot_id": CAUSAL_PAIR_PILOT_ID,
        "design_iteration": CAUSAL_PAIR_DESIGN_ITERATION,
        "truth_role": "synthetic_model_generated_not_observation",
        "configurations": {
            "baseline": {"grid_spacing_m": 0.10, "cfl_target": 0.35},
            "refined_grid": {"grid_spacing_m": 0.075, "cfl_target": 0.35},
            "tighter_cfl": {"grid_spacing_m": 0.10, "cfl_target": 0.25},
        },
        "required_signal_to_sensitivity_ratio": 5.0,
        "categorical_sensitivity_rule": (
            "arrival/non-arrival contrast must be identical across baseline, "
            "refined-grid, and tighter-CFL configurations"
        ),
        **gate_summary,
        "baseline_smoke_gate_pass": baseline_smoke["smoke_gate_pass"],
        "scenarios": scenario_rows,
        "pairs": pair_rows,
    }


def summarize_sensitivity_gates(
    pairs: list[dict[str, Any]], *, baseline_smoke_gate_pass: bool
) -> dict[str, Any]:
    """Keep the original continuous gate separate from exploratory categories."""
    if not pairs:
        raise ValueError("Sensitivity gates require at least one pair.")
    continuous_count = sum(bool(row["five_times_sensitivity_pass"]) for row in pairs)
    categorical_count = sum(
        bool(row["stable_arrival_state_contrast_pass"]) for row in pairs
    )
    sensitivity_pass = (
        continuous_count / len(pairs) >= MINIMUM_MEANINGFUL_PAIR_FRACTION
    )
    return {
        "gate_interpretation_version": "2026-12-09",
        "continuous_robust_pair_count": continuous_count,
        "continuous_robust_pair_fraction": continuous_count / len(pairs),
        "robust_pair_count": categorical_count,
        "robust_pair_fraction": categorical_count / len(pairs),
        "sensitivity_gate_pass": sensitivity_pass,
        "g1_final_pass": bool(baseline_smoke_gate_pass and sensitivity_pass),
        "categorical_pilot_pass": bool(
            baseline_smoke_gate_pass
            and categorical_count / len(pairs) >= MINIMUM_MEANINGFUL_PAIR_FRACTION
        ),
        "categorical_rule_status": "exploratory_post_development_amendment",
        "g2_final_pass": None,
    }
