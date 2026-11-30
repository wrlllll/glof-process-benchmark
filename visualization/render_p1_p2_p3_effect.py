from __future__ import annotations

import argparse
import json
import math
import sys
import tempfile
from pathlib import Path

import matplotlib


matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.executor import build_hybrid_p1_p2_p3_pipeline  # noqa: E402
from glof_pipeline.serialization import read_json  # noqa: E402


DEFAULT_SCENARIO = (
    PROJECT_ROOT / "artifacts" / "s1" / "examples" / "scenario_valid_minimal.json"
)
DEFAULT_PNG = (
    PROJECT_ROOT
    / "visualization"
    / "outputs"
    / "p1_p2_p3_effect_overview_v0.1.png"
)
DEFAULT_JSON = (
    PROJECT_ROOT
    / "visualization"
    / "outputs"
    / "p1_p2_p3_effect_summary_v0.1.json"
)


def run_chain(scenario: dict):
    pipeline = build_hybrid_p1_p2_p3_pipeline(
        project_root=PROJECT_ROOT,
        effective_weir_length_m=25.0,
    )
    with tempfile.TemporaryDirectory() as temp_dir:
        return pipeline.run(scenario, output_root=Path(temp_dir), seed=42)


def add_metric_card(fig, x, y, width, height, title, value, detail, color):
    card = FancyBboxPatch(
        (x, y),
        width,
        height,
        boxstyle="round,pad=0.008,rounding_size=0.012",
        transform=fig.transFigure,
        facecolor="#FFFFFF",
        edgecolor="#D9E2EC",
        linewidth=1.1,
        zorder=10,
    )
    fig.patches.append(card)
    fig.text(x + 0.012, y + height - 0.026, title, fontsize=10, color="#52606D", zorder=11)
    fig.text(
        x + 0.012,
        y + 0.030,
        value,
        fontsize=18,
        fontweight="bold",
        color=color,
        zorder=11,
    )
    fig.text(
        x + width - 0.012,
        y + 0.034,
        detail,
        fontsize=8.5,
        color="#7B8794",
        ha="right",
        zorder=11,
    )


