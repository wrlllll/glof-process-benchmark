from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.serialization import write_json  # noqa: E402
from glof_pipeline.shallow_water_2d import (  # noqa: E402
    CartesianGrid2D,
    ShallowWater2DConfig,
)
from glof_pipeline.topographic_shallow_water_2d import (  # noqa: E402
    TopographicShallowWater2DSolver,
)


OUTPUT_DIR = REPO_ROOT / "artifacts" / "solver"
REPORT_PATH = OUTPUT_DIR / "topographic_swe2d_second_order_sanity_v0.4.json"
PANEL_PATH = OUTPUT_DIR / "topographic_swe2d_second_order_comparison_v0.4.png"


def _solver(
    grid: CartesianGrid2D, bed: np.ndarray, spatial_order: int
) -> TopographicShallowWater2DSolver:
    return TopographicShallowWater2DSolver(
        grid,
        bed,
        ShallowWater2DConfig(
            cfl_target=0.35,
            boundary_x="periodic",
            boundary_y="periodic",
            spatial_order=spatial_order,
        ),
    )


def main() -> int:
    grid = CartesianGrid2D(nx=120, ny=60, dx_m=0.05, dy_m=0.05)
    x = grid.x_centers_m[None, :]
    y = grid.y_centers_m[:, None]
    bed = (
        0.20 * np.exp(-((x - 3.2) ** 2 + (y - 1.5) ** 2) / 0.75)
        + 0.06 * np.exp(-((x - 4.8) ** 2) / 0.18)
    )
    still_surface_m = 0.80
    perturbation = 0.035 * np.exp(
        -((x - 1.7) ** 2) / 0.14 - ((y - 1.15) ** 2) / 0.10
    )
    initial_surface = still_surface_m + perturbation

    first = _solver(grid, bed, 1)
    second = _solver(grid, bed, 2)
    rest_initial = second.state_from_free_surface(still_surface_m)
    rest_final, rest_history = second.run(rest_initial, end_time_s=1.0)
    rest_surface = second.free_surface_elevation_m(rest_final)
    _, rest_u, rest_v = second.primitive(rest_final)
    rest_error = float(np.max(np.abs(rest_surface - still_surface_m)))
    rest_speed = float(np.max(np.sqrt(rest_u**2 + rest_v**2)))

    first_initial = first.state_from_free_surface(initial_surface)
    second_initial = second.state_from_free_surface(initial_surface)
    initial_volume = second.diagnostics(second_initial)["water_volume_m3"]
    first_final, first_history = first.run(first_initial, end_time_s=1.5)
    second_final, second_history = second.run(second_initial, end_time_s=1.5)
    first_surface = first.free_surface_elevation_m(first_final)
    second_surface = second.free_surface_elevation_m(second_final)
    first_anomaly = first_surface - still_surface_m
    second_anomaly = second_surface - still_surface_m
    second_volume = second.diagnostics(second_final)["water_volume_m3"]
    second_mass_residual = (second_volume - initial_volume) / initial_volume
    first_peak = float(np.max(np.abs(first_anomaly)))
    second_peak = float(np.max(np.abs(second_anomaly)))
    first_l1 = float(np.mean(np.abs(first_anomaly)))
    second_l1 = float(np.mean(np.abs(second_anomaly)))
    maximum_cfl = max(
        item.get("cfl_fraction", 0.0) for item in second_history
    )
    minimum_depth = min(item["minimum_depth_m"] for item in second_history)
    checks = {
        "second_order_lake_at_rest_surface_error_below_1e_12": rest_error
        <= 1.0e-12,
        "second_order_lake_at_rest_speed_below_1e_12": rest_speed <= 1.0e-12,
        "second_order_periodic_mass_residual_below_1e_12": abs(
            second_mass_residual
        )
        <= 1.0e-12,
        "second_order_cfl_within_target": maximum_cfl
        <= second.config.cfl_target * (1.0 + 1.0e-12),
        "second_order_depth_positive": minimum_depth
        >= second.config.minimum_depth_m,
        "second_order_retains_larger_peak_than_first_order": second_peak
        > first_peak,
        "second_order_solver_id_is_v0_4": second.solver_id
        == "SWE2D_WELL_BALANCED_SURFACE_MUSCL_SSPRK2_WET_V0_4",
    }
    report = {
        "schema_version": "0.4",
        "solver_id": second.solver_id,
        "semantics": (
            "second_order_well_balanced_wet_topographic_numerical_sanity_not_physical_validation"
        ),
        "grid": {
            "nx": grid.nx,
            "ny": grid.ny,
            "dx_m": grid.dx_m,
            "dy_m": grid.dy_m,
        },
        "lake_at_rest": {
            "step_count": rest_final.step,
            "maximum_free_surface_error_m": rest_error,
            "maximum_speed_m_s": rest_speed,
            "maximum_cfl_fraction": max(
                item.get("cfl_fraction", 0.0) for item in rest_history
            ),
        },
        "dynamic_comparison": {
            "end_time_s": 1.5,
            "first_order_step_count": first_final.step,
            "second_order_step_count": second_final.step,
            "first_order_maximum_absolute_anomaly_m": first_peak,
            "second_order_maximum_absolute_anomaly_m": second_peak,
            "first_order_mean_absolute_anomaly_m": first_l1,
            "second_order_mean_absolute_anomaly_m": second_l1,
            "second_order_relative_mass_residual": second_mass_residual,
            "second_order_maximum_cfl_fraction": maximum_cfl,
            "second_order_minimum_depth_m": minimum_depth,
        },
        "quality_checks": checks,
        "all_quality_checks_passed": all(checks.values()),
        "outputs": {
            "comparison_panel": str(PANEL_PATH.relative_to(REPO_ROOT)),
        },
        "claim_boundary": {
            "software_verification": True,
            "well_balanced_lake_at_rest_verified": True,
            "less_diffusive_than_first_order_on_this_synthetic_case": (
                second_peak > first_peak
            ),
            "formal_spatial_order_measured": False,
            "physical_experiment_validation": False,
            "real_bathymetry_used": False,
            "dry_bed_supported": False,
            "friction_supported": False,
        },
    }
    write_json(REPORT_PATH, report)

    extent = [0.0, grid.nx * grid.dx_m, 0.0, grid.ny * grid.dy_m]
    vmax = float(np.max(np.abs(initial_surface - still_surface_m)))
    fig, axes = plt.subplots(2, 2, figsize=(11.0, 7.8), constrained_layout=True)
    bed_image = axes[0, 0].imshow(
        bed,
        origin="lower",
        extent=extent,
        cmap="terrain",
        aspect="auto",
    )
    axes[0, 0].set_title("Bathymetry")
    fig.colorbar(bed_image, ax=axes[0, 0], label="z (m)")
    initial_image = axes[0, 1].imshow(
        initial_surface - still_surface_m,
        origin="lower",
        extent=extent,
        cmap="RdBu_r",
        vmin=-vmax,
        vmax=vmax,
        aspect="auto",
    )
    axes[0, 1].set_title("Initial anomaly")
    fig.colorbar(initial_image, ax=axes[0, 1], label="η−η₀ (m)")
    for ax, field, title in (
        (axes[1, 0], first_anomaly, "v0.3 first-order at 1.5 s"),
        (axes[1, 1], second_anomaly, "v0.4 second-order at 1.5 s"),
    ):
        image = ax.imshow(
            field,
            origin="lower",
            extent=extent,
            cmap="RdBu_r",
            vmin=-vmax,
            vmax=vmax,
            aspect="auto",
        )
        ax.set_title(title)
        fig.colorbar(image, ax=ax, label="η−η₀ (m)")
    for ax in axes.flat:
        ax.set_xlabel("x (m)")
        ax.set_ylabel("y (m)")
    fig.suptitle(
        "Well-balanced topographic SWE2D — first vs second order",
        fontsize=14,
    )
    fig.savefig(PANEL_PATH, dpi=180, metadata={"Software": "glof-process-benchmark"})
    plt.close(fig)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["all_quality_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
