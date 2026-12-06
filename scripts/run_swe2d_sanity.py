from __future__ import annotations

import json
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.serialization import write_json  # noqa: E402
from glof_pipeline.shallow_water_2d import (  # noqa: E402
    CartesianGrid2D,
    ShallowWater2DConfig,
    ShallowWater2DSolver,
)


OUTPUT = REPO_ROOT / "artifacts" / "solver" / "swe2d_sanity_v0.1.json"


def main() -> int:
    grid = CartesianGrid2D(nx=80, ny=12, dx_m=0.10, dy_m=0.10)
    config = ShallowWater2DConfig(
        cfl_target=0.35,
        boundary_x="periodic",
        boundary_y="reflective",
    )
    solver = ShallowWater2DSolver(grid, config)

    still_initial = solver.state_from_primitive(0.50)
    still_final, still_history = solver.run(still_initial, end_time_s=1.0)
    still_depth, still_u, still_v = solver.primitive(still_final)
    still_max_deviation = float(abs(still_depth - 0.50).max())
    still_max_speed = float((still_u**2 + still_v**2).max() ** 0.5)

    wave_initial = solver.right_going_gaussian_state(
        still_water_depth_m=0.50,
        amplitude_m=0.05,
        center_x_m=2.0,
        sigma_x_m=0.35,
    )
    initial_diagnostic = solver.diagnostics(wave_initial)
    wave_final, wave_history = solver.run(wave_initial, end_time_s=2.0)
    final_diagnostic = solver.diagnostics(wave_final)
    relative_mass_residual = (
        final_diagnostic["water_volume_m3"]
        - initial_diagnostic["water_volume_m3"]
    ) / initial_diagnostic["water_volume_m3"]

    checks = {
        "still_water_depth_preserved": still_max_deviation <= 1.0e-14,
        "still_water_velocity_preserved": still_max_speed <= 1.0e-14,
        "periodic_wave_mass_relative_residual_below_1e_12": abs(
            relative_mass_residual
        )
        <= 1.0e-12,
        "all_reported_cfl_values_within_target": all(
            item.get("cfl_fraction", 0.0) <= config.cfl_target * (1.0 + 1.0e-12)
            for item in wave_history
        ),
        "depth_remained_positive": min(
            item["minimum_depth_m"] for item in wave_history
        )
        >= config.minimum_depth_m,
        "wave_evolved": solver.state_sha256(wave_initial)
        != solver.state_sha256(wave_final),
    }
    report = {
        "schema_version": "0.1",
        "solver_id": solver.solver_id,
        "semantics": "flat_bed_wet_only_2d_shallow_water_numerical_sanity_not_physical_validation",
        "grid": {
            "nx": grid.nx,
            "ny": grid.ny,
            "dx_m": grid.dx_m,
            "dy_m": grid.dy_m,
        },
        "config": {
            "gravity_m_s2": config.gravity_m_s2,
            "cfl_target": config.cfl_target,
            "boundary_x": config.boundary_x,
            "boundary_y": config.boundary_y,
            "minimum_depth_m": config.minimum_depth_m,
        },
        "still_water": {
            "step_count": still_final.step,
            "maximum_depth_deviation_m": still_max_deviation,
            "maximum_speed_m_s": still_max_speed,
            "final_state_sha256": solver.state_sha256(still_final),
        },
        "periodic_gaussian_wave": {
            "step_count": wave_final.step,
            "initial_water_volume_m3": initial_diagnostic["water_volume_m3"],
            "final_water_volume_m3": final_diagnostic["water_volume_m3"],
            "relative_mass_residual": relative_mass_residual,
            "initial_maximum_depth_m": initial_diagnostic["maximum_depth_m"],
            "final_maximum_depth_m": final_diagnostic["maximum_depth_m"],
            "maximum_cfl_fraction": max(
                item.get("cfl_fraction", 0.0) for item in wave_history
            ),
            "initial_state_sha256": solver.state_sha256(wave_initial),
            "final_state_sha256": solver.state_sha256(wave_final),
        },
        "quality_checks": checks,
        "all_quality_checks_passed": all(checks.values()),
        "claim_boundary": {
            "software_verification": True,
            "physical_experiment_validation": False,
            "bathymetry_supported": False,
            "dry_bed_supported": False,
            "dispersion_supported": False,
            "erosion_supported": False,
        },
    }
    write_json(OUTPUT, report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["all_quality_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
