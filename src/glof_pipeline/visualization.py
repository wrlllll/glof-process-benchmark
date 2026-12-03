from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from .serialization import content_hash, write_json


GRAVITY_M_S2 = 9.81
STAGES = ("P0", "P1", "P2", "P3", "P4")


class VisualizationDataError(ValueError):
    """Raised when executed scenarios cannot form a synchronized viewer."""


def _stage_map(scenario: dict[str, Any]) -> dict[str, dict[str, Any]]:
    stages = {
        result["stage"]: result for result in scenario.get("process_results", [])
    }
    missing = [stage for stage in STAGES if stage not in stages]
    if missing:
        raise VisualizationDataError(
            f"Scenario {scenario.get('scenario_id')} is missing stages: {missing}"
        )
    return stages


def _module_map(scenario: dict[str, Any]) -> dict[str, dict[str, Any]]:
    modules = {
        module["stage"]: module
        for module in scenario.get("workflow", {}).get("modules", [])
    }
    missing = [stage for stage in STAGES if stage not in modules]
    if missing:
        raise VisualizationDataError(
            f"Scenario {scenario.get('scenario_id')} is missing workflow modules: "
            f"{missing}"
        )
    return modules


def _series_times(series: list[dict[str, Any]]) -> list[float]:
    return [float(point["time_s"]) for point in series]


def _assert_time_axis(
    reference: list[float],
    candidate: list[dict[str, Any]],
    *,
    label: str,
) -> None:
    candidate_times = _series_times(candidate)
    if len(reference) != len(candidate_times) or any(
        not math.isclose(left, right, abs_tol=1e-9)
        for left, right in zip(reference, candidate_times)
    ):
        raise VisualizationDataError(f"Time axis mismatch for {label}.")


def _prepare_scenario(
    scenario: dict[str, Any],
    *,
    source_uri: str,
    provenance_key: str,
) -> dict[str, Any]:
    stages = _stage_map(scenario)
    modules = _module_map(scenario)
    level_series = stages["P2"]["outputs"]["dam_front_water_level_ts"]
    velocity_series = stages["P2"]["outputs"]["dam_front_velocity_ts"]
    discharge_series = stages["P3"]["outputs"]["overtopping_discharge_ts"]
    if not level_series:
        raise VisualizationDataError("P2 water-level series is empty.")
    times = _series_times(level_series)
    if any(right <= left for left, right in zip(times, times[1:])):
        raise VisualizationDataError("P2 time axis must be strictly increasing.")
    _assert_time_axis(times, velocity_series, label="P2 velocity")
    _assert_time_axis(times, discharge_series, label="P3 discharge")

    erosion_series = stages["P4"]["outputs"].get("erosion_response_ts", [])
    if erosion_series:
        _assert_time_axis(times, erosion_series, label="P4 erosion")
    else:
        erosion_series = [
            {
                "time_s": time_s,
                "bed_shear_stress_lower_pa": 0.0,
                "bed_shear_stress_upper_pa": 0.0,
                "cumulative_erosion_lower_m": 0.0,
                "cumulative_erosion_upper_m": 0.0,
                "signed_overtopping_depth_m": 0.0,
            }
            for time_s in times
        ]

    return {
        "scenario": scenario,
        "stages": stages,
        "modules": modules,
        "times": times,
        "levels": level_series,
        "velocities": velocity_series,
        "discharges": discharge_series,
        "erosion": erosion_series,
        "source_uri": source_uri,
        "provenance_key": provenance_key,
    }


def _stage_state(
    stage: str,
    *,
    time_s: float,
    arrival_s: float,
    level_increment_m: float,
    discharge_m3_s: float,
    cumulative_erosion_m: float,
    p4_status: str,
) -> str:
    if stage == "P0":
        return "boundary_ready"
    if stage == "P1":
        return "wave_generated"
    if stage == "P2":
        if time_s < arrival_s:
            return "wave_propagating"
        if level_increment_m > 1e-4:
            return "dam_front_response"
        return "post_wave"
    if stage == "P3":
        return "overtopping" if discharge_m3_s > 1e-12 else "no_overtopping"
    if p4_status == "not_applicable":
        return "not_applicable"
    if discharge_m3_s > 1e-12 and cumulative_erosion_m > 0.0:
        return "eroding"
    if cumulative_erosion_m > 0.0:
        return "accumulated_erosion"
    return "no_erosion"


def _process_phase(
    *,
    time_s: float,
    arrival_s: float,
    discharge_m3_s: float,
    cumulative_erosion_m: float,
) -> str:
    if time_s < arrival_s:
        return "wave_propagation"
    if discharge_m3_s > 1e-12 and cumulative_erosion_m > 0.0:
        return "overtopping_and_erosion"
    if discharge_m3_s > 1e-12:
        return "overtopping"
    return "dam_front_response"