def render(scenario: dict, result, output_path: Path, summary_path: Path) -> None:
    p1 = result.stage_results["P1"]
    p2 = result.stage_results["P2"]
    p3 = result.stage_results["P3"]
    if result.status != "succeeded":
        raise RuntimeError("P1-P2-P3 visualization requires a successful chain.")

    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Microsoft YaHei", "SimHei", "DejaVu Sans"],
            "axes.unicode_minus": False,
            "axes.edgecolor": "#CBD2D9",
            "axes.labelcolor": "#52606D",
            "xtick.color": "#7B8794",
            "ytick.color": "#52606D",
        }
    )

    near_height = float(p1.outputs["initial_wave_height_m"])
    near_location = float(p1.outputs["maximum_wave_location_from_impact_m"])
    impulse = float(p1.outputs["impulse_product_parameter"])
    depth = float(scenario["environment"]["lake"]["impact_water_depth_m"])
    distance = float(p2.outputs["impact_to_dam_distance_m"])
    angle = float(p2.outputs["wave_propagation_angle_deg"])
    dam_height = float(p2.outputs["dam_front_wave_height_m"])
    dam_amplitude = float(p2.outputs["dam_front_wave_amplitude_m"])
    arrival = float(p2.outputs["dam_front_arrival_time_s"])
    peak_discharge = float(p3.outputs["overtopping_peak_discharge_m3_s"])
    attenuation_ratio = dam_height / near_height

    lower_distance = max(near_location, 5.0 * depth)
    upper_distance = 30.0 * depth
    distances = np.linspace(lower_distance, upper_distance, 300)
    angle_factor = math.cos(math.radians((2.0 / 3.0) * angle)) ** 2
    heights = (
        1.5
        * impulse ** 0.8
        * angle_factor
        * (distances / depth) ** (-2.0 / 3.0)
        * depth
    )

    level_series = p2.outputs["dam_front_water_level_ts"]
    velocity_series = p2.outputs["dam_front_velocity_ts"]
    discharge_series = p3.outputs["overtopping_discharge_ts"]
    time = np.array([point["time_s"] for point in level_series])
    increments = np.array([point["level_increment_m"] for point in level_series])
    velocities = np.array([point["velocity_m_s"] for point in velocity_series])
    discharge_time = np.array([point["time_s"] for point in discharge_series])
    discharges = np.array([point["discharge_m3_s"] for point in discharge_series])
    freeboard = float(scenario["environment"]["dam"]["freeboard_m"])

    fig = plt.figure(figsize=(16, 10), facecolor="#F5F7FA")
    grid = fig.add_gridspec(
        2,
        2,
        left=0.06,
        right=0.97,
        bottom=0.08,
        top=0.68,
        hspace=0.33,
        wspace=0.22,
    )
    fig.text(
        0.06,
        0.955,
        "P1 → P2 → P3 联动效果",
        fontsize=25,
        fontweight="bold",
        color="#102A43",
    )
    fig.text(
        0.06,
        0.918,
        f"{scenario['scenario_id']} · 三维径向衰减 + solitary-wave 时序闭合 + 宽顶堰漫顶",
        fontsize=11.5,
        color="#627D98",
    )
    fig.text(
        0.967,
        0.945,
        "● P1/P2/P3 运行成功",
        ha="right",
        fontsize=11,
        fontweight="bold",
        color="#168A5B",
    )

    card_y = 0.745
    card_h = 0.115
    card_w = 0.168
    card_gap = 0.015
    card_x = [0.06 + i * (card_w + card_gap) for i in range(5)]
    add_metric_card(fig, card_x[0], card_y, card_w, card_h, "P1 近场最大波高", f"{near_height:.2f} m", "冲击区", "#B44B27")
    add_metric_card(fig, card_x[1], card_y, card_w, card_h, "P2 坝前波高", f"{dam_height:.2f} m", f"{distance:.0f} m 处", "#0B6E99")
    add_metric_card(fig, card_x[2], card_y, card_w, card_h, "波高保留比例", f"{attenuation_ratio:.1%}", "3D 衰减", "#7C3E92")
    add_metric_card(fig, card_x[3], card_y, card_w, card_h, "坝前到达时间", f"{arrival:.2f} s", "参数化估计", "#0B6E99")
    add_metric_card(fig, card_x[4], card_y, card_w, card_h, "P3 峰值漫顶流量", f"{peak_discharge:.2f} m³/s", "低成本估计", "#B44B27")

    ax_decay = fig.add_subplot(grid[0, 0])
    ax_decay.set_facecolor("#FFFFFF")
    ax_decay.plot(distances, heights, color="#177EAA", linewidth=2.6, label="P2 三维径向传播")
    ax_decay.scatter([near_location], [near_height], s=68, color="#B44B27", zorder=5, label="P1 近场最大波")
    ax_decay.scatter([distance], [dam_height], s=68, color="#168A5B", zorder=5, label="坝前点")
    ax_decay.axvline(distance, color="#168A5B", linestyle="--", linewidth=1.2)
    ax_decay.annotate(
        f"坝前 {dam_height:.2f} m",
        (distance, dam_height),
        xytext=(12, 12),
        textcoords="offset points",
        fontsize=9.5,
        color="#168A5B",
        fontweight="bold",
    )
    ax_decay.annotate(
        f"P1 {near_height:.2f} m",
        (near_location, near_height),
        xytext=(12, 5),
        textcoords="offset points",
        fontsize=9.5,
        color="#B44B27",
        fontweight="bold",
    )
    ax_decay.set_title(
        "沿传播路径的波高衰减",
        loc="left",
        fontsize=13,
        fontweight="bold",
        color="#243B53",
        pad=27,
    )
    ax_decay.text(
        0.0,
        1.012,
        "P1 点与 P2 曲线使用不同经验关系；曲线只在传播区和标定距离内有效",
        transform=ax_decay.transAxes,
        fontsize=9,
        color="#627D98",
    )
    ax_decay.set_xlabel("距冲击点距离 r (m)")
    ax_decay.set_ylabel("波高 H (m)")
    ax_decay.set_xlim(lower_distance * 0.9, upper_distance)
    ax_decay.set_ylim(0.0, near_height * 1.18)
    ax_decay.grid(color="#E8EEF3", linewidth=0.8)
    ax_decay.legend(frameon=False, fontsize=8.5)
    ax_decay.spines[["top", "right"]].set_visible(False)

    ax_level = fig.add_subplot(grid[0, 1])
    ax_level.set_facecolor("#FFFFFF")
    ax_level.plot(time, increments, color="#177EAA", linewidth=2.6)
    ax_level.fill_between(time, 0.0, increments, color="#7CC4E4", alpha=0.30)
    ax_level.axhline(freeboard, color="#B44B27", linestyle="--", linewidth=1.4, label=f"坝顶超高 {freeboard:.1f} m")
    ax_level.fill_between(time, freeboard, increments, where=increments > freeboard, color="#E98C6B", alpha=0.48)
    ax_level.axvline(arrival, color="#7C3E92", linestyle=":", linewidth=1.4)
    ax_level.annotate(
        f"峰值/到达 {arrival:.2f} s\n最大增水 {dam_amplitude:.2f} m",
        (arrival, dam_amplitude),
        xytext=(14, 13),
        textcoords="offset points",
        fontsize=9.5,
        color="#7C3E92",
        fontweight="bold",
    )
    ax_level.set_title(
        "P2 坝前水位过程线",
        loc="left",
        fontsize=13,
        fontweight="bold",
        color="#243B53",
        pad=27,
    )
    ax_level.text(
        0.0,
        1.012,
        "sech² 是物理参数化闭合，不是湖盆 CFD 水位记录",
        transform=ax_level.transAxes,
        fontsize=9,
        color="#B44B27",
    )
    ax_level.set_xlabel("触发后时间 (s)")
    ax_level.set_ylabel("相对初始湖面的增水 (m)")
    ax_level.set_ylim(0.0, max(dam_amplitude, freeboard) * 1.28)
    ax_level.grid(color="#E8EEF3", linewidth=0.8)
    ax_level.legend(frameon=False, fontsize=8.5)
    ax_level.spines[["top", "right"]].set_visible(False)

    ax_velocity = fig.add_subplot(grid[1, 0])
    ax_velocity.set_facecolor("#FFFFFF")
    ax_velocity.plot(time, velocities, color="#168A5B", linewidth=2.6)
    ax_velocity.fill_between(time, 0.0, velocities, color="#89C9AE", alpha=0.30)
    peak_velocity_index = int(np.argmax(velocities))
    ax_velocity.scatter([time[peak_velocity_index]], [velocities[peak_velocity_index]], s=55, color="#168A5B", zorder=5)
    ax_velocity.annotate(
        f"峰值 {velocities[peak_velocity_index]:.2f} m/s",
        (time[peak_velocity_index], velocities[peak_velocity_index]),
        xytext=(12, 10),
        textcoords="offset points",
        fontsize=9.5,
        color="#168A5B",
        fontweight="bold",
    )
    ax_velocity.set_title("P2 坝前深度平均速度闭合", loc="left", fontsize=13, fontweight="bold", color="#243B53")
    ax_velocity.set_xlabel("触发后时间 (s)")
    ax_velocity.set_ylabel("速度 u (m/s)")
    ax_velocity.set_ylim(bottom=0.0)
    ax_velocity.grid(color="#E8EEF3", linewidth=0.8)
    ax_velocity.spines[["top", "right"]].set_visible(False)

    ax_discharge = fig.add_subplot(grid[1, 1])
    ax_discharge.set_facecolor("#FFFFFF")
    ax_discharge.plot(discharge_time, discharges, color="#B44B27", linewidth=2.6)
    ax_discharge.fill_between(discharge_time, 0.0, discharges, color="#E98C6B", alpha=0.34)
    ax_discharge.annotate(
        f"峰值 {peak_discharge:.2f} m³/s\n体积 {p3.outputs['overtopping_volume_m3']:.2f} m³",
        (discharge_time[int(np.argmax(discharges))], peak_discharge),
        xytext=(16, -8),
        textcoords="offset points",
        va="top",
        fontsize=9.5,
        color="#B44B27",
        fontweight="bold",
    )
    ax_discharge.set_title("P3 漫顶流量响应", loc="left", fontsize=13, fontweight="bold", color="#243B53")
    ax_discharge.set_xlabel("触发后时间 (s)")
    ax_discharge.set_ylabel("漫顶流量 Q (m³/s)")
    ax_discharge.set_ylim(bottom=0.0)
    ax_discharge.grid(color="#E8EEF3", linewidth=0.8)
    ax_discharge.spines[["top", "right"]].set_visible(False)

    fig.text(
        0.06,
        0.025,
        "定量来源：VAW 211 三维径向传播、VAW 204 solitary-wave 闭合、宽顶堰 P3。输入为合成参数；未解析真实湖盆水深、反射、折射和爬高。",
        fontsize=8.8,
        color="#627D98",
    )
    fig.text(
        0.967,
        0.025,
        "生成脚本：visualization/render_p1_p2_p3_effect.py",
        ha="right",
        fontsize=8.5,
        color="#9AA5B1",
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=180, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)

    summary = {
        "scenario_id": scenario["scenario_id"],
        "scenario_semantics": "synthetic_assumptions_not_site_calibration",
        "pipeline_status": result.status,
        "P1": p1.to_dict(),
        "P2": p2.to_dict(),
        "P3": p3.to_dict(),
        "derived_display_metrics": {
            "wave_height_retention_ratio": attenuation_ratio,
            "attenuation_curve": [
                {"distance_m": round(float(r), 6), "wave_height_m": round(float(h), 6)}
                for r, h in zip(distances, heights)
            ],
        },
    }
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render the P1-P2-P3 effect panel.")
    parser.add_argument("--scenario", type=Path, default=DEFAULT_SCENARIO)
    parser.add_argument("--output", type=Path, default=DEFAULT_PNG)
    parser.add_argument("--summary", type=Path, default=DEFAULT_JSON)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    scenario = read_json(args.scenario)
    result = run_chain(scenario)
    render(scenario, result, args.output, args.summary)
    print(
        json.dumps(
            {
                "status": result.status,
                "png": str(args.output.resolve()),
                "summary": str(args.summary.resolve()),
                "p2_dam_front_wave_height_m": result.stage_results["P2"].outputs[
                    "dam_front_wave_height_m"
                ],
                "p3_peak_discharge_m3_s": result.stage_results["P3"].outputs[
                    "overtopping_peak_discharge_m3_s"
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
