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

from glof_pipeline.bathymetry_intake import (  # noqa: E402
    BathymetryGridSpec,
    build_relative_bathymetry_grid,
)
from glof_pipeline.serialization import write_json  # noqa: E402


SOURCE_PATH = (
    REPO_ROOT
    / "data"
    / "raw"
    / "tsho_rolpa"
    / "topobathymetry"
    / "Bathymetry_TSHO_ROLPA_16MAY.csv"
)
OUTPUT_PATH = (
    REPO_ROOT / "artifacts" / "s7" / "tsho_rolpa_relative_bathymetry_grid_v0.1.json"
)
PANEL_PATH = (
    REPO_ROOT / "artifacts" / "s7" / "tsho_rolpa_relative_bathymetry_grid_v0.1.png"
)


def main() -> int:
    report = build_relative_bathymetry_grid(
        SOURCE_PATH,
        spec=BathymetryGridSpec(
            cell_size_m=50.0,
            inverse_distance_neighbor_count=8,
            inverse_distance_power=2.0,
            maximum_nearest_point_distance_m=150.0,
        ),
    )
    write_json(OUTPUT_PATH, report)
    grid = np.asarray(
        [
            [np.nan if value is None else value for value in row]
            for row in report["grid"]["relative_bed_value_m"]
        ],
        dtype=float,
    )
    x = np.asarray(report["grid"]["x_centers_m"], dtype=float)
    y = np.asarray(report["grid"]["y_centers_m"], dtype=float)
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), constrained_layout=True)
    image = axes[0].imshow(
        grid,
        origin="lower",
        extent=[x.min(), x.max(), y.min(), y.max()],
        cmap="viridis",
        aspect="equal",
    )
    axes[0].set_title("2019 measured relative bathymetry — 50 m IDW grid")
    axes[0].set_xlabel("Easting (m), EPSG:32645")
    axes[0].set_ylabel("Northing (m)")
    fig.colorbar(image, ax=axes[0], label="Relative Elev(m) field")
    valid = np.isfinite(grid)
    axes[1].hist(grid[valid], bins=35, color="#2a9d8f", alpha=0.85)
    axes[1].axvline(0.0, color="#333333", linestyle="--", linewidth=1.2)
    axes[1].set_title("Interpolated relative-value distribution")
    axes[1].set_xlabel("Relative Elev(m) field")
    axes[1].set_ylabel("Grid-cell count")
    axes[1].grid(True, axis="y", alpha=0.2)
    fig.suptitle(
        "Tsho Rolpa bathymetry intake — vertical datum unresolved, solver_ready=false",
        fontsize=13,
    )
    fig.savefig(PANEL_PATH, dpi=180, metadata={"Software": "glof-process-benchmark"})
    plt.close(fig)
    print(
        json.dumps(
            {
                "output": str(OUTPUT_PATH.relative_to(REPO_ROOT)),
                "panel": str(PANEL_PATH.relative_to(REPO_ROOT)),
                "all_quality_checks_passed": report["all_quality_checks_passed"],
                "solver_ready": report["solver_readiness"]["ready"],
                "grid": {
                    "nx": report["grid"]["nx"],
                    "ny": report["grid"]["ny"],
                    "valid_cell_fraction": report["interpolation"][
                        "valid_cell_fraction"
                    ],
                },
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if report["all_quality_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