def _scenario_frame(prepared: dict[str, Any], index: int) -> dict[str, Any]:
    scenario = prepared["scenario"]
    stages = prepared["stages"]
    level = prepared["levels"][index]
    velocity = prepared["velocities"][index]
    discharge = prepared["discharges"][index]
    erosion = prepared["erosion"][index]
    time_s = float(level["time_s"])
    p1 = stages["P1"]["outputs"]
    p2 = stages["P2"]["outputs"]
    p3 = stages["P3"]["outputs"]
    p4 = stages["P4"]["outputs"]
    crest = float(scenario["environment"]["dam"]["crest_elevation_m"])
    lake_surface = float(scenario["environment"]["lake"]["surface_elevation_m"])
    water_level = float(level["water_level_elevation_m"])
    level_increment = float(level["level_increment_m"])
    velocity_m_s = float(velocity["velocity_m_s"])
    discharge_m3_s = float(discharge["discharge_m3_s"])
    overtopping_depth = float(discharge.get("overtopping_depth_m", 0.0))
    erosion_lower = float(erosion["cumulative_erosion_lower_m"])
    erosion_upper = float(erosion["cumulative_erosion_upper_m"])
    shear_lower = float(erosion["bed_shear_stress_lower_pa"])
    shear_upper = float(erosion["bed_shear_stress_upper_pa"])
    arrival = float(p2["dam_front_arrival_time_s"])
    path_progress = min(max(time_s / arrival, 0.0), 1.0) if arrival > 0 else 1.0
    p4_status = stages["P4"]["status"]

    stage_states = {
        stage: _stage_state(
            stage,
            time_s=time_s,
            arrival_s=arrival,
            level_increment_m=level_increment,
            discharge_m3_s=discharge_m3_s,
            cumulative_erosion_m=erosion_upper,
            p4_status=p4_status,
        )
        for stage in STAGES
    }
    return {
        "scenario_id": scenario["scenario_id"],
        "scenario_type": scenario["scenario_type"],
        "process_phase": _process_phase(
            time_s=time_s,
            arrival_s=arrival,
            discharge_m3_s=discharge_m3_s,
            cumulative_erosion_m=erosion_upper,
        ),
        "stage_states": stage_states,
        "geometry": {
            "lake_surface_elevation_m": lake_surface,
            "dam_crest_elevation_m": crest,
            "dam_freeboard_m": float(
                scenario["environment"]["dam"]["freeboard_m"]
            ),
            "impact_to_dam_distance_m": float(
                scenario["environment"]["dam"]["impact_to_dam_distance_m"]
            ),
            "wave_path_progress_fraction": path_progress,
        },
        "instantaneous": {
            "dam_front_water_level_elevation_m": water_level,
            "dam_front_level_increment_m": level_increment,
            "dam_front_level_relative_to_crest_m": water_level - crest,
            "dam_front_velocity_m_s": velocity_m_s,
            "overtopping_energy_head_m": overtopping_depth,
            "overtopping_discharge_m3_s": discharge_m3_s,
            "cumulative_erosion_lower_m": erosion_lower,
            "cumulative_erosion_upper_m": erosion_upper,
            "bed_shear_stress_lower_pa": shear_lower,
            "bed_shear_stress_upper_pa": shear_upper,
        },
        "event_summary": {
            "near_field_wave_height_m": float(p1["initial_wave_height_m"]),
            "dam_front_arrival_time_s": arrival,
            "dam_front_wave_height_m": float(p2["dam_front_wave_height_m"]),
            "overtopping_state": p3["overtopping_state"],
            "overtopping_peak_discharge_m3_s": float(
                p3["overtopping_peak_discharge_m3_s"]
            ),
            "overtopping_volume_m3": float(p3["overtopping_volume_m3"]),
            "erosion_state": p4["erosion_state"],
            "erosion_depth_interval_m": p4["erosion_depth_interval_m"],
        },
        "provenance_ref": prepared["provenance_key"],
    }


def _provenance_record(prepared: dict[str, Any]) -> dict[str, Any]:
    stages = prepared["stages"]
    modules = prepared["modules"]
    return {
        "executed_scenario_uri": prepared["source_uri"],
        "executed_scenario_sha256": content_hash(prepared["scenario"]),
        "stage_bindings": {
            stage: {
                "model_id": modules[stage]["model_id"],
                "model_version": modules[stage]["model_version"],
                "execution_status": modules[stage]["status"],
                "result_uri": stages[stage].get("artifact_uris", [None])[0],
            }
            for stage in STAGES
        },
        "variable_bindings": {
            "water_level": "P2.dam_front_water_level_ts",
            "velocity": "P2.dam_front_velocity_ts",
            "discharge": "P3.overtopping_discharge_ts",
            "erosion": "P4.erosion_response_ts",
        },
    }


