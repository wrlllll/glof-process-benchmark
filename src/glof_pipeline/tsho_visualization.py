from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path
from typing import Any

from .serialization import content_hash, read_json, write_json
from .tsho_reference import (
    EXPECTED_SOURCE_SHA256,
    read_tsho_breach_flow_csv,
)


BATHYMETRY_SHA256 = (
    "c30620f1b1c86457a82313d4a0baad13c05a7222e6a18aeffb63081e6ff30436"
)
BATHYMETRY_DOI = "10.5285/8e483692-3b65-41d2-a7fd-5a3cd589a71c"
VIEWER_ID = "TSHO_ROLPA_REFERENCE_VIEWER_V0_1"


class TshoVisualizationDataError(ValueError):
    pass


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_tsho_bathymetry_points(
    path: Path,
    *,
    expected_sha256: str | None = None,
) -> dict[str, Any]:
    actual_sha256 = _sha256_file(path)
    if expected_sha256 and actual_sha256 != expected_sha256:
        raise TshoVisualizationDataError(
            f"Bathymetry SHA-256 mismatch: expected {expected_sha256}, "
            f"got {actual_sha256}."
        )
    required = ["PT_ID", "East", "North", "Elev(m)", "No_Sats", "Date", "Time"]
    points: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != required:
            raise TshoVisualizationDataError(
                f"Bathymetry columns must be {required}; got {reader.fieldnames}."
            )
        for line_number, row in enumerate(reader, start=2):
            try:
                point_id = int(row["PT_ID"])
                east_m = float(row["East"])
                north_m = float(row["North"])
                relative_elevation_m = float(row["Elev(m)"])
            except (TypeError, ValueError) as error:
                raise TshoVisualizationDataError(
                    f"Invalid bathymetry value at line {line_number}."
                ) from error
            if not all(
                math.isfinite(value)
                for value in (east_m, north_m, relative_elevation_m)
            ):
                raise TshoVisualizationDataError(
                    f"Non-finite bathymetry value at line {line_number}."
                )
            if points and point_id == points[-1]["point_id"]:
                raise TshoVisualizationDataError(
                    f"Duplicate adjacent point id at line {line_number}."
                )
            points.append(
                {
                    "point_id": point_id,
                    "east_m": east_m,
                    "north_m": north_m,
                    "relative_elevation_m": relative_elevation_m,
                    "satellite_field": row["No_Sats"],
                    "date_field": row["Date"],
                    "time_field": row["Time"],
                }
            )
    if len(points) < 2:
        raise TshoVisualizationDataError(
            "Bathymetry source must contain at least two points."
        )
    ids = [point["point_id"] for point in points]
    if len(ids) != len(set(ids)):
        raise TshoVisualizationDataError("Bathymetry point ids must be unique.")
    dates = sorted({point["date_field"] for point in points})
    return {
        "source": {
            "path": str(path),
            "sha256": actual_sha256,
            "doi": BATHYMETRY_DOI,
            "license": "Open Government Licence v3.0",
        },
        "point_count": len(points),
        "crs": "EPSG:32645",
        "vertical_semantics": (
            "relative_elevation_or_depth_field_absolute_vertical_datum_unresolved"
        ),
        "date_fields": dates,
        "bounds": {
            "east_min_m": min(point["east_m"] for point in points),
            "east_max_m": max(point["east_m"] for point in points),
            "north_min_m": min(point["north_m"] for point in points),
            "north_max_m": max(point["north_m"] for point in points),
            "relative_elevation_min_m": min(
                point["relative_elevation_m"] for point in points
            ),
            "relative_elevation_max_m": max(
                point["relative_elevation_m"] for point in points
            ),
        },
        "points": points,
    }


