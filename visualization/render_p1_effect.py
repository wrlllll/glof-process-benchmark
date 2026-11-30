from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import matplotlib


matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Polygon  # noqa: E402


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.physics_modules import HellerHagerP1Module  # noqa: E402
from glof_pipeline.types import ModuleResult, PipelineContext, StageStatus  # noqa: E402


DEFAULT_SCENARIO = (
    PROJECT_ROOT / "artifacts" / "s1" / "examples" / "scenario_valid_minimal.json"
)
DEFAULT_PNG = (
    PROJECT_ROOT / "visualization" / "outputs" / "p1_effect_overview_v0.1.png"
)
DEFAULT_JSON = (
    PROJECT_ROOT / "visualization" / "outputs" / "p1_effect_summary_v0.1.json"
)


def evaluate_p1(scenario: dict) -> ModuleResult:
    trigger = scenario["trigger"]
    context = PipelineContext(
        scenario=scenario,
        scenario_id=scenario["scenario_id"],
        run_id="p1_visualization",
        run_dir=PROJECT_ROOT / "visualization" / "outputs",
        seed=0,
        code_version="visualization",
    )
    context.results["P0"] = ModuleResult(
        stage="P0",
        module_id="P0_SCENARIO_INPUT",
        module_version="0.1",
        status=StageStatus.SUCCEEDED,
        outputs={
            "effective_entry_volume_m3": trigger["effective_entry_volume_m3"],
            "entry_velocity_m_s": trigger["entry_velocity_m_s"],
            "entry_angle_deg": trigger["entry_angle_deg"],
        },
    )
    return HellerHagerP1Module().execute(context)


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