def build_synchronized_frame_manifest(
    baseline: dict[str, Any],
    counterfactual: dict[str, Any],
    *,
    baseline_source_uri: str = (
        "artifacts/s3/scenarios/PALCACOCHA_TOY_001_BASELINE_EXECUTED.json"
    ),
    counterfactual_source_uri: str = (
        "artifacts/s3/scenarios/"
        "PALCACOCHA_TOY_001_LAKE_LEVEL_MINUS_5M_EXECUTED.json"
    ),
) -> dict[str, Any]:
    """Build one comparison frame per native P2 time sample.

    The spatial part is intentionally a process-coordinate schematic.  It
    visualizes source, propagation path, lake surface, dam and dam-front state;
    it is not a DEM-resolved or CFD-resolved free-surface reconstruction.
    """

    base = _prepare_scenario(
        baseline,
        source_uri=baseline_source_uri,
        provenance_key="baseline",
    )
    lowered = _prepare_scenario(
        counterfactual,
        source_uri=counterfactual_source_uri,
        provenance_key="counterfactual",
    )
    if len(base["times"]) != len(lowered["times"]) or any(
        not math.isclose(left, right, abs_tol=1e-9)
        for left, right in zip(base["times"], lowered["times"])
    ):
        raise VisualizationDataError(
            "Baseline and counterfactual must share the same native time axis."
        )

    frames = []
    for index, time_s in enumerate(base["times"]):
        base_frame = _scenario_frame(base, index)
        lowered_frame = _scenario_frame(lowered, index)
        frames.append(
            {
                "frame_id": f"F{index:04d}",
                "frame_index": index,
                "time_s": time_s,
                "scenarios": {
                    "baseline": base_frame,
                    "counterfactual": lowered_frame,
                },
                "comparison": {
                    "water_level_delta_m": (
                        lowered_frame["instantaneous"][
                            "dam_front_water_level_elevation_m"
                        ]
                        - base_frame["instantaneous"][
                            "dam_front_water_level_elevation_m"
                        ]
                    ),
                    "overtopping_discharge_delta_m3_s": (
                        lowered_frame["instantaneous"][
                            "overtopping_discharge_m3_s"
                        ]
                        - base_frame["instantaneous"][
                            "overtopping_discharge_m3_s"
                        ]
                    ),
                    "erosion_upper_delta_m": (
                        lowered_frame["instantaneous"][
                            "cumulative_erosion_upper_m"
                        ]
                        - base_frame["instantaneous"][
                            "cumulative_erosion_upper_m"
                        ]
                    ),
                },
            }
        )

    base_p3 = base["stages"]["P3"]["outputs"]
    lowered_p3 = lowered["stages"]["P3"]["outputs"]
    base_p4 = base["stages"]["P4"]["outputs"]
    lowered_p4 = lowered["stages"]["P4"]["outputs"]
    return {
        "schema_version": "0.1",
        "manifest_type": "synchronized_counterfactual_process_frames",
        "pair_id": f"{baseline['scenario_id']}__VS__{counterfactual['scenario_id']}",
        "time_origin": "trigger_start",
        "time_unit": "s",
        "frame_count": len(frames),
        "native_time_step_semantics": "one_frame_per_native_P2_sample",
        "spatial_semantics": (
            "schematic_process_coordinates_not_dem_or_cfd_resolved"
        ),
        "comparison_semantics": (
            "controlled_freeboard_isolation_counterfactual_not_site_hazard_truth"
        ),
        "source_scenarios": {
            "baseline": baseline_source_uri,
            "counterfactual": counterfactual_source_uri,
        },
        "provenance_catalog": {
            "baseline": _provenance_record(base),
            "counterfactual": _provenance_record(lowered),
        },
        "variable_catalog": {
            "dam_front_water_level_elevation_m": {
                "unit": "m",
                "source_stage": "P2",
                "meaning": "absolute dam-front water-surface elevation",
            },
            "dam_front_velocity_m_s": {
                "unit": "m/s",
                "source_stage": "P2",
                "meaning": "parameterized depth-mean dam-front velocity",
            },
            "overtopping_discharge_m3_s": {
                "unit": "m3/s",
                "source_stage": "P3",
                "meaning": "broad-crested-weir overtopping discharge",
            },
            "cumulative_erosion_lower_m": {
                "unit": "m",
                "source_stage": "P4",
                "meaning": "fixed-crest cumulative erosion screen",
            },
            "cumulative_erosion_upper_m": {
                "unit": "m",
                "source_stage": "P4",
                "meaning": "one-way crest-lowering cumulative erosion screen",
            },
        },
        "event_comparison": {
            "baseline": {
                "overtopping_state": base_p3["overtopping_state"],
                "peak_discharge_m3_s": base_p3["overtopping_peak_discharge_m3_s"],
                "overtopping_volume_m3": base_p3["overtopping_volume_m3"],
                "erosion_state": base_p4["erosion_state"],
                "erosion_depth_interval_m": base_p4["erosion_depth_interval_m"],
            },
            "counterfactual": {
                "overtopping_state": lowered_p3["overtopping_state"],
                "peak_discharge_m3_s": lowered_p3[
                    "overtopping_peak_discharge_m3_s"
                ],
                "overtopping_volume_m3": lowered_p3["overtopping_volume_m3"],
                "erosion_state": lowered_p4["erosion_state"],
                "erosion_depth_interval_m": lowered_p4["erosion_depth_interval_m"],
            },
        },
        "limitations": [
            "The 3D scene is a process-coordinate schematic, not a DEM mesh.",
            "Wave-path progress is a kinematic indicator based on P2 arrival time, not a resolved spatial free surface.",
            "P2 omits bathymetric reflection, refraction, shoaling, run-up and multi-wave interference.",
            "P4 is an erosion screen and does not resolve final breach geometry or hydrograph.",
        ],
        "frames": frames,
    }


def _select_peak_frame(manifest: dict[str, Any]) -> int:
    return max(
        range(len(manifest["frames"])),
        key=lambda index: manifest["frames"][index]["scenarios"]["baseline"][
            "instantaneous"
        ]["overtopping_discharge_m3_s"],
    )


