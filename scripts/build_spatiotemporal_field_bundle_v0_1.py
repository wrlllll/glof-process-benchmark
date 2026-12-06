from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.shallow_water_2d import (  # noqa: E402
    CartesianGrid2D,
    ShallowWater2DConfig,
)
from glof_pipeline.spatiotemporal_field import (  # noqa: E402
    export_spatiotemporal_field_bundle,
    sample_output_states,
)
from glof_pipeline.topographic_shallow_water_2d import (  # noqa: E402
    TopographicShallowWater2DSolver,
)


OUTPUT_DIR = REPO_ROOT / "artifacts" / "solver" / "field_bundle_v0.1"
BUNDLE_ID = "synthetic_topographic_wave_v0_1"
QUICKLOOK_PATH = OUTPUT_DIR / f"{BUNDLE_ID}_quicklook.png"
FRAMES_PATH = OUTPUT_DIR / f"{BUNDLE_ID}_frame_strip.png"


def _git_revision() -> str:
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip() + "+R030_worktree"


def _build_solver_case() -> tuple[
    TopographicShallowWater2DSolver, np.ndarray, float
]:
    grid = CartesianGrid2D(nx=120, ny=60, dx_m=0.05, dy_m=0.05)
    x = grid.x_centers_m[None, :]
    y = grid.y_centers_m[:, None]
    bed = (
        0.20 * np.exp(-((x - 3.2) ** 2 + (y - 1.5) ** 2) / 0.75)
        + 0.06 * np.exp(-((x - 4.8) ** 2) / 0.18)
    )
    equilibrium_surface_m = 0.80
    perturbation = 0.035 * np.exp(
        -((x - 1.7) ** 2) / 0.14 - ((y - 1.15) ** 2) / 0.10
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
    return solver, equilibrium_surface_m + perturbation, equilibrium_surface_m


def _render_quicklooks(
    context_path: Path,
    trajectory_path: Path,
    targets_path: Path,
) -> None:
    with np.load(context_path) as context, np.load(trajectory_path) as trajectory, np.load(
        targets_path
    ) as targets:
        bed = context["bed_elevation_m"]
        times = trajectory["time_s"]
        surface = trajectory["surface_elevation_m"]
        equilibrium = context["equilibrium_surface_m"]
        maximum_anomaly = targets["maximum_absolute_surface_anomaly_m"]
        maximum_speed = targets["maximum_speed_m_s"]
        arrival_time = np.ma.masked_invalid(targets["arrival_time_s"])
        extent = [0.0, 6.0, 0.0, 3.0]

        fig, axes = plt.subplots(2, 2, figsize=(11.2, 7.8), constrained_layout=True)
        panels = (
            (axes[0, 0], bed, "terrain", "Bed elevation", "m"),
            (
                axes[0, 1],
                maximum_anomaly,
                "magma",
                "Maximum |surface anomaly|",
                "m",
            ),
            (axes[1, 0], maximum_speed, "viridis", "Maximum speed", "m/s"),
            (axes[1, 1], arrival_time, "plasma", "Arrival time (1 mm threshold)", "s"),
        )
        for ax, field, cmap, title, unit in panels:
            image = ax.imshow(field, origin="lower", extent=extent, cmap=cmap, aspect="auto")
            ax.set_title(title)
            ax.set_xlabel("x (m)")
            ax.set_ylabel("y (m)")
            fig.colorbar(image, ax=ax, label=unit)
        fig.suptitle("Synthetic topographic SWE2D field targets — not observations", fontsize=14)
        fig.savefig(QUICKLOOK_PATH, dpi=180, metadata={"Software": "glof-process-benchmark"})
        plt.close(fig)

        indices = np.linspace(0, len(times) - 1, 6, dtype=int)
        anomaly = surface - equilibrium[None, ...]
        scale = float(np.max(np.abs(anomaly)))
        fig, axes = plt.subplots(2, 3, figsize=(12.2, 6.4), constrained_layout=True)
        for ax, index in zip(axes.flat, indices, strict=True):
            image = ax.imshow(
                anomaly[index],
                origin="lower",
                extent=extent,
                cmap="RdBu_r",
                vmin=-scale,
                vmax=scale,
                aspect="auto",
            )
            ax.set_title(f"t = {times[index]:.2f} s")
            ax.set_xlabel("x (m)")
            ax.set_ylabel("y (m)")
        fig.colorbar(image, ax=axes, label="surface anomaly (m)", shrink=0.88)
        fig.suptitle("31-frame simulated trajectory — six fixed-scale views", fontsize=14)
        fig.savefig(FRAMES_PATH, dpi=180, metadata={"Software": "glof-process-benchmark"})
        plt.close(fig)


def main() -> int:
    solver, initial_surface, equilibrium_surface_m = _build_solver_case()
    initial = solver.state_from_free_surface(initial_surface)
    output_times = np.linspace(0.0, 1.5, 31)
    states, diagnostics = sample_output_states(solver, initial, output_times)
    bundle = export_spatiotemporal_field_bundle(
        solver,
        states,
        OUTPUT_DIR,
        bundle_id=BUNDLE_ID,
        scenario_id="synthetic_topographic_wave",
        equilibrium_surface_m=equilibrium_surface_m,
        arrival_threshold_m=0.001,
        diagnostics=diagnostics,
        code_revision=_git_revision(),
    )
    _render_quicklooks(
        bundle.context_path,
        bundle.trajectory_path,
        bundle.targets_path,
    )
    summary = {
        "manifest": str(bundle.manifest_path.relative_to(REPO_ROOT)),
        "context": str(bundle.context_path.relative_to(REPO_ROOT)),
        "trajectory": str(bundle.trajectory_path.relative_to(REPO_ROOT)),
        "targets": str(bundle.targets_path.relative_to(REPO_ROOT)),
        "quicklook": str(QUICKLOOK_PATH.relative_to(REPO_ROOT)),
        "frame_strip": str(FRAMES_PATH.relative_to(REPO_ROOT)),
        "quality": bundle.manifest["quality"],
        "claim_boundary": bundle.manifest["claim_boundary"],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