def write_summary(path: Path, scenario: dict, result: ModuleResult) -> None:
    summary = {
        "scenario_id": scenario["scenario_id"],
        "scenario_semantics": "synthetic_assumptions_not_site_calibration",
        "module_id": result.module_id,
        "status": result.status.value,
        "inputs_used": result.inputs_used,
        "quantitative_outputs": result.outputs,
        "applicability": result.applicability,
        "uncertainty": result.uncertainty,
        "display_note": (
            "The plotted wave trace is a parameterized reading aid using a_M and T_M; "
            "it is not a solved free-surface time series or a dam-front hydrograph."
        ),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def render(scenario: dict, result: ModuleResult, output_path: Path) -> None:
    if result.status is not StageStatus.SUCCEEDED:
        raise RuntimeError("P1 visualization requires an in-domain successful result.")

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

    outputs = result.outputs
    checks = result.applicability["domain_checks"]
    amplitude = float(outputs["initial_wave_amplitude_m"])
    wave_height = float(outputs["initial_wave_height_m"])
    period = float(outputs["initial_wave_period_s"])
    location = float(outputs["maximum_wave_location_from_impact_m"])
    impulse = float(outputs["impulse_product_parameter"])

    fig = plt.figure(figsize=(16, 10), facecolor="#F5F7FA")
    grid = fig.add_gridspec(
        2,
        2,
        left=0.055,
        right=0.97,
        bottom=0.075,
        top=0.68,
        hspace=0.34,
        wspace=0.24,
        width_ratios=(1.08, 0.92),
    )

    fig.text(
        0.055,
        0.955,
        "P1 初始涌浪效果概览",
        fontsize=25,
        fontweight="bold",
        color="#102A43",
    )
    fig.text(
        0.055,
        0.918,
        f"{scenario['scenario_id']} · Heller–Hager 冲量积方法 · 合成演示参数（非场址标定）",
        fontsize=11.5,
        color="#627D98",
    )
    status_color = "#168A5B"
    fig.text(
        0.967,
        0.945,
        "● 8/8 适用域检查通过",
        ha="right",
        fontsize=11,
        fontweight="bold",
        color=status_color,
    )

    card_y = 0.745
    card_h = 0.115
    card_w = 0.168
    card_gap = 0.015
    card_x = [0.055 + i * (card_w + card_gap) for i in range(5)]
    add_metric_card(fig, card_x[0], card_y, card_w, card_h, "冲量积参数 P", f"{impulse:.3f}", "域内", "#0B6E99")
    add_metric_card(fig, card_x[1], card_y, card_w, card_h, "近场最大波高  H_M", f"{wave_height:.2f} m", "定量输出", "#B44B27")
    add_metric_card(fig, card_x[2], card_y, card_w, card_h, "近场最大振幅  a_M", f"{amplitude:.2f} m", "定量输出", "#B44B27")
    add_metric_card(fig, card_x[3], card_y, card_w, card_h, "特征周期  T_M", f"{period:.2f} s", "低拟合度", "#7C3E92")
    add_metric_card(fig, card_x[4], card_y, card_w, card_h, "最大波位置  x_M", f"{location:.1f} m", "距冲击点", "#0B6E99")

    ax_wave = fig.add_subplot(grid[0, 0])
    ax_wave.set_facecolor("#FFFFFF")
    t = np.linspace(0.0, 2.0 * period, 500)
    eta = amplitude * np.sin(2.0 * math.pi * t / period)
    ax_wave.plot(t, eta, color="#177EAA", linewidth=2.5)
    ax_wave.fill_between(t, 0.0, eta, where=eta >= 0.0, color="#7CC4E4", alpha=0.36)
    ax_wave.fill_between(t, 0.0, eta, where=eta < 0.0, color="#B8D8E8", alpha=0.25)
    crest_t = period / 4.0
    ax_wave.scatter([crest_t], [amplitude], s=52, color="#B44B27", zorder=5)
    ax_wave.annotate(
        f"a_M = {amplitude:.2f} m",
        (crest_t, amplitude),
        xytext=(14, 11),
        textcoords="offset points",
        fontsize=9.5,
        color="#B44B27",
        fontweight="bold",
    )
    ax_wave.axvspan(0.0, period, color="#177EAA", alpha=0.04)
    ax_wave.annotate(
        "T_M",
        xy=(period / 2.0, -amplitude * 1.17),
        ha="center",
        fontsize=10,
        color="#52606D",
    )
    ax_wave.set_title(
        "用 a_M 与 T_M 参数化的波形阅读示意",
        loc="left",
        fontsize=13,
        fontweight="bold",
        color="#243B53",
        pad=27,
    )
    ax_wave.text(
        0.0,
        1.012,
        "形状不是 P1 求解结果，不能作为坝前时序或 P2 边界条件",
        transform=ax_wave.transAxes,
        fontsize=9,
        color="#B44B27",
    )
    ax_wave.set_xlabel("示意时间 (s)")
    ax_wave.set_ylabel("相对静水面 η (m)")
    ax_wave.set_xlim(0.0, 2.0 * period)
    ax_wave.set_ylim(-1.32 * amplitude, 1.32 * amplitude)
    ax_wave.grid(axis="both", color="#E8EEF3", linewidth=0.8)
    ax_wave.spines[["top", "right"]].set_visible(False)

    ax_space = fig.add_subplot(grid[1, 0])
    ax_space.set_facecolor("#FFFFFF")
    xmax = location * 1.85
    ax_space.axhline(0.0, color="#4FA3C7", linewidth=2.0)
    ax_space.fill_between([0.0, xmax], -0.38, 0.0, color="#CFEAF5", alpha=0.65)
    slope = Polygon(
        [[-0.03 * xmax, 0.0], [0.09 * xmax, 0.72], [0.18 * xmax, 0.0]],
        closed=True,
        facecolor="#A67C52",
        edgecolor="#765338",
        linewidth=1.0,
    )
    ax_space.add_patch(slope)
    ax_space.scatter([0.15 * xmax], [0.0], s=62, color="#B44B27", zorder=5)
    ax_space.text(0.15 * xmax, -0.16, "冲击点 x=0", ha="center", fontsize=9.5, color="#B44B27", fontweight="bold")
    x_max_plot = 0.15 * xmax + location
    ax_space.scatter([x_max_plot], [0.0], s=72, color="#0B6E99", zorder=5)
    ax_space.annotate(
        f"近场最大波位置\nx_M = {location:.1f} m",
        (x_max_plot, 0.0),
        xytext=(0, 38),
        textcoords="offset points",
        ha="center",
        fontsize=9.5,
        color="#0B6E99",
        fontweight="bold",
        arrowprops={"arrowstyle": "->", "color": "#0B6E99"},
    )
    ax_space.annotate(
        "P1：冲击区近场",
        xy=(0.15 * xmax + location * 0.5, 0.08),
        xytext=(0.15 * xmax + location * 0.5, 0.32),
        ha="center",
        fontsize=10,
        color="#0B6E99",
        arrowprops={"arrowstyle": "<->", "color": "#0B6E99"},
    )
    ax_space.annotate(
        "P2 尚未物理实现\n跨湖传播 / 三维扩散 / 坝前 η(t)、u(t)",
        xy=(xmax * 0.98, 0.06),
        xytext=(xmax * 0.73, 0.50),
        ha="center",
        fontsize=9,
        color="#7C3E92",
        arrowprops={"arrowstyle": "->", "linestyle": "--", "color": "#7C3E92"},
    )
    ax_space.set_title("空间含义：P1 到哪里结束", loc="left", fontsize=13, fontweight="bold", color="#243B53")
    ax_space.set_xlim(-0.05 * xmax, xmax)
    ax_space.set_ylim(-0.43, 0.85)
    ax_space.set_yticks([])
    ax_space.set_xlabel("距冲击点的示意距离；仅 x_M 为定量值")
    ax_space.spines[["top", "right", "left"]].set_visible(False)

    ax_domain = fig.add_subplot(grid[:, 1])
    ax_domain.set_facecolor("#FFFFFF")
    label_map = {
        "slide_froude_number": "F  冲击 Froude 数",
        "relative_slide_thickness": "S  相对厚度",
        "relative_slide_mass": "M  相对质量",
        "relative_slide_density": "D  相对密度",
        "relative_slide_volume": "V* 相对体积",
        "relative_slide_width": "B* 相对宽度",
        "impulse_product_parameter": "P  冲量积参数",
        "entry_angle_deg": "α  入水角",
    }
    names = list(label_map)
    positions = []
    values_text = []
    in_domain = []
    for name in names:
        check = checks[name]
        lower = float(check.get("minimum", check.get("minimum_exclusive")))
        upper = float(check.get("maximum", check.get("maximum_exclusive")))
        value = float(check["value"])
        positions.append((value - lower) / (upper - lower))
        values_text.append(f"{value:.3g}   [{lower:g}, {upper:g}]")
        in_domain.append(bool(check["in_domain"]))

    y = np.arange(len(names))
    ax_domain.barh(y, np.ones(len(names)), height=0.50, color="#DDEFE7", edgecolor="#B7D9C8")
    colors = ["#168A5B" if ok else "#C0392B" for ok in in_domain]
    ax_domain.scatter(positions, y, s=82, color=colors, edgecolor="#FFFFFF", linewidth=1.2, zorder=4)
    for idx, text_value in enumerate(values_text):
        ax_domain.text(1.035, idx, text_value, va="center", fontsize=8.7, color="#52606D")
    ax_domain.set_yticks(y, [label_map[name] for name in names])
    ax_domain.invert_yaxis()
    ax_domain.set_xlim(-0.02, 1.43)
    ax_domain.set_xticks([0.0, 0.5, 1.0], ["下界", "区间中点", "上界"])
    ax_domain.set_xlabel("在实验标定区间中的相对位置")
    ax_domain.set_title(
        "八项适用域检查",
        loc="left",
        fontsize=13,
        fontweight="bold",
        color="#243B53",
        pad=27,
    )
    ax_domain.text(
        0.0,
        1.012,
        "圆点为当前合成场景；右侧为 当前值 [标定下界, 上界]",
        transform=ax_domain.transAxes,
        fontsize=9,
        color="#627D98",
    )
    ax_domain.grid(axis="x", color="#E8EEF3", linewidth=0.8)
    ax_domain.spines[["top", "right", "left"]].set_visible(False)
    ax_domain.tick_params(axis="y", length=0)

    fig.text(
        0.055,
        0.025,
        "定量来源：Heller–Hager impulse product parameter；输入为合成假设。H_M、a_M、T_M、x_M 仅是近场经验输出，坝前 η(t)、u(t) 由独立 P2 模块生成。",
        fontsize=8.8,
        color="#627D98",
    )
    fig.text(
        0.967,
        0.025,
        "生成脚本：visualization/render_p1_effect.py",
        ha="right",
        fontsize=8.5,
        color="#9AA5B1",
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=180, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render the P1 impulse-wave result panel.")
    parser.add_argument("--scenario", type=Path, default=DEFAULT_SCENARIO)
    parser.add_argument("--output", type=Path, default=DEFAULT_PNG)
    parser.add_argument("--summary", type=Path, default=DEFAULT_JSON)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    scenario = json.loads(args.scenario.read_text(encoding="utf-8"))
    result = evaluate_p1(scenario)
    if result.status is not StageStatus.SUCCEEDED:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
        return 1
    render(scenario, result, args.output)
    write_summary(args.summary, scenario, result)
    print(
        json.dumps(
            {
                "status": result.status.value,
                "png": str(args.output.resolve()),
                "summary": str(args.summary.resolve()),
                "impulse_product_parameter": result.outputs["impulse_product_parameter"],
                "maximum_wave_height_m": result.outputs["initial_wave_height_m"],
                "maximum_wave_location_from_impact_m": result.outputs[
                    "maximum_wave_location_from_impact_m"
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
