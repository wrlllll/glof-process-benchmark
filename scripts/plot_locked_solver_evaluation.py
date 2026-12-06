from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


REPO_ROOT = Path(__file__).resolve().parents[1]
SOLVER_DIR = REPO_ROOT / "artifacts" / "solver"
LOCKED_PATH = SOLVER_DIR / "bullard_swe2d_locked_all41_v0.2.json"
RADIAL_PATH = REPO_ROOT / "artifacts" / "validation" / "p2_bullard_2019_results_v0.1.json"
OUTPUT_PATH = SOLVER_DIR / "bullard_all41_locked_overview_v0.2.png"
PROBES = ("P2", "P3", "P4", "P5", "P6", "P7")
DISTANCES_M = {"P2": 3.1, "P3": 6.0, "P4": 8.8, "P5": 11.3, "P6": 16.8, "P7": 22.0}


def main() -> int:
    locked = json.loads(LOCKED_PATH.read_text(encoding="utf-8"))
    radial = json.loads(RADIAL_PATH.read_text(encoding="utf-8"))
    predictions = [item for run in locked["runs"] for item in run["predictions"]]
    colors = dict(zip(PROBES, plt.cm.viridis(np.linspace(0.08, 0.92, len(PROBES)))))

    fig, axes = plt.subplots(2, 2, figsize=(11.5, 8.6), constrained_layout=True)
    scatter = axes[0, 0]
    maximum = max(
        max(item["observed_amplitude_m"] for item in predictions),
        max(item["predicted_amplitude_m"] for item in predictions),
    )
    for probe in PROBES:
        subset = [item for item in predictions if item["target_probe"] == probe]
        scatter.scatter(
            [item["observed_amplitude_m"] for item in subset],
            [item["predicted_amplitude_m"] for item in subset],
            s=24,
            alpha=0.78,
            color=colors[probe],
            label=probe,
        )
    scatter.plot([0, maximum], [0, maximum], "--", color="#333333", linewidth=1.2)
    scatter.set_xlabel("Measured amplitude (m)")
    scatter.set_ylabel("SWE2D v0.2 amplitude (m)")
    scatter.set_title("246 locked predictions")
    scatter.grid(True, alpha=0.2)
    scatter.legend(frameon=False, ncol=2, fontsize=8)

    amplitude = axes[0, 1]
    index = np.arange(len(PROBES))
    width = 0.36
    swe_mape = [
        100.0 * locked["metrics"]["swe2d_by_target_probe"][probe]["mape"]
        for probe in PROBES
    ]
    radial_mape = [
        100.0 * radial["metrics"]["by_target_probe"][probe]["mape"]
        for probe in PROBES
    ]
    amplitude.bar(index - width / 2, radial_mape, width, color="#0072b2", label="Radial v0.1")
    amplitude.bar(index + width / 2, swe_mape, width, color="#d55e00", label="SWE2D v0.2")
    amplitude.set_xticks(index, PROBES)
    amplitude.set_ylabel("Amplitude MAPE (%)")
    amplitude.set_title("Error by downstream probe")
    amplitude.grid(True, axis="y", alpha=0.2)
    amplitude.legend(frameon=False)

    timing = axes[1, 0]
    timing_mae = [
        locked["timing_metrics"]["swe2d_by_target_probe"][probe]["mae_s"]
        for probe in PROBES
    ]
    timing.plot(
        [DISTANCES_M[probe] for probe in PROBES],
        timing_mae,
        "o-",
        color="#009e73",
        linewidth=2.0,
    )
    timing.axhline(1.0, color="#777777", linestyle="--", linewidth=1.0, label="1 s gate")
    timing.set_xlabel("Probe distance x (m)")
    timing.set_ylabel("Peak-time MAE (s)")
    timing.set_title("Arrival timing remains within 1 s")
    timing.grid(True, alpha=0.2)
    timing.legend(frameon=False)

    signed = axes[1, 1]
    error_groups = [
        [item["signed_error_m"] for item in predictions if item["target_probe"] == probe]
        for probe in PROBES
    ]
    box = signed.boxplot(
        error_groups,
        tick_labels=PROBES,
        patch_artist=True,
        showfliers=True,
    )
    for patch, probe in zip(box["boxes"], PROBES):
        patch.set_facecolor(colors[probe])
        patch.set_alpha(0.7)
    signed.axhline(0.0, color="#333333", linewidth=1.0)
    signed.set_ylabel("Predicted − measured amplitude (m)")
    signed.set_title("Residual underprediction grows downstream")
    signed.grid(True, axis="y", alpha=0.2)

    fig.suptitle(
        "Frozen SWE2D v0.2 on all 41 Bullard runs — known-dataset evaluation",
        fontsize=14,
    )
    fig.text(
        0.5,
        0.002,
        "Model frozen at a16afe6; not fully independent external validation",
        ha="center",
        fontsize=8,
        color="#555555",
    )
    fig.savefig(OUTPUT_PATH, dpi=180, metadata={"Software": "glof-process-benchmark"})
    plt.close(fig)
    print(str(OUTPUT_PATH.relative_to(REPO_ROOT)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