def read_tsho_reference_series(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        try:
            group_header = next(reader)
            scenario_header = next(reader)
        except StopIteration as error:
            raise TshoVisualizationDataError(
                "Reference series must contain two header rows."
            ) from error
        labels = [f"Scenario {index}" for index in range(1, 13)]
        if (
            len(group_header) < 25
            or group_header[0].strip() != "Time (s)"
            or group_header[1].strip() != "Water depth of dam breach flow (m)"
            or group_header[13].strip() != "Discharge of dam breach flow (m3/s)"
            or [value.strip() for value in scenario_header[1:13]] != labels
            or [value.strip() for value in scenario_header[13:25]] != labels
        ):
            raise TshoVisualizationDataError(
                "Reference series header does not match the 12-scenario contract."
            )
        times: list[float] = []
        depths = [[] for _ in labels]
        discharges = [[] for _ in labels]
        for line_number, row in enumerate(reader, start=3):
            if not row or not row[0].strip():
                continue
            if len(row) < 25:
                raise TshoVisualizationDataError(
                    f"Reference row {line_number} has fewer than 25 columns."
                )
            try:
                time_s = float(row[0])
                depth_values = [float(value) for value in row[1:13]]
                discharge_values = [float(value) for value in row[13:25]]
            except ValueError as error:
                raise TshoVisualizationDataError(
                    f"Non-numeric reference value at line {line_number}."
                ) from error
            values = [time_s, *depth_values, *discharge_values]
            if not all(math.isfinite(value) for value in values):
                raise TshoVisualizationDataError(
                    f"Non-finite reference value at line {line_number}."
                )
            if any(value < 0.0 for value in depth_values + discharge_values):
                raise TshoVisualizationDataError(
                    f"Negative depth or discharge at line {line_number}."
                )
            if times and time_s <= times[-1]:
                raise TshoVisualizationDataError(
                    f"Reference time must increase at line {line_number}."
                )
            times.append(time_s)
            for index in range(12):
                depths[index].append(depth_values[index])
                discharges[index].append(discharge_values[index])
    if len(times) < 2:
        raise TshoVisualizationDataError(
            "Reference series must contain at least two time samples."
        )
    return {
        "times_s": times,
        "labels": labels,
        "depths_m": depths,
        "discharges_m3_s": discharges,
    }


def _cumulative_trapezoid(
    times: list[float],
    values: list[float],
) -> list[float]:
    cumulative = [0.0]
    for index in range(1, len(times)):
        increment = (
            (times[index] - times[index - 1])
            * (values[index - 1] + values[index])
            / 2.0
        )
        cumulative.append(cumulative[-1] + increment)
    return cumulative


def _display_indices(
    series: dict[str, Any],
    *,
    maximum_base_frames: int,
) -> list[int]:
    count = len(series["times_s"])
    stride = max(1, math.ceil(count / maximum_base_frames))
    indices = set(range(0, count, stride))
    indices.add(count - 1)
    for values in series["depths_m"] + series["discharges_m3_s"]:
        indices.add(max(range(count), key=values.__getitem__))
    return sorted(indices)


def _display_bathymetry_points(
    points: list[dict[str, Any]],
    *,
    maximum_points: int,
) -> list[dict[str, float | int]]:
    stride = max(1, math.ceil(len(points) / maximum_points))
    selected = {index for index in range(0, len(points), stride)}
    selected.add(
        min(
            range(len(points)),
            key=lambda index: points[index]["relative_elevation_m"],
        )
    )
    selected.add(
        max(
            range(len(points)),
            key=lambda index: points[index]["relative_elevation_m"],
        )
    )
    return [
        {
            "point_id": points[index]["point_id"],
            "east_m": round(points[index]["east_m"], 4),
            "north_m": round(points[index]["north_m"], 4),
            "relative_elevation_m": round(
                points[index]["relative_elevation_m"], 3
            ),
        }
        for index in sorted(selected)
    ]


def build_tsho_reference_viewer_manifest(
    bathymetry_path: Path,
    reference_flow_path: Path,
    *,
    evidence_quality_path: Path | None = None,
    expected_bathymetry_sha256: str | None = BATHYMETRY_SHA256,
    expected_reference_sha256: str | None = EXPECTED_SOURCE_SHA256,
    maximum_base_frames: int = 550,
    maximum_map_points: int = 1600,
) -> dict[str, Any]:
    bathymetry = read_tsho_bathymetry_points(
        bathymetry_path,
        expected_sha256=expected_bathymetry_sha256,
    )
    reference_metrics = read_tsho_breach_flow_csv(
        reference_flow_path,
        expected_sha256=expected_reference_sha256,
    )
    full_series = read_tsho_reference_series(reference_flow_path)
    indices = _display_indices(
        full_series,
        maximum_base_frames=maximum_base_frames,
    )
    display_points = _display_bathymetry_points(
        bathymetry["points"],
        maximum_points=maximum_map_points,
    )
    scenarios: list[dict[str, Any]] = []
    for scenario_index, metric in enumerate(reference_metrics["scenarios"]):
        depth_values = full_series["depths_m"][scenario_index]
        discharge_values = full_series["discharges_m3_s"][scenario_index]
        cumulative_values = _cumulative_trapezoid(
            full_series["times_s"],
            discharge_values,
        )
        display_series = [
            {
                "time_s": full_series["times_s"][index],
                "breach_flow_depth_m": depth_values[index],
                "discharge_m3_s": discharge_values[index],
                "cumulative_outflow_volume_m3": round(
                    cumulative_values[index], 6
                ),
            }
            for index in indices
        ]
        scenarios.append(
            {
                "reference_scenario_id": metric["reference_scenario_id"],
                "source_scenario_label": metric["source_scenario_label"],
                "parameter_mapping_status": metric["parameter_mapping_status"],
                "exact_metrics": {
                    key: metric[key]
                    for key in (
                        "maximum_breach_flow_depth_m",
                        "time_of_maximum_breach_flow_depth_s",
                        "peak_discharge_m3_s",
                        "time_of_peak_discharge_s",
                        "integrated_discharge_volume_m3",
                        "duration_above_1pct_peak_s",
                    )
                },
                "display_series": display_series,
            }
        )
    evidence_quality = (
        read_json(evidence_quality_path)
        if evidence_quality_path and evidence_quality_path.exists()
        else None
    )
    exact_peaks_preserved = all(
        any(
            math.isclose(
                point["discharge_m3_s"],
                float(scenario["exact_metrics"]["peak_discharge_m3_s"]),
                abs_tol=1e-9,
            )
            for point in scenario["display_series"]
        )
        and any(
            math.isclose(
                point["breach_flow_depth_m"],
                float(
                    scenario["exact_metrics"]["maximum_breach_flow_depth_m"]
                ),
                abs_tol=1e-9,
            )
            for point in scenario["display_series"]
        )
        for scenario in scenarios
    )
    manifest: dict[str, Any] = {
        "schema_version": "0.1",
        "viewer_id": VIEWER_ID,
        "manifest_type": "field_data_and_reference_model_visualization",
        "site_id": "TSHO_ROLPA_NPL_2019",
        "site_name": "Tsho Rolpa",
        "benchmark_role": "held_out_test_only",
        "viewer_semantics": (
            "reference_data_driven_cross_region_preview_not_completed_local_p0_p4_run"
        ),
        "sources": {
            "bathymetry": bathymetry["source"],
            "reference_flow": reference_metrics["source"],
        },
        "bathymetry": {
            "full_point_count": bathymetry["point_count"],
            "display_point_count": len(display_points),
            "display_reduction": (
                "deterministic_stride_sample_with_vertical_extrema_preserved"
            ),
            "crs": bathymetry["crs"],
            "vertical_semantics": bathymetry["vertical_semantics"],
            "date_fields": bathymetry["date_fields"],
            "bounds": bathymetry["bounds"],
            "display_points": display_points,
        },
        "time_axis": {
            "full_sample_count": len(full_series["times_s"]),
            "display_frame_count": len(indices),
            "display_indices": indices,
            "start_s": full_series["times_s"][0],
            "end_s": full_series["times_s"][-1],
            "display_reduction": (
                "common_stride_with_all_depth_and_discharge_peak_indices_preserved"
            ),
        },
        "scenarios": scenarios,
        "process_coverage": [
            {
                "stage": "P0",
                "status": "partial_field_evidence",
                "viewer_content": "2019 measured bathymetry points and historical evidence",
            },
            {
                "stage": "P1",
                "status": "not_available",
                "viewer_content": "no observed or site-solved impulse-wave generation",
            },
            {
                "stage": "P2",
                "status": "not_available",
                "viewer_content": "no shared lake-propagation field in the downloaded subset",
            },
            {
                "stage": "P3",
                "status": "published_reference_model_output",
                "viewer_content": "12 empirical-breach discharge and depth hydrographs",
            },
            {
                "stage": "P4",
                "status": "not_available",
                "viewer_content": "no erosion-state time series in the public reference CSV",
            },
        ],
        "evidence_quality_summary": (
            {
                "record_count": evidence_quality["record_count"],
                "target_variable_count": evidence_quality[
                    "target_variable_count"
                ],
                "evidence_status_counts": evidence_quality[
                    "evidence_status_counts"
                ],
                "gap_variable_ids": evidence_quality["gap_variable_ids"],
                "ready_for_current_site_simulation": evidence_quality[
                    "ready_for_current_site_simulation"
                ],
            }
            if evidence_quality
            else None
        ),
        "quality_checks": {
            "bathymetry_hash_verified": (
                expected_bathymetry_sha256 is None
                or bathymetry["source"]["sha256"]
                == expected_bathymetry_sha256
            ),
            "reference_flow_hash_verified": (
                expected_reference_sha256 is None
                or reference_metrics["source"]["sha256"]
                == expected_reference_sha256
            ),
            "twelve_scenarios_present": len(scenarios) == 12,
            "common_display_time_axis": all(
                len(scenario["display_series"]) == len(indices)
                for scenario in scenarios
            ),
            "exact_depth_and_discharge_peaks_preserved": exact_peaks_preserved,
            "scenario_parameter_mapping_remains_unresolved": all(
                scenario["parameter_mapping_status"]
                == "unresolved_in_public_machine_readable_metadata"
                for scenario in scenarios
            ),
            "viewer_not_labeled_as_observed_event": True,
            "viewer_not_labeled_as_completed_p0_p4_run": True,
        },
        "limitations": [
            "The 12 hydrographs are published model outputs, not observed flood hydrographs.",
            "Scenario 1-12 parameter meanings remain unresolved in public machine-readable metadata.",
            "The bathymetry Elev(m) field is visualized as a relative field; the absolute vertical datum is unresolved.",
            "The downloaded subset does not contain a time-varying lake free-surface field, so the map is not a CFD animation.",
            "P1 impulse-wave generation, P2 lake propagation, and P4 erosion are not solved in this viewer.",
            "Display series are reduced for a compact offline viewer; full-series metrics are calculated before reduction.",
        ],
    }
    manifest["all_quality_checks_passed"] = all(
        manifest["quality_checks"].values()
    )
    manifest["content_sha256"] = content_hash(manifest)
    return manifest


def _scenario_color(index: int) -> str:
    palette = (
        "#2563EB",
        "#0891B2",
        "#0F766E",
        "#16A34A",
        "#65A30D",
        "#CA8A04",
        "#EA580C",
        "#DC2626",
        "#DB2777",
        "#9333EA",
        "#4F46E5",
        "#0F172A",
    )
    return palette[index % len(palette)]


def render_tsho_reference_overview(
    manifest: dict[str, Any],
    output_path: Path,
) -> str:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Microsoft YaHei", "SimHei", "DejaVu Sans"],
            "axes.unicode_minus": False,
        }
    )
    scenarios = manifest["scenarios"]
    selected_index = max(
        range(len(scenarios)),
        key=lambda index: scenarios[index]["exact_metrics"][
            "peak_discharge_m3_s"
        ],
    )
    selected = scenarios[selected_index]
    points = manifest["bathymetry"]["display_points"]
    east = np.array([point["east_m"] for point in points])
    north = np.array([point["north_m"] for point in points])
    elevation = np.array([point["relative_elevation_m"] for point in points])

    fig = plt.figure(figsize=(18, 10.5), facecolor="#F6F8FB")
    grid = fig.add_gridspec(2, 2, hspace=0.29, wspace=0.24)
    ax_map = fig.add_subplot(grid[0, 0])
    scatter = ax_map.scatter(
        east,
        north,
        c=elevation,
        cmap="viridis",
        s=9,
        linewidths=0,
        alpha=0.88,
    )
    ax_map.set_aspect("equal", adjustable="box")
    ax_map.set_title(
        "2019 实测 bathymetry 点云（显示抽样）",
        loc="left",
        fontsize=13,
        fontweight="bold",
    )
    ax_map.set_xlabel("Easting (m), EPSG:32645")
    ax_map.set_ylabel("Northing (m), EPSG:32645")
    colorbar = fig.colorbar(scatter, ax=ax_map, fraction=0.045, pad=0.03)
    colorbar.set_label("Elev(m) 相对字段；绝对垂直基准未确认")

    ax_flow = fig.add_subplot(grid[0, 1])
    for index, scenario in enumerate(scenarios):
        series = scenario["display_series"]
        times = [point["time_s"] / 3600.0 for point in series]
        values = [point["discharge_m3_s"] for point in series]
        ax_flow.plot(
            times,
            values,
            color=_scenario_color(index),
            linewidth=2.6 if index == selected_index else 0.9,
            alpha=1.0 if index == selected_index else 0.46,
            label=(
                scenario["source_scenario_label"]
                if index == selected_index
                else None
            ),
        )
    ax_flow.set_title(
        "12 组公开参考溃口流量过程线",
        loc="left",
        fontsize=13,
        fontweight="bold",
    )
    ax_flow.set_xlabel("Time (h)")
    ax_flow.set_ylabel("Discharge (m³/s)")
    ax_flow.grid(alpha=0.22)
    ax_flow.legend(frameon=False, title="最高参考峰值")

    ax_depth = fig.add_subplot(grid[1, 0])
    for index, scenario in enumerate(scenarios):
        series = scenario["display_series"]
        ax_depth.plot(
            [point["time_s"] / 3600.0 for point in series],
            [point["breach_flow_depth_m"] for point in series],
            color=_scenario_color(index),
            linewidth=2.6 if index == selected_index else 0.9,
            alpha=1.0 if index == selected_index else 0.46,
        )
    ax_depth.set_title(
        "12 组溃口水深过程线",
        loc="left",
        fontsize=13,
        fontweight="bold",
    )
    ax_depth.set_xlabel("Time (h)")
    ax_depth.set_ylabel("Breach-flow depth (m)")
    ax_depth.grid(alpha=0.22)

    ax_compare = fig.add_subplot(grid[1, 1])
    peak_depths = [
        scenario["exact_metrics"]["maximum_breach_flow_depth_m"]
        for scenario in scenarios
    ]
    peak_flows = [
        scenario["exact_metrics"]["peak_discharge_m3_s"]
        for scenario in scenarios
    ]
    ax_compare.scatter(
        peak_depths,
        peak_flows,
        c=[_scenario_color(index) for index in range(len(scenarios))],
        s=62,
        edgecolors="white",
        linewidths=0.8,
    )
    for index, (depth, flow) in enumerate(zip(peak_depths, peak_flows), start=1):
        ax_compare.annotate(
            f"S{index}",
            (depth, flow),
            xytext=(5, 4),
            textcoords="offset points",
            fontsize=8,
        )
    ax_compare.set_title(
        "情景峰值对照（编号参数仍匿名）",
        loc="left",
        fontsize=13,
        fontweight="bold",
    )
    ax_compare.set_xlabel("Maximum breach-flow depth (m)")
    ax_compare.set_ylabel("Peak discharge (m³/s)")
    ax_compare.grid(alpha=0.22)

    fig.suptitle(
        "Tsho Rolpa 真实测深＋公开参考模拟预览",
        x=0.055,
        y=0.985,
        ha="left",
        fontsize=20,
        fontweight="bold",
        color="#102A43",
    )
    fig.text(
        0.055,
        0.945,
        (
            f"6,651 个实测点 · 12 个参考模型情景 · 最高峰值情景 "
            f"{selected['source_scenario_label']} = "
            f"{selected['exact_metrics']['peak_discharge_m3_s']:.2f} m³/s"
        ),
        fontsize=10.5,
        color="#52606D",
    )
    fig.text(
        0.055,
        0.016,
        (
            "语义边界：流量/水深是经验溃口＋二维浅水参考模型输出，不是观测洪水；"
            "地图是相对 bathymetry 点云，不是时变 CFD 自由液面；P1/P2/P4 尚未由本项目求解。"
        ),
        fontsize=9,
        color="#B45309",
    )
    fig.text(
        0.975,
        0.016,
        "R021 · visualization/render_tsho_rolpa_reference_viewer.py",
        ha="right",
        fontsize=8.5,
        color="#829AB1",
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(
        output_path,
        dpi=180,
        bbox_inches="tight",
        facecolor=fig.get_facecolor(),
    )
    plt.close(fig)
    return selected["reference_scenario_id"]


def write_tsho_reference_viewer(
    manifest: dict[str, Any],
    output_path: Path,
) -> None:
    payload = json.dumps(manifest, ensure_ascii=False, separators=(",", ":"))
    template = r'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Tsho Rolpa 参考数据驱动仿真预览</title>
<style>
:root{--ink:#102a43;--muted:#627d98;--line:#d9e2ec;--paper:#f4f7fa;--blue:#2563eb;--cyan:#0891b2;--orange:#ea580c;--warn:#b45309;--good:#15803d;--bad:#b91c1c}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:14px/1.45 "Microsoft YaHei","Noto Sans CJK SC",system-ui,sans-serif}.shell{max-width:1580px;margin:auto;padding:22px}.head{display:flex;justify-content:space-between;gap:24px;align-items:flex-start}.head h1{font-size:27px;margin:0 0 6px}.sub,.muted{color:var(--muted)}.badge{color:#9a3412;background:#fff7ed;border:1px solid #fed7aa;padding:8px 13px;border-radius:999px;font-weight:800;white-space:nowrap}.controls,.panel,.card{background:#fff;border:1px solid var(--line);border-radius:14px;box-shadow:0 6px 20px #243b530b}.controls{margin:17px 0 13px;padding:13px 15px;display:grid;grid-template-columns:auto 180px 1fr auto auto;gap:12px;align-items:center}.controls button{border:0;background:var(--ink);color:white;font-weight:800;border-radius:9px;padding:9px 15px;cursor:pointer}.controls select{border:1px solid var(--line);border-radius:8px;background:#fff;padding:8px}.controls input{width:100%}.time{font-size:16px;font-weight:800;font-variant-numeric:tabular-nums}.cards{display:grid;grid-template-columns:repeat(5,1fr);gap:11px;margin-bottom:13px}.card{padding:11px 13px}.card .k{color:var(--muted);font-size:11px}.card .v{font-size:18px;font-weight:800;margin-top:4px;font-variant-numeric:tabular-nums}.card .d{font-size:10.5px;color:var(--muted);margin-top:2px}.grid{display:grid;grid-template-columns:1.02fr 1.35fr;gap:13px}.panel{padding:13px}.panel h2{font-size:15px;margin:0 0 7px}.panel canvas{display:block;width:100%;height:385px}.hydro canvas{height:385px}.lower{display:grid;grid-template-columns:1fr 1fr;gap:13px;margin-top:13px}.lower canvas{height:270px}.coverage{margin-top:13px}.stage-row{display:grid;grid-template-columns:repeat(5,1fr);gap:9px}.stage{border:1px solid var(--line);border-radius:11px;padding:10px;background:#eef3f7}.stage strong{font-size:16px}.stage span{display:block;color:var(--muted);font-size:11px;margin-top:4px}.stage.field{background:#e0f2fe;border-color:#7dd3fc}.stage.model{background:#ffedd5;border-color:#fdba74}.stage.none{background:#f1f5f9}.details{display:grid;grid-template-columns:1fr 1fr;gap:13px;margin-top:13px}.details ul{margin:7px 0 0;padding-left:20px}.details li{margin:4px 0}.metric-table{width:100%;border-collapse:collapse;font-size:12px}.metric-table th,.metric-table td{text-align:left;border-bottom:1px solid #e8eef3;padding:7px 5px}.metric-table th{color:var(--muted);font-weight:700}.flag{font-weight:800}.flag.no{color:var(--bad)}.source{font-size:11px;color:var(--muted);margin:12px 2px 0}.source a{color:#0369a1}.legend{font-size:11px;color:var(--muted);margin-top:5px}.dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin:0 4px 0 9px}.dot:first-child{margin-left:0}.foot{color:var(--warn);font-weight:700;font-size:11px;margin:12px 2px 0}.sr{position:absolute;left:-9999px}
@media(max-width:1050px){.cards{grid-template-columns:repeat(2,1fr)}.grid,.lower,.details{grid-template-columns:1fr}.stage-row{grid-template-columns:1fr}.controls{grid-template-columns:auto 1fr}.controls input{grid-column:1/-1}.head{display:block}.badge{display:inline-block;margin-top:9px}}
@media(max-width:620px){.shell{padding:11px}.cards{grid-template-columns:1fr}.panel canvas{height:310px}}
</style>
</head>
<body>
<main class="shell">
  <header class="head"><div><h1>Tsho Rolpa：真实测深＋参考模型动态预览</h1><div class="sub" id="subtitle"></div></div><div class="badge">参考模型输出 · 非观测事件 · 非完整 P0—P4</div></header>
  <section class="controls" aria-label="场景和时间控制"><button id="play" type="button">▶ 播放</button><select id="scenario" aria-label="参考情景"></select><input id="slider" type="range" min="0" value="0" aria-label="时间帧"><div class="time" id="time"></div><select id="speed" aria-label="播放速度"><option value="240">1×</option><option value="120">2×</option><option value="60">4×</option></select></section>
  <section class="cards"><div class="card"><div class="k">当前溃口流量</div><div class="v" id="flow"></div><div class="d">published model output</div></div><div class="card"><div class="k">当前溃口水深</div><div class="v" id="depth"></div><div class="d">published model output</div></div><div class="card"><div class="k">累计出流体积</div><div class="v" id="volume"></div><div class="d">全序列梯形积分后抽样显示</div></div><div class="card"><div class="k">峰值流量</div><div class="v" id="peak"></div><div class="d">使用完整 5,999 点计算</div></div><div class="card"><div class="k">参数映射</div><div class="v" style="font-size:14px;color:#b45309">仍未解析</div><div class="d">不根据曲线大小猜测情景参数</div></div></section>
  <section class="grid"><article class="panel"><h2>2019 实测 bathymetry 平面点云</h2><canvas id="map"></canvas><div class="legend"><span class="dot" style="background:#440154"></span>深/低相对值 <span class="dot" style="background:#22a884"></span>中间值 <span class="dot" style="background:#fde725"></span>浅/高相对值</div></article><article class="panel hydro"><h2 id="hydro-title">参考过程线</h2><canvas id="hydro"></canvas><div class="legend"><span class="dot" style="background:#2563eb"></span>流量（上图） <span class="dot" style="background:#ea580c"></span>溃口水深（下图） <span class="dot" style="background:#0f172a"></span>当前时间</div></article></section>
  <section class="lower"><article class="panel"><h2>12 情景峰值关系</h2><canvas id="compare"></canvas><div class="legend">横轴：最大溃口水深（m）；纵轴：峰值流量（m³/s）。橙色为当前情景。</div></article><article class="panel"><h2>当前情景精确指标</h2><table class="metric-table"><tbody id="metrics"></tbody></table></article></section>
  <section class="panel coverage"><h2>P0—P4 在当前查看器中的真实覆盖</h2><div class="stage-row" id="coverage"></div></section>
  <section class="details"><article class="panel"><h2>证据准备度</h2><div id="evidence"></div></article><article class="panel"><h2>不能据此声称</h2><ul id="limits"></ul></article></section>
  <p class="source">数据源：<a href="https://doi.org/10.5285/8e483692-3b65-41d2-a7fd-5a3cd589a71c">2019 UAV/测深数据</a>；<a href="https://doi.org/10.5285/f4292d99-de93-4a28-a821-b2a6a826df4c">2020 参考模拟数据</a>。两套数据均按 OGL v3 发布。</p>
  <p class="foot">此页面把实测静态 bathymetry 与公开参考溃口过程线放在同一可追溯界面中；它没有创造不存在的空间流场，也没有把模型曲线改写成真实洪水。</p>
</main>
<script id="manifest-data" type="application/json">__MANIFEST__</script>
<script>
"use strict";
const M=JSON.parse(document.getElementById("manifest-data").textContent),$=id=>document.getElementById(id),sel=$("scenario"),slider=$("slider"),play=$("play");
let scenarioIndex=0,frameIndex=0,timer=null;const fmt=(v,d=2)=>Number(v).toLocaleString("zh-CN",{maximumFractionDigits:d,minimumFractionDigits:d});
M.scenarios.forEach((s,i)=>{const o=document.createElement("option");o.value=i;o.textContent=s.source_scenario_label;sel.appendChild(o)});slider.max=M.time_axis.display_frame_count-1;
$("subtitle").textContent=`${M.bathymetry.full_point_count.toLocaleString()} 个测深点 · ${M.scenarios.length} 个参考情景 · ${M.time_axis.full_sample_count.toLocaleString()} 个原始时间点 · 显示 ${M.time_axis.display_frame_count} 帧`;
function size(c){const d=devicePixelRatio||1,r=c.getBoundingClientRect();c.width=Math.max(320,Math.round(r.width*d));c.height=Math.max(220,Math.round(r.height*d));const g=c.getContext("2d");g.setTransform(d,0,0,d,0,0);return{g,w:r.width,h:r.height}}
function viridis(t){t=Math.max(0,Math.min(1,t));const stops=[[68,1,84],[59,82,139],[33,145,140],[94,201,98],[253,231,37]],p=t*(stops.length-1),i=Math.min(stops.length-2,Math.floor(p)),f=p-i,a=stops[i],b=stops[i+1];return`rgb(${a.map((v,j)=>Math.round(v+(b[j]-v)*f)).join(",")})`}
function map(){const c=$("map"),{g,w,h}=size(c),p=M.bathymetry.display_points,b=M.bathymetry.bounds,pad={l:58,r:18,t:18,b:42},dx=Math.max(1,b.east_max_m-b.east_min_m),dy=Math.max(1,b.north_max_m-b.north_min_m),dz=Math.max(.001,b.relative_elevation_max_m-b.relative_elevation_min_m),x=v=>pad.l+(v-b.east_min_m)/dx*(w-pad.l-pad.r),y=v=>h-pad.b-(v-b.north_min_m)/dy*(h-pad.t-pad.b);g.clearRect(0,0,w,h);g.fillStyle="#f8fbfd";g.fillRect(0,0,w,h);p.forEach(q=>{g.fillStyle=viridis((q.relative_elevation_m-b.relative_elevation_min_m)/dz);g.beginPath();g.arc(x(q.east_m),y(q.north_m),2.15,0,Math.PI*2);g.fill()});g.strokeStyle="#9fb3c8";g.strokeRect(pad.l,pad.t,w-pad.l-pad.r,h-pad.t-pad.b);g.fillStyle="#627d98";g.font="11px sans-serif";g.fillText("Easting (m), EPSG:32645",pad.l,h-12);g.save();g.translate(16,h-pad.b);g.rotate(-Math.PI/2);g.fillText("Northing (m)",0,0);g.restore();g.fillStyle="#b45309";g.fillText("Elev(m) 仅按相对字段着色",pad.l+5,pad.t+16)}
function axes(g,w,h,pad,y0,y1,label){g.strokeStyle="#cbd5e1";g.beginPath();g.moveTo(pad.l,y0);g.lineTo(pad.l,y1);g.lineTo(w-pad.r,y1);g.stroke();g.fillStyle="#64748b";g.font="10px sans-serif";g.fillText(label,pad.l+4,y0+12)}
function hydro(){const c=$("hydro"),{g,w,h}=size(c),s=M.scenarios[scenarioIndex],a=s.display_series,pad={l:58,r:18,t:18,b:34},gap=22,plotH=(h-pad.t-pad.b-gap)/2,t0=a[0].time_s,t1=a[a.length-1].time_s,qmax=Math.max(...a.map(p=>p.discharge_m3_s),1),dmax=Math.max(...a.map(p=>p.breach_flow_depth_m),1),x=v=>pad.l+(v-t0)/(t1-t0)*(w-pad.l-pad.r),yq=v=>pad.t+(qmax-v)/qmax*plotH,yd=v=>pad.t+plotH+gap+(dmax-v)/dmax*plotH;g.clearRect(0,0,w,h);axes(g,w,h,pad,pad.t,pad.t+plotH,"Q (m³/s)");axes(g,w,h,pad,pad.t+plotH+gap,pad.t+2*plotH+gap,"Depth (m)");[["discharge_m3_s",yq,"#2563eb"],["breach_flow_depth_m",yd,"#ea580c"]].forEach(([key,y,col])=>{g.strokeStyle=col;g.lineWidth=2;g.beginPath();a.forEach((p,i)=>{const z=[x(p.time_s),y(p[key])];i?g.lineTo(...z):g.moveTo(...z)});g.stroke()});const p=a[frameIndex],cx=x(p.time_s);g.strokeStyle="#0f172a";g.lineWidth=1.2;g.beginPath();g.moveTo(cx,pad.t);g.lineTo(cx,h-pad.b);g.stroke();g.fillStyle="#2563eb";g.beginPath();g.arc(cx,yq(p.discharge_m3_s),4.2,0,Math.PI*2);g.fill();g.fillStyle="#ea580c";g.beginPath();g.arc(cx,yd(p.breach_flow_depth_m),4.2,0,Math.PI*2);g.fill();g.fillStyle="#64748b";g.font="10px sans-serif";g.fillText("0",pad.l,h-12);g.fillText(`${(t1/3600).toFixed(1)} h`,w-pad.r-34,h-12)}
function compare(){const c=$("compare"),{g,w,h}=size(c),pad={l:58,r:20,t:18,b:42},xs=M.scenarios.map(s=>s.exact_metrics.maximum_breach_flow_depth_m),ys=M.scenarios.map(s=>s.exact_metrics.peak_discharge_m3_s),xmin=Math.min(...xs),xmax=Math.max(...xs),ymax=Math.max(...ys),x=v=>pad.l+(v-xmin)/(xmax-xmin)*(w-pad.l-pad.r),y=v=>h-pad.b-v/ymax*(h-pad.t-pad.b);g.clearRect(0,0,w,h);g.strokeStyle="#cbd5e1";g.beginPath();g.moveTo(pad.l,pad.t);g.lineTo(pad.l,h-pad.b);g.lineTo(w-pad.r,h-pad.b);g.stroke();M.scenarios.forEach((s,i)=>{const px=x(xs[i]),py=y(ys[i]);g.fillStyle=i===scenarioIndex?"#ea580c":"#2563eb";g.beginPath();g.arc(px,py,i===scenarioIndex?6:4.5,0,Math.PI*2);g.fill();g.fillStyle="#334e68";g.font="9px sans-serif";g.fillText(`S${i+1}`,px+5,py-4)});g.fillStyle="#64748b";g.font="10px sans-serif";g.fillText("max depth (m)",w/2-35,h-11);g.save();g.translate(14,h/2+30);g.rotate(-Math.PI/2);g.fillText("peak Q (m³/s)",0,0);g.restore()}
function table(s){const m=s.exact_metrics,rows=[["情景",s.source_scenario_label],["最大溃口水深",`${fmt(m.maximum_breach_flow_depth_m)} m`],["最大水深时刻",`${fmt(m.time_of_maximum_breach_flow_depth_s/3600,3)} h`],["峰值流量",`${fmt(m.peak_discharge_m3_s)} m³/s`],["峰值时刻",`${fmt(m.time_of_peak_discharge_s/3600,3)} h`],["积分体积",`${fmt(m.integrated_discharge_volume_m3,0)} m³`],[">1% 峰值历时",`${fmt(m.duration_above_1pct_peak_s/3600,3)} h`],["参数映射",s.parameter_mapping_status]];$("metrics").innerHTML=rows.map(r=>`<tr><th>${r[0]}</th><td>${r[1]}</td></tr>`).join("")}
function coverage(){$("coverage").innerHTML=M.process_coverage.map(x=>`<div class="stage ${x.status.includes("field")?"field":x.status.includes("model")?"model":"none"}"><strong>${x.stage}</strong><span>${x.status}</span><span>${x.viewer_content}</span></div>`).join("")}
function evidence(){const e=M.evidence_quality_summary;if(!e){$("evidence").textContent="质量报告未加载";return}$("evidence").innerHTML=`<p><strong>${e.record_count}</strong> 条证据记录覆盖 <strong>${e.target_variable_count}</strong> 个 P0 目标变量。</p><p>available ${e.evidence_status_counts.available} · partial ${e.evidence_status_counts.partial} · gap ${e.evidence_status_counts.gap}</p><p>缺口：${e.gap_variable_ids.join("、")}</p><p class="flag no">当前场址仿真就绪：否</p>`}
function update(){const s=M.scenarios[scenarioIndex],p=s.display_series[frameIndex];slider.value=frameIndex;$("hydro-title").textContent=`${s.source_scenario_label} 参考过程线`;$("time").textContent=`t=${fmt(p.time_s/3600,3)} h · 帧 ${frameIndex+1}/${s.display_series.length}`;$("flow").textContent=`${fmt(p.discharge_m3_s)} m³/s`;$("depth").textContent=`${fmt(p.breach_flow_depth_m)} m`;$("volume").textContent=`${fmt(p.cumulative_outflow_volume_m3,0)} m³`;$("peak").textContent=`${fmt(s.exact_metrics.peak_discharge_m3_s)} m³/s`;hydro();compare();table(s)}
sel.addEventListener("change",e=>{scenarioIndex=+e.target.value;frameIndex=0;update()});slider.addEventListener("input",e=>{frameIndex=+e.target.value;update()});play.addEventListener("click",()=>{if(timer){clearInterval(timer);timer=null;play.textContent="▶ 播放";return}play.textContent="❚❚ 暂停";timer=setInterval(()=>{frameIndex=(frameIndex+1)%M.time_axis.display_frame_count;update()},+$("speed").value)});$("speed").addEventListener("change",()=>{if(timer){clearInterval(timer);timer=setInterval(()=>{frameIndex=(frameIndex+1)%M.time_axis.display_frame_count;update()},+$("speed").value)}});window.addEventListener("resize",()=>{map();update()});
$("limits").innerHTML=M.limitations.map(x=>`<li>${x}</li>`).join("");coverage();evidence();scenarioIndex=M.scenarios.reduce((best,s,i)=>s.exact_metrics.peak_discharge_m3_s>M.scenarios[best].exact_metrics.peak_discharge_m3_s?i:best,0);sel.value=scenarioIndex;frameIndex=M.scenarios[scenarioIndex].display_series.reduce((best,p,i)=>p.discharge_m3_s>M.scenarios[scenarioIndex].display_series[best].discharge_m3_s?i:best,0);map();update();
</script>
</body></html>'''
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        template.replace("__MANIFEST__", payload.replace("</", "<\\/")),
        encoding="utf-8",
    )


def export_tsho_reference_viewer(
    bathymetry_path: Path,
    reference_flow_path: Path,
    *,
    evidence_quality_path: Path | None,
    manifest_path: Path,
    png_path: Path,
    html_path: Path,
    expected_bathymetry_sha256: str | None = BATHYMETRY_SHA256,
    expected_reference_sha256: str | None = EXPECTED_SOURCE_SHA256,
) -> dict[str, Any]:
    manifest = build_tsho_reference_viewer_manifest(
        bathymetry_path,
        reference_flow_path,
        evidence_quality_path=evidence_quality_path,
        expected_bathymetry_sha256=expected_bathymetry_sha256,
        expected_reference_sha256=expected_reference_sha256,
    )
    write_json(manifest_path, manifest)
    selected_scenario_id = render_tsho_reference_overview(manifest, png_path)
    write_tsho_reference_viewer(manifest, html_path)
    return {
        "viewer_id": VIEWER_ID,
        "manifest": str(manifest_path),
        "png": str(png_path),
        "html": str(html_path),
        "scenario_count": len(manifest["scenarios"]),
        "full_bathymetry_point_count": manifest["bathymetry"][
            "full_point_count"
        ],
        "display_bathymetry_point_count": manifest["bathymetry"][
            "display_point_count"
        ],
        "full_time_sample_count": manifest["time_axis"]["full_sample_count"],
        "display_frame_count": manifest["time_axis"]["display_frame_count"],
        "selected_static_scenario_id": selected_scenario_id,
        "all_quality_checks_passed": manifest["all_quality_checks_passed"],
        "viewer_semantics": manifest["viewer_semantics"],
    }