def render_static_process_overview(
    manifest: dict[str, Any],
    output_path: Path,
    *,
    selected_frame_index: int | None = None,
) -> int:
    """Render the paired 3D schematic, curves and process graph as one PNG."""

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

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

    selected = (
        _select_peak_frame(manifest)
        if selected_frame_index is None
        else selected_frame_index
    )
    if selected < 0 or selected >= len(manifest["frames"]):
        raise IndexError("selected_frame_index is outside the manifest.")
    frame = manifest["frames"][selected]
    baseline = frame["scenarios"]["baseline"]
    lowered = frame["scenarios"]["counterfactual"]
    all_frames = manifest["frames"]
    times = np.array([item["time_s"] for item in all_frames])

    colors = {
        "baseline": "#D05A3A",
        "counterfactual": "#087EA4",
        "water": "#5DB7DE",
        "dam": "#8A7765",
        "success": "#168A5B",
        "muted": "#9AA5B1",
        "ink": "#102A43",
    }
    fig = plt.figure(figsize=(18, 14), facecolor="#F5F7FA")
    grid = fig.add_gridspec(
        3,
        8,
        left=0.055,
        right=0.975,
        bottom=0.065,
        top=0.875,
        height_ratios=[1.23, 0.92, 0.67],
        hspace=0.34,
        wspace=0.34,
    )
    fig.text(
        0.055,
        0.955,
        "湖面降低反事实：P0—P4 同步过程可视化",
        fontsize=25,
        fontweight="bold",
        color=colors["ink"],
    )
    fig.text(
        0.055,
        0.925,
        (
            f"{manifest['pair_id']} · {manifest['frame_count']} 个原生时间帧 · "
            f"当前 t={frame['time_s']:.3f} s"
        ),
        fontsize=11.5,
        color="#627D98",
    )
    fig.text(
        0.975,
        0.952,
        "受控超高反事实 · 非场址危险性真值",
        ha="right",
        fontsize=10.5,
        fontweight="bold",
        color="#B44B27",
    )

    metric_specs = [
        ("湖面 / 超高", "4562→4557 m", "8→13 m"),
        ("P3 状态", "脉冲漫顶→不漫顶", "40.46→0 m³/s"),
        ("P4 状态", "局部侵蚀→无侵蚀", "0.186→0 mm"),
        ("逐帧追溯", f"{manifest['frame_count']} 帧", "P0—P4 模型/版本"),
    ]
    for index, (title, value, detail) in enumerate(metric_specs):
        x = 0.055 + index * 0.225
        box = FancyBboxPatch(
            (x, 0.882),
            0.205,
            0.045,
            transform=fig.transFigure,
            boxstyle="round,pad=0.006,rounding_size=0.008",
            facecolor="#FFFFFF",
            edgecolor="#D9E2EC",
            linewidth=1.0,
        )
        fig.patches.append(box)
        fig.text(x + 0.009, 0.911, title, fontsize=8.5, color="#7B8794")
        fig.text(x + 0.009, 0.892, value, fontsize=11.2, fontweight="bold", color=colors["ink"])
        fig.text(x + 0.195, 0.892, detail, fontsize=8.0, color="#627D98", ha="right")

    global_surface_min = min(
        baseline["geometry"]["lake_surface_elevation_m"],
        lowered["geometry"]["lake_surface_elevation_m"],
    )
    global_crest = baseline["geometry"]["dam_crest_elevation_m"]

    def draw_scene(ax, snapshot, title, accent):
        geometry = snapshot["geometry"]
        instant = snapshot["instantaneous"]
        distance = geometry["impact_to_dam_distance_m"]
        surface = geometry["lake_surface_elevation_m"]
        crest = geometry["dam_crest_elevation_m"]
        water_level = instant["dam_front_water_level_elevation_m"]
        transverse = 220.0
        lake = [
            (0.0, -transverse, surface),
            (distance, -transverse, surface),
            (distance, transverse, surface),
            (0.0, transverse, surface),
        ]
        ax.add_collection3d(
            Poly3DCollection(
                [lake], facecolor=colors["water"], alpha=0.38, edgecolor="#2F8FB8"
            )
        )
        dam_base = global_surface_min - 18.0
        dam_face = [
            (distance, -260.0, dam_base),
            (distance, -260.0, crest),
            (distance, 260.0, crest),
            (distance, 260.0, dam_base),
        ]
        ax.add_collection3d(
            Poly3DCollection(
                [dam_face], facecolor=colors["dam"], alpha=0.82, edgecolor="#5D5146"
            )
        )
        ax.plot(
            [0.0, distance],
            [0.0, 0.0],
            [surface + 0.8, surface + 0.8],
            color="#5A67D8",
            linestyle="--",
            linewidth=1.5,
        )
        marker_x = distance * geometry["wave_path_progress_fraction"]
        ax.scatter(
            [marker_x], [0.0], [surface + 1.2], s=85, color="#5A67D8", edgecolor="white", zorder=6
        )
        ax.scatter([0.0], [0.0], [surface + 2.0], marker="^", s=95, color="#B44B27", zorder=6)
        ax.plot(
            [distance - 8.0, distance - 8.0],
            [0.0, 0.0],
            [surface, water_level],
            color=accent,
            linewidth=7.0,
            solid_capstyle="round",
        )
        ax.scatter(
            [distance - 8.0], [0.0], [water_level], s=80, color=accent, edgecolor="white", zorder=7
        )
        ax.plot(
            [distance, distance], [-260.0, 260.0], [crest, crest], color="#3E352E", linewidth=2.5
        )
        ax.set_xlim(0.0, distance * 1.08)
        ax.set_ylim(-280.0, 280.0)
        ax.set_zlim(global_surface_min - 18.0, global_crest + 6.0)
        ax.set_box_aspect((1.75, 0.82, 0.72))
        ax.view_init(elev=24, azim=-61)
        ax.set_xlabel("过程路径距离 (m)", labelpad=7)
        ax.set_ylabel("示意横向 (m)", labelpad=7)
        ax.set_zlabel("高程 (m)", labelpad=8)
        ax.set_title(title, loc="left", fontsize=13, fontweight="bold", color=colors["ink"], pad=14)
        margin = instant["dam_front_level_relative_to_crest_m"]
        ax.text2D(
            0.02,
            0.95,
            f"坝前水位 {water_level:.3f} m · 相对坝顶 {margin:+.3f} m",
            transform=ax.transAxes,
            fontsize=9.2,
            color=accent,
            fontweight="bold",
        )
        ax.text2D(
            0.02,
            0.02,
            "水面平面＋路径进度示意；不是 DEM/CFD 自由液面",
            transform=ax.transAxes,
            fontsize=8.2,
            color="#627D98",
        )
        ax.grid(True, color="#E8EEF3", linewidth=0.6)

    ax_base_3d = fig.add_subplot(grid[0, :4], projection="3d")
    ax_lowered_3d = fig.add_subplot(grid[0, 4:], projection="3d")
    draw_scene(ax_base_3d, baseline, "基线场景", colors["baseline"])
    draw_scene(ax_lowered_3d, lowered, "湖面降低 5 m", colors["counterfactual"])

    base_levels = np.array(
        [
            item["scenarios"]["baseline"]["instantaneous"][
                "dam_front_water_level_elevation_m"
            ]
            for item in all_frames
        ]
    )
    lowered_levels = np.array(
        [
            item["scenarios"]["counterfactual"]["instantaneous"][
                "dam_front_water_level_elevation_m"
            ]
            for item in all_frames
        ]
    )
    base_velocity = np.array(
        [
            item["scenarios"]["baseline"]["instantaneous"][
                "dam_front_velocity_m_s"
            ]
            for item in all_frames
        ]
    )
    lowered_velocity = np.array(
        [
            item["scenarios"]["counterfactual"]["instantaneous"][
                "dam_front_velocity_m_s"
            ]
            for item in all_frames
        ]
    )
    base_q = np.array(
        [
            item["scenarios"]["baseline"]["instantaneous"][
                "overtopping_discharge_m3_s"
            ]
            for item in all_frames
        ]
    )
    lowered_q = np.array(
        [
            item["scenarios"]["counterfactual"]["instantaneous"][
                "overtopping_discharge_m3_s"
            ]
            for item in all_frames
        ]
    )
    base_erosion_low = np.array(
        [
            item["scenarios"]["baseline"]["instantaneous"][
                "cumulative_erosion_lower_m"
            ]
            * 1000.0
            for item in all_frames
        ]
    )
    base_erosion_high = np.array(
        [
            item["scenarios"]["baseline"]["instantaneous"][
                "cumulative_erosion_upper_m"
            ]
            * 1000.0
            for item in all_frames
        ]
    )
    lowered_erosion = np.array(
        [
            item["scenarios"]["counterfactual"]["instantaneous"][
                "cumulative_erosion_upper_m"
            ]
            * 1000.0
            for item in all_frames
        ]
    )

    def style_line_axis(ax, title, y_label):
        ax.set_facecolor("#FFFFFF")
        ax.set_title(title, loc="left", fontsize=12.3, fontweight="bold", color=colors["ink"], pad=10)
        ax.set_xlabel("触发后时间 (s)")
        ax.set_ylabel(y_label)
        ax.grid(color="#E8EEF3", linewidth=0.8)
        ax.spines[["top", "right"]].set_visible(False)
        ax.axvline(frame["time_s"], color="#5A67D8", linestyle=":", linewidth=1.4)

    ax_level = fig.add_subplot(grid[1, :2])
    ax_level.plot(times, base_levels, color=colors["baseline"], linewidth=2.3, label="基线")
    ax_level.plot(times, lowered_levels, color=colors["counterfactual"], linewidth=2.3, label="降低 5 m")
    ax_level.axhline(global_crest, color="#3E352E", linestyle="--", linewidth=1.3, label="坝顶")
    ax_level.scatter([frame["time_s"]], [baseline["instantaneous"]["dam_front_water_level_elevation_m"]], color=colors["baseline"], s=45, zorder=5)
    ax_level.scatter([frame["time_s"]], [lowered["instantaneous"]["dam_front_water_level_elevation_m"]], color=colors["counterfactual"], s=45, zorder=5)
    style_line_axis(ax_level, "坝前绝对水位", "高程 (m)")
    ax_level.legend(frameon=False, fontsize=8.5, ncol=3)

    ax_velocity = fig.add_subplot(grid[1, 2:4])
    ax_velocity.plot(times, base_velocity, color=colors["baseline"], linewidth=2.3, label="基线")
    ax_velocity.plot(times, lowered_velocity, color=colors["counterfactual"], linewidth=2.0, label="降低 5 m")
    ax_velocity.scatter([frame["time_s"]], [baseline["instantaneous"]["dam_front_velocity_m_s"]], color=colors["baseline"], s=45, zorder=5)
    style_line_axis(ax_velocity, "P2 坝前速度闭合", "u (m/s)")
    ax_velocity.set_ylim(bottom=0.0)
    ax_velocity.legend(frameon=False, fontsize=8.5)

    ax_q = fig.add_subplot(grid[1, 4:6])
    ax_q.plot(times, base_q, color=colors["baseline"], linewidth=2.3, label="基线")
    ax_q.plot(times, lowered_q, color=colors["counterfactual"], linewidth=2.0, label="降低 5 m")
    ax_q.fill_between(times, 0.0, base_q, color=colors["baseline"], alpha=0.18)
    ax_q.scatter([frame["time_s"]], [baseline["instantaneous"]["overtopping_discharge_m3_s"]], color=colors["baseline"], s=45, zorder=5)
    style_line_axis(ax_q, "P3 漫顶流量", "Q (m³/s)")
    ax_q.set_ylim(bottom=0.0)
    ax_q.legend(frameon=False, fontsize=8.5)

    ax_erosion = fig.add_subplot(grid[1, 6:])
    ax_erosion.fill_between(
        times,
        base_erosion_low,
        base_erosion_high,
        color=colors["baseline"],
        alpha=0.23,
        label="基线结构区间",
    )
    ax_erosion.plot(times, base_erosion_high, color=colors["baseline"], linewidth=2.2)
    ax_erosion.plot(times, lowered_erosion, color=colors["counterfactual"], linewidth=2.0, label="降低 5 m")
    ax_erosion.scatter([frame["time_s"]], [baseline["instantaneous"]["cumulative_erosion_upper_m"] * 1000.0], color=colors["baseline"], s=45, zorder=5)
    style_line_axis(ax_erosion, "P4 累积侵蚀筛选", "侵蚀深度 (mm)")
    ax_erosion.set_ylim(bottom=0.0)
    ax_erosion.legend(frameon=False, fontsize=8.5)

    ax_graph = fig.add_subplot(grid[2, :])
    ax_graph.set_facecolor("#FFFFFF")
    ax_graph.set_xlim(-0.45, 5.05)
    ax_graph.set_ylim(-0.45, 1.85)
    ax_graph.axis("off")
    ax_graph.set_title(
        f"当前帧过程状态 · t={frame['time_s']:.3f} s",
        loc="left",
        fontsize=12.5,
        fontweight="bold",
        color=colors["ink"],
        pad=7,
    )

    state_colors = {
        "boundary_ready": "#D9EAF7",
        "wave_generated": "#D8E7FF",
        "wave_propagating": "#D8E7FF",
        "dam_front_response": "#FDE2C5",
        "post_wave": "#E8EEF3",
        "overtopping": "#F8C8B7",
        "no_overtopping": "#D8F0E5",
        "eroding": "#F4B8A6",
        "accumulated_erosion": "#F8D9CF",
        "no_erosion": "#D8F0E5",
        "not_applicable": "#E8EEF3",
    }

    def draw_process_row(snapshot, y, row_label, accent):
        ax_graph.text(-0.38, y + 0.19, row_label, fontsize=10, fontweight="bold", color=accent, va="center")
        for stage_index, stage in enumerate(STAGES):
            x = stage_index + 0.12
            state = snapshot["stage_states"][stage]
            box = FancyBboxPatch(
                (x, y),
                0.72,
                0.48,
                boxstyle="round,pad=0.02,rounding_size=0.055",
                facecolor=state_colors.get(state, "#E8EEF3"),
                edgecolor=accent if stage in {"P2", "P3", "P4"} else "#9FB3C8",
                linewidth=1.2,
            )
            ax_graph.add_patch(box)
            ax_graph.text(x + 0.36, y + 0.31, stage, ha="center", va="center", fontsize=10.5, fontweight="bold", color=colors["ink"])
            ax_graph.text(x + 0.36, y + 0.14, state, ha="center", va="center", fontsize=7.7, color="#52606D")
            if stage_index < len(STAGES) - 1:
                ax_graph.add_patch(
                    FancyArrowPatch(
                        (x + 0.74, y + 0.24),
                        (x + 1.07, y + 0.24),
                        arrowstyle="-|>",
                        mutation_scale=10,
                        color="#9FB3C8",
                        linewidth=1.1,
                    )
                )

    draw_process_row(baseline, 0.83, "基线", colors["baseline"])
    draw_process_row(lowered, 0.08, "降低", colors["counterfactual"])
    ax_graph.text(
        4.98,
        -0.21,
        "每个节点可由 frame manifest 回查 model_id、version、status 与变量路径",
        ha="right",
        fontsize=8.3,
        color="#627D98",
    )

    fig.text(
        0.055,
        0.023,
        (
            "数据绑定：P2 水位/速度、P3 漫顶流量、P4 累积侵蚀；曲线保留原始 191 点。"
            "三维视图仅表达过程坐标、绝对湖面、固定坝顶与坝前状态。"
        ),
        fontsize=8.6,
        color="#627D98",
    )
    fig.text(
        0.975,
        0.023,
        "R014—R016 · visualization/render_s4_counterfactual_process.py",
        ha="right",
        fontsize=8.3,
        color="#9AA5B1",
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=180, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    return selected


def write_interactive_process_viewer(
    manifest: dict[str, Any],
    output_path: Path,
) -> None:
    """Write a dependency-free HTML viewer with synchronized controls."""

    payload = json.dumps(manifest, ensure_ascii=False, separators=(",", ":"))
    template = r'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>GLOF 反事实全过程可视化</title>
<style>
:root{--ink:#102a43;--muted:#627d98;--line:#d9e2ec;--paper:#f5f7fa;--base:#d05a3a;--cf:#087ea4;--good:#168a5b;--violet:#5a67d8}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:14px/1.45 "Microsoft YaHei","Noto Sans CJK SC",system-ui,sans-serif}
.shell{max-width:1540px;margin:auto;padding:24px}.head{display:flex;justify-content:space-between;gap:24px;align-items:flex-start}.head h1{margin:0 0 7px;font-size:26px}.sub,.note{color:var(--muted)}.badge{color:#b44b27;font-weight:700;background:#fff3ed;padding:7px 12px;border-radius:999px;white-space:nowrap}
.controls{margin:18px 0 14px;background:white;border:1px solid var(--line);border-radius:14px;padding:13px 16px;display:grid;grid-template-columns:auto 1fr auto auto;gap:13px;align-items:center;box-shadow:0 6px 20px #243b5310}.controls button{border:0;border-radius:9px;padding:9px 16px;background:var(--ink);color:white;font-weight:700;cursor:pointer}.controls input{width:100%}.time{font-variant-numeric:tabular-nums;font-size:17px;font-weight:800}.speed{border:1px solid var(--line);border-radius:8px;padding:7px;background:white}
.cards{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:14px}.card,.panel{background:white;border:1px solid var(--line);border-radius:14px;box-shadow:0 6px 20px #243b530b}.card{padding:12px 14px}.card .k{color:var(--muted);font-size:12px}.card .v{font-size:18px;font-weight:800;margin-top:4px}.card .d{color:var(--muted);font-size:11px;margin-top:2px}
.scenes{display:grid;grid-template-columns:1fr 1fr;gap:14px}.panel{padding:13px}.panel h2{font-size:15px;margin:0 0 7px}.panel h2.base{color:var(--base)}.panel h2.cf{color:var(--cf)}canvas{display:block;width:100%;height:310px}.scene-note{font-size:11px;color:var(--muted);margin-top:5px}
.charts{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-top:14px}.charts canvas{height:235px}.process{margin-top:14px}.rows{display:grid;gap:10px}.prow{display:grid;grid-template-columns:74px repeat(5,1fr);gap:9px;align-items:center}.plabel{font-weight:800}.node{border-radius:10px;border:1px solid var(--line);padding:9px 5px;text-align:center;background:#eef3f7}.node strong{display:block}.node small{display:block;color:var(--muted);font-size:10px;overflow-wrap:anywhere}.active{background:#fde2c5;border-color:#e5a66c}.safe{background:#d8f0e5;border-color:#7cc39e}.muted{background:#e8eef3}.prov{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:14px}.prov pre{margin:0;white-space:pre-wrap;font:11px/1.45 ui-monospace,Consolas,monospace;color:#334e68;max-height:260px;overflow:auto}.foot{color:var(--muted);font-size:11px;margin:13px 3px 0}
@media(max-width:1000px){.cards,.charts{grid-template-columns:1fr 1fr}.scenes,.prov{grid-template-columns:1fr}.prow{grid-template-columns:64px repeat(5,minmax(90px,1fr));overflow:auto}.head{display:block}.badge{display:inline-block;margin-top:10px}}
@media(max-width:650px){.cards,.charts{grid-template-columns:1fr}.controls{grid-template-columns:auto 1fr}.time,.speed{grid-column:auto / span 1}.shell{padding:12px}}
</style>
</head>
<body>
<main class="shell">
  <header class="head"><div><h1>湖面降低反事实：P0—P4 同步过程</h1><div class="sub" id="pair"></div></div><div class="badge">受控超高反事实 · 非场址危险性真值</div></header>
  <section class="controls" aria-label="时间控制"><button id="play" type="button">▶ 播放</button><input id="slider" type="range" min="0" value="0" aria-label="时间帧"><div class="time" id="time"></div><select class="speed" id="speed" aria-label="播放速度"><option value="220">1×</option><option value="110">2×</option><option value="55">4×</option></select></section>
  <section class="cards"><div class="card"><div class="k">坝前绝对水位</div><div class="v" id="level"></div><div class="d">基线 → 降低 5 m</div></div><div class="card"><div class="k">P3 漫顶流量</div><div class="v" id="flow"></div><div class="d">m³/s</div></div><div class="card"><div class="k">P4 累积侵蚀上界</div><div class="v" id="erosion"></div><div class="d">mm</div></div><div class="card"><div class="k">当前过程阶段</div><div class="v" id="phase"></div><div class="d">基线 / 反事实</div></div></section>
  <section class="scenes"><article class="panel"><h2 class="base">基线场景</h2><canvas id="scene-base"></canvas><div class="scene-note">过程坐标三维示意：湖面、传播路径、固定坝顶和坝前状态；不是 DEM/CFD 流场。</div></article><article class="panel"><h2 class="cf">湖面降低 5 m</h2><canvas id="scene-cf"></canvas><div class="scene-note">湖容、冲击水深和传播几何保持不变，仅隔离湖面基准与超高效应。</div></article></section>
  <section class="charts"><article class="panel"><h2>坝前绝对水位</h2><canvas id="chart-level"></canvas></article><article class="panel"><h2>P2 坝前速度</h2><canvas id="chart-velocity"></canvas></article><article class="panel"><h2>P3 漫顶流量</h2><canvas id="chart-flow"></canvas></article><article class="panel"><h2>P4 累积侵蚀</h2><canvas id="chart-erosion"></canvas></article></section>
  <section class="panel process"><h2>当前帧 P0—P4 状态</h2><div class="rows"><div class="prow" id="row-base"></div><div class="prow" id="row-cf"></div></div></section>
  <section class="prov"><article class="panel"><h2>基线帧级 provenance</h2><pre id="prov-base"></pre></article><article class="panel"><h2>反事实帧级 provenance</h2><pre id="prov-cf"></pre></article></section>
  <p class="foot">所有曲线使用同一组原生 P2 时间点；空值没有被插值为风险事件。反事实 P4 因无漫顶而为 not_applicable，显示为零侵蚀并保留该执行状态。</p>
</main>
<script id="manifest-data" type="application/json">__MANIFEST__</script>
<script>
"use strict";
const M=JSON.parse(document.getElementById("manifest-data").textContent),F=M.frames,S=["P0","P1","P2","P3","P4"];
const $=id=>document.getElementById(id),slider=$("slider"),play=$("play");slider.max=F.length-1;$("pair").textContent=`${M.pair_id} · ${M.frame_count} 个原生时间帧`;
let index=0,timer=null;
function size(c){const d=devicePixelRatio||1,r=c.getBoundingClientRect();c.width=Math.max(320,Math.round(r.width*d));c.height=Math.max(180,Math.round(r.height*d));const x=c.getContext("2d");x.setTransform(d,0,0,d,0,0);return{x,w:r.width,h:r.height}}
function proj(x,y,z,w,h){return[50+x*(w-100)-y*55, h-55-z*(h-105)+y*25]}
function scene(id,snap,color){const c=$(id),{x:g,w,h}=size(c),geo=snap.geometry,v=snap.instantaneous,minZ=4539,maxZ=4577,nz=z=>(z-minZ)/(maxZ-minZ),d=geo.impact_to_dam_distance_m;
g.clearRect(0,0,w,h);g.fillStyle="#f8fbfd";g.fillRect(0,0,w,h);const p=[[0,-1],[1,-1],[1,1],[0,1]].map(q=>proj(q[0],q[1],nz(geo.lake_surface_elevation_m),w,h));g.beginPath();p.forEach((q,i)=>i?g.lineTo(...q):g.moveTo(...q));g.closePath();g.fillStyle="#5db7de66";g.fill();g.strokeStyle="#2f8fb8";g.stroke();
const dam=[proj(1,-1,nz(minZ),w,h),proj(1,-1,nz(geo.dam_crest_elevation_m),w,h),proj(1,1,nz(geo.dam_crest_elevation_m),w,h),proj(1,1,nz(minZ),w,h)];g.beginPath();dam.forEach((q,i)=>i?g.lineTo(...q):g.moveTo(...q));g.closePath();g.fillStyle="#8a7765dd";g.fill();g.strokeStyle="#5d5146";g.stroke();
const a=proj(0,0,nz(geo.lake_surface_elevation_m+1),w,h),b=proj(1,0,nz(geo.lake_surface_elevation_m+1),w,h);g.setLineDash([6,5]);g.strokeStyle="#5a67d8";g.beginPath();g.moveTo(...a);g.lineTo(...b);g.stroke();g.setLineDash([]);const m=proj(geo.wave_path_progress_fraction,0,nz(geo.lake_surface_elevation_m+1),w,h);g.fillStyle="#5a67d8";g.beginPath();g.arc(m[0],m[1],6,0,Math.PI*2);g.fill();
const wl=proj(.985,0,nz(v.dam_front_water_level_elevation_m),w,h),ls=proj(.985,0,nz(geo.lake_surface_elevation_m),w,h);g.strokeStyle=color;g.lineWidth=7;g.beginPath();g.moveTo(...ls);g.lineTo(...wl);g.stroke();g.fillStyle=color;g.beginPath();g.arc(wl[0],wl[1],6,0,Math.PI*2);g.fill();g.lineWidth=1;g.fillStyle="#102a43";g.font="12px sans-serif";g.fillText(`湖面 ${geo.lake_surface_elevation_m.toFixed(1)} m`,18,h-21);g.fillText(`坝前 ${v.dam_front_water_level_elevation_m.toFixed(3)} m`,w-164,25);g.fillStyle="#627d98";g.fillText(`路径 ${Math.round(geo.wave_path_progress_fraction*100)}%`,18,23)}
function chart(id,key,label,scale=1,reference=null){const c=$(id),{x:g,w,h}=size(c),pad={l:47,r:15,t:14,b:31},vals=[];F.forEach(f=>{vals.push(f.scenarios.baseline.instantaneous[key]*scale,f.scenarios.counterfactual.instantaneous[key]*scale)});if(reference!==null)vals.push(reference);let lo=Math.min(...vals),hi=Math.max(...vals);if(key!=="dam_front_water_level_elevation_m")lo=0;if(hi===lo)hi=lo+1;const xp=i=>pad.l+i/(F.length-1)*(w-pad.l-pad.r),yp=v=>pad.t+(hi-v)/(hi-lo)*(h-pad.t-pad.b);g.clearRect(0,0,w,h);g.strokeStyle="#d9e2ec";g.beginPath();g.moveTo(pad.l,pad.t);g.lineTo(pad.l,h-pad.b);g.lineTo(w-pad.r,h-pad.b);g.stroke();
[["baseline","#d05a3a"],["counterfactual","#087ea4"]].forEach(([k,col])=>{g.strokeStyle=col;g.lineWidth=2;g.beginPath();F.forEach((f,i)=>{const q=[xp(i),yp(f.scenarios[k].instantaneous[key]*scale)];i?g.lineTo(...q):g.moveTo(...q)});g.stroke();const v=F[index].scenarios[k].instantaneous[key]*scale;g.fillStyle=col;g.beginPath();g.arc(xp(index),yp(v),4,0,Math.PI*2);g.fill()});if(reference!==null){g.setLineDash([5,4]);g.strokeStyle="#3e352e";g.beginPath();g.moveTo(pad.l,yp(reference));g.lineTo(w-pad.r,yp(reference));g.stroke();g.setLineDash([])}g.strokeStyle="#5a67d8";g.beginPath();g.moveTo(xp(index),pad.t);g.lineTo(xp(index),h-pad.b);g.stroke();g.fillStyle="#627d98";g.font="11px sans-serif";g.fillText(`${lo.toFixed(key.includes("erosion")?3:1)}–${hi.toFixed(key.includes("erosion")?3:1)} ${label}`,pad.l, h-9);g.fillStyle="#d05a3a";g.fillText("基线",w-94,16);g.fillStyle="#087ea4";g.fillText("降低",w-50,16)}
function stateClass(s){return /overtopping|eroding|response/.test(s)&&!s.startsWith("no_")?"node active":/no_|not_applicable/.test(s)?"node safe":"node muted"}
function row(id,label,snap,color){const el=$(id);el.innerHTML=`<div class="plabel" style="color:${color}">${label}</div>`+S.map(s=>`<div class="${stateClass(snap.stage_states[s])}"><strong>${s}</strong><small>${snap.stage_states[s]}</small></div>`).join("")}
function update(){const f=F[index],b=f.scenarios.baseline,c=f.scenarios.counterfactual,bi=b.instantaneous,ci=c.instantaneous,bp=M.provenance_catalog[b.provenance_ref],cp=M.provenance_catalog[c.provenance_ref];slider.value=index;$("time").textContent=`t = ${f.time_s.toFixed(3)} s · ${f.frame_id}`;$("level").textContent=`${bi.dam_front_water_level_elevation_m.toFixed(3)} → ${ci.dam_front_water_level_elevation_m.toFixed(3)} m`;$("flow").textContent=`${bi.overtopping_discharge_m3_s.toFixed(3)} → ${ci.overtopping_discharge_m3_s.toFixed(3)}`;$("erosion").textContent=`${(bi.cumulative_erosion_upper_m*1000).toFixed(4)} → ${(ci.cumulative_erosion_upper_m*1000).toFixed(4)}`;$("phase").textContent=`${b.process_phase} / ${c.process_phase}`;scene("scene-base",b,"#d05a3a");scene("scene-cf",c,"#087ea4");chart("chart-level","dam_front_water_level_elevation_m","m",1,b.geometry.dam_crest_elevation_m);chart("chart-velocity","dam_front_velocity_m_s","m/s");chart("chart-flow","overtopping_discharge_m3_s","m³/s");chart("chart-erosion","cumulative_erosion_upper_m","mm",1000);row("row-base","基线",b,"#d05a3a");row("row-cf","降低",c,"#087ea4");$("prov-base").textContent=JSON.stringify({frame_id:f.frame_id,time_s:f.time_s,variables:bi,stages:bp.stage_bindings},null,2);$("prov-cf").textContent=JSON.stringify({frame_id:f.frame_id,time_s:f.time_s,variables:ci,stages:cp.stage_bindings},null,2)}
slider.addEventListener("input",e=>{index=+e.target.value;update()});play.addEventListener("click",()=>{if(timer){clearInterval(timer);timer=null;play.textContent="▶ 播放";return}play.textContent="❚❚ 暂停";timer=setInterval(()=>{index=(index+1)%F.length;update()},+$("speed").value)});$("speed").addEventListener("change",()=>{if(timer){clearInterval(timer);timer=setInterval(()=>{index=(index+1)%F.length;update()},+$("speed").value)}});window.addEventListener("resize",update);index=F.reduce((m,f,i)=>f.scenarios.baseline.instantaneous.overtopping_discharge_m3_s>F[m].scenarios.baseline.instantaneous.overtopping_discharge_m3_s?i:m,0);update();
</script>
</body></html>
'''
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        template.replace("__MANIFEST__", payload),
        encoding="utf-8",
    )


def export_visualization_bundle(
    baseline: dict[str, Any],
    counterfactual: dict[str, Any],
    *,
    manifest_path: Path,
    png_path: Path,
    html_path: Path,
) -> dict[str, Any]:
    manifest = build_synchronized_frame_manifest(baseline, counterfactual)
    write_json(manifest_path, manifest)
    selected_index = render_static_process_overview(manifest, png_path)
    write_interactive_process_viewer(manifest, html_path)
    return {
        "manifest": str(manifest_path),
        "png": str(png_path),
        "html": str(html_path),
        "frame_count": manifest["frame_count"],
        "selected_static_frame": manifest["frames"][selected_index]["frame_id"],
        "selected_static_time_s": manifest["frames"][selected_index]["time_s"],
    }
