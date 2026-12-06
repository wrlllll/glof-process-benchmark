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

from glof_pipeline.solver_evaluation import (  # noqa: E402
    BULLARD_PROBE_DISTANCES_M,
    load_bullard_probe_window,
)


SOLVER_DIR = REPO_ROOT / "artifacts" / "solver"
CONVERGENCE_PATH = SOLVER_DIR / "swe2d_convergence_v0.2.json"
SECOND_ORDER_PATH = SOLVER_DIR / "bullard_swe2d_second_order_diagnostic_v0.2.json"
FIRST_ORDER_PATH = SOLVER_DIR / "bullard_swe2d_diagnostic_v0.1.json"
RADIAL_PATH = REPO_ROOT / "artifacts" / "validation" / "p2_bullard_2019_results_v0.1.json"
RAW_DIR = REPO_ROOT / "data" / "raw" / "validation" / "bullard_2019"


def _load(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def _baseline_correct(time_s: np.ndarray, signal_m: np.ndarray) -> np.ndarray:
    mask = (time_s >= -1.0) & (time_s < 0.0)
    return signal_m - float(np.mean(signal_m[mask]))


def plot_convergence() -> Path:
    report = _load(CONVERGENCE_PATH)
    fig, ax = plt.subplots(figsize=(7.2, 4.6), constrained_layout=True)
    for order, marker, label in (
        (1, "o", "1st-order Rusanov"),
        (2, "s", "2nd-order MUSCL-SSPRK2"),
    ):
        records = [
            item for item in report["records"] if item["spatial_order"] == order
        ]
        ax.plot(
            [item["dx_m"] for item in records],
            [100.0 * item["metrics"]["mape"] for item in records],
            marker=marker,
            linewidth=2.0,
            label=label,
        )
    ax.set_xscale("log", base=2)
    ax.invert_xaxis()
    ax.set_xlabel("Grid spacing dx (m) — finer →")
    ax.set_ylabel("Amplitude MAPE across P2–P7 (%)")
    ax.set_title("Bullard H45/V03 development convergence")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(frameon=False)
    ax.text(
        0.01,
        0.02,
        "Development diagnostic; not independent validation",
        transform=ax.transAxes,
        fontsize=8,
        color="#555555",
    )
    output = SOLVER_DIR / "swe2d_convergence_v0.2.png"
    fig.savefig(output, dpi=180, metadata={"Software": "glof-process-benchmark"})
    plt.close(fig)
    return output


def plot_h45_timeseries() -> Path:
    report = _load(SECOND_ORDER_PATH)
    run = next(
        item for item in report["runs"] if item["source_filename"] == "WOW_h45_03m3.tab"
    )
    probes = ("P2", "P3", "P4", "P5", "P6", "P7")
    raw = load_bullard_probe_window(
        RAW_DIR / run["source_filename"],
        end_time_s=float(run["time"]["end_time_s"]) + 0.05,
        probes=probes,
    )
    measured_time = raw["time_s"]
    solver_time = np.asarray(run["trace"]["time_s"], dtype=float)
    predictions = {item["target_probe"]: item for item in run["predictions"]}
    fig, axes = plt.subplots(
        3, 2, figsize=(10.5, 8.0), sharex=True, constrained_layout=True
    )
    for ax, probe in zip(axes.flat, probes):
        measured = _baseline_correct(measured_time, raw[probe])
        simulated = np.asarray(run["trace"]["elevation_m"][probe], dtype=float)
        window = predictions[probe]["scoring_window_s"]
        ax.axvspan(window[0], window[1], color="#efefef", zorder=0)
        ax.plot(
            measured_time,
            measured,
            color="#222222",
            linewidth=1.0,
            label="Measured",
        )
        ax.plot(
            solver_time,
            simulated,
            color="#d55e00",
            linewidth=1.6,
            label="SWE2D v0.2",
        )
        ax.axhline(0.0, color="#999999", linewidth=0.6)
        ax.set_title(f"{probe}  x={BULLARD_PROBE_DISTANCES_M[probe]:.1f} m")
        ax.set_ylabel("Elevation (m)")
        ax.grid(True, alpha=0.18)
    axes[-1, 0].set_xlabel("Experiment time (s)")
    axes[-1, 1].set_xlabel("Experiment time (s)")
    axes[0, 0].legend(frameon=False, loc="upper right")
    fig.suptitle(
        "Measured vs boundary-conditioned SWE2D — Bullard H45/V03",
        fontsize=13,
    )
    output = SOLVER_DIR / "bullard_h45_v03_timeseries_v0.2.png"
    fig.savefig(output, dpi=180, metadata={"Software": "glof-process-benchmark"})
    plt.close(fig)
    return output


def plot_amplitude_comparison() -> Path:
    second = _load(SECOND_ORDER_PATH)
    first = _load(FIRST_ORDER_PATH)
    radial = _load(RADIAL_PATH)
    first_map = {
        item["case_id"]: item for run in first["runs"] for item in run["predictions"]
    }
    radial_map = {item["case_id"]: item for item in radial["predictions"]}
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 7.5), constrained_layout=True)
    for ax, run in zip(axes.flat, second["runs"]):
        predictions = sorted(
            run["predictions"], key=lambda item: BULLARD_PROBE_DISTANCES_M[item["target_probe"]]
        )
        x = [BULLARD_PROBE_DISTANCES_M[item["target_probe"]] for item in predictions]
        ax.plot(
            x,
            [item["observed_amplitude_m"] for item in predictions],
            "o-",
            color="#222222",
            label="Measured",
        )
        ax.plot(
            x,
            [radial_map[item["case_id"]]["predicted_amplitude_m"] for item in predictions],
            "^-",
            color="#0072b2",
            label="Radial v0.1",
        )
        ax.plot(
            x,
            [first_map[item["case_id"]]["predicted_amplitude_m"] for item in predictions],
            "s--",
            color="#999999",
            label="SWE2D 1st order",
        )
        ax.plot(
            x,
            [item["predicted_amplitude_m"] for item in predictions],
            "D-",
            color="#d55e00",
            label="SWE2D 2nd order",
        )
        ax.set_title(run["source_filename"].removeprefix("WOW_").removesuffix(".tab"))
        ax.set_xlabel("Probe distance x (m)")
        ax.set_ylabel("Direct-wave amplitude (m)")
        ax.grid(True, alpha=0.2)
    axes[0, 0].legend(frameon=False, fontsize=8)
    fig.suptitle("Frozen 24-target development comparison", fontsize=13)
    output = SOLVER_DIR / "bullard_amplitude_comparison_v0.2.png"
    fig.savefig(output, dpi=180, metadata={"Software": "glof-process-benchmark"})
    plt.close(fig)
    return output


def main() -> int:
    outputs = [plot_convergence(), plot_h45_timeseries(), plot_amplitude_comparison()]
    print(json.dumps([str(path.relative_to(REPO_ROOT)) for path in outputs], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
