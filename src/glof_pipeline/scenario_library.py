from __future__ import annotations

import copy
import csv
import math
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable

from .counterfactual import create_lake_level_lowering_scenario
from .executor import build_hybrid_p1_p2_p3_p4_pipeline
from .serialization import content_hash, write_json


DEFAULT_VOLUME_SCALES = (0.75, 1.0, 1.25)
DEFAULT_LOWERINGS_M = (0.0, 0.5, 1.0, 1.5, 2.0, 5.0)


def _token(value: float) -> str:
    return f"{value:g}".replace("-", "NEG").replace(".", "P")


def create_volume_scaled_scenario(
    baseline: dict[str, Any],
    *,
    volume_scale: float,
) -> dict[str, Any]:
    scale = float(volume_scale)
    if not math.isfinite(scale) or scale <= 0.0:
        raise ValueError("volume_scale must be finite and positive.")
    scenario = copy.deepcopy(baseline)
    original = float(baseline["trigger"]["effective_entry_volume_m3"])
    changed = original * scale
    source = float(baseline["trigger"]["source_volume_m3"])
    if changed > source:
        raise ValueError("Scaled effective entry volume cannot exceed source volume.")
    scenario["scenario_id"] = (
        f"{baseline['scenario_id']}_VOLSCALE_{_token(scale)}"
    )
    scenario["scenario_type"] = "stress_test"
    scenario["parent_scenario_id"] = baseline["scenario_id"]
    scenario["intervention"] = {
        "variable_id": "effective_entry_volume_m3",
        "baseline_value": original,
        "intervened_value": changed,
        "other_variables_fixed": True,
    }
    scenario["trigger"]["effective_entry_volume_m3"] = changed
    return scenario


def generate_scenario_design(
    baseline: dict[str, Any],
    *,
    volume_scales: Iterable[float] = DEFAULT_VOLUME_SCALES,
    lowerings_m: Iterable[float] = DEFAULT_LOWERINGS_M,
) -> list[dict[str, Any]]:
    design = []
    for scale in volume_scales:
        volume_base = create_volume_scaled_scenario(
            baseline,
            volume_scale=float(scale),
        )
        for lowering in lowerings_m:
            lowering_value = float(lowering)
            if lowering_value < 0.0 or not math.isfinite(lowering_value):
                raise ValueError("lowerings_m must be finite and nonnegative.")
            if lowering_value == 0.0:
                scenario = copy.deepcopy(volume_base)
            else:
                lowering_parent = copy.deepcopy(volume_base)
                lowering_parent["intervention"] = None
                scenario = create_lake_level_lowering_scenario(
                    lowering_parent,
                    lowering_m=lowering_value,
                    scenario_id=(
                        f"{volume_base['scenario_id']}_LAKE_MINUS_"
                        f"{_token(lowering_value)}M"
                    ),
                )
            design.append(
                {
                    "design_id": (
                        f"VOL_{_token(float(scale))}__LOWER_"
                        f"{_token(lowering_value)}M"
                    ),
                    "factors": {
                        "effective_entry_volume_scale": float(scale),
                        "lake_level_lowering_m": lowering_value,
                    },
                    "scenario": scenario,
                }
            )
    ids = [item["scenario"]["scenario_id"] for item in design]
    if len(ids) != len(set(ids)):
        raise RuntimeError("Scenario design contains duplicate scenario IDs.")
    return design


def _summarize_run(item: dict[str, Any], result) -> dict[str, Any]:
    scenario = item["scenario"]
    p1 = result.stage_results["P1"]
    p2 = result.stage_results["P2"]
    p3 = result.stage_results["P3"]
    p4 = result.stage_results["P4"]
    levels = p2.outputs.get("dam_front_water_level_ts", [])
    max_level = max(
        (float(point["water_level_elevation_m"]) for point in levels),
        default=None,
    )
    erosion_interval = p4.outputs.get("erosion_depth_interval_m", [0.0, 0.0])
    bindings = {
        stage: {
            "model_id": stage_result.module_id,
            "model_version": stage_result.module_version,
            "status": stage_result.status.value,
        }
        for stage, stage_result in result.stage_results.items()
    }
    return {
        "design_id": item["design_id"],
        "scenario_id": scenario["scenario_id"],
        "parent_scenario_id": scenario.get("parent_scenario_id"),
        **item["factors"],
        "effective_entry_volume_m3": scenario["trigger"][
            "effective_entry_volume_m3"
        ],
        "lake_surface_elevation_m": scenario["environment"]["lake"][
            "surface_elevation_m"
        ],
        "dam_freeboard_m": scenario["environment"]["dam"]["freeboard_m"],
        "run_status": result.status,
        "run_id": result.run_id,
        "run_uri": f"simulation_runs/{result.scenario_id}/{result.run_id}",
        "scenario_sha256": content_hash(scenario),
        "physical_input_sha256": content_hash(
            {"environment": scenario["environment"], "trigger": scenario["trigger"]}
        ),
        "code_version": result.manifest["code_version"],
        "p1_status": p1.status.value,
        "p1_near_field_wave_height_m": p1.outputs.get("initial_wave_height_m"),
        "p2_status": p2.status.value,
        "p2_maximum_water_level_elevation_m": max_level,
        "p3_status": p3.status.value,
        "p3_overtopping_state": p3.outputs.get("overtopping_state"),
        "p3_peak_discharge_m3_s": p3.outputs.get(
            "overtopping_peak_discharge_m3_s"
        ),
        "p3_overtopping_volume_m3": p3.outputs.get("overtopping_volume_m3"),
        "p4_status": p4.status.value,
        "p4_erosion_state": p4.outputs.get("erosion_state"),
        "p4_erosion_depth_upper_m": float(erosion_interval[-1]),
        "stage_bindings": bindings,
    }


def execute_scenario_design(
    design: list[dict[str, Any]],
    *,
    project_root: Path,
    output_root: Path,
    seed: int = 42,
) -> list[dict[str, Any]]:
    pipeline = build_hybrid_p1_p2_p3_p4_pipeline(
        project_root=project_root,
        effective_weir_length_m=25.0,
    )
    rows = []
    for item in design:
        result = pipeline.run(
            copy.deepcopy(item["scenario"]),
            output_root=output_root,
            seed=seed,
        )
        rows.append(_summarize_run(item, result))
    return rows


def find_critical_lowering(
    volume_scenario: dict[str, Any],
    *,
    project_root: Path,
    output_root: Path,
    upper_m: float = 5.0,
    tolerance_m: float = 0.001,
    max_iterations: int = 20,
    seed: int = 42,
) -> dict[str, Any]:
    pipeline = build_hybrid_p1_p2_p3_p4_pipeline(
        project_root=project_root,
        effective_weir_length_m=25.0,
    )

    def evaluate(lowering_m: float) -> dict[str, Any]:
        lowering_parent = copy.deepcopy(volume_scenario)
        lowering_parent["intervention"] = None
        scenario = (
            copy.deepcopy(volume_scenario)
            if lowering_m == 0.0
            else create_lake_level_lowering_scenario(
                lowering_parent,
                lowering_m=lowering_m,
                scenario_id=(
                    f"{volume_scenario['scenario_id']}_CRITICAL_"
                    f"{_token(lowering_m)}M"
                ),
            )
        )
        result = pipeline.run(scenario, output_root=output_root, seed=seed)
        p3 = result.stage_results["P3"].outputs
        return {
            "lowering_m": lowering_m,
            "run_status": result.status,
            "overtopping_state": p3["overtopping_state"],
            "peak_discharge_m3_s": p3["overtopping_peak_discharge_m3_s"],
            "scenario_id": scenario["scenario_id"],
        }

    low = 0.0
    high = float(upper_m)
    low_result = evaluate(low)
    high_result = evaluate(high)
    if low_result["overtopping_state"] == "no_overtopping":
        return {
            "status": "already_no_overtopping",
            "threshold_interval_m": [0.0, 0.0],
            "iterations": [low_result],
        }
    if high_result["overtopping_state"] != "no_overtopping":
        return {
            "status": "not_bracketed",
            "threshold_interval_m": [low, high],
            "iterations": [low_result, high_result],
        }
    iterations = [low_result, high_result]
    for _ in range(max_iterations):
        if high - low <= tolerance_m:
            break
        middle = (low + high) / 2.0
        middle_result = evaluate(middle)
        iterations.append(middle_result)
        if middle_result["overtopping_state"] == "no_overtopping":
            high = middle
            high_result = middle_result
        else:
            low = middle
            low_result = middle_result
    return {
        "status": "bracketed",
        "threshold_interval_m": [low, high],
        "threshold_estimate_m": high,
        "interval_width_m": high - low,
        "last_overtopping": low_result,
        "first_no_overtopping": high_result,
        "iterations": iterations,
    }


def assess_scenario_library_quality(
    rows: list[dict[str, Any]],
    critical_results: list[dict[str, Any]],
) -> dict[str, Any]:
    total = len(rows)
    succeeded = sum(row["run_status"] == "succeeded" for row in rows)
    ids = [row["scenario_id"] for row in rows]
    hashes = [row["scenario_sha256"] for row in rows]
    physical_hashes = [row["physical_input_sha256"] for row in rows]
    required_fields = (
        "scenario_id",
        "effective_entry_volume_scale",
        "lake_level_lowering_m",
        "lake_surface_elevation_m",
        "dam_freeboard_m",
        "run_status",
        "p3_overtopping_state",
        "p4_erosion_state",
    )
    complete_rows = sum(
        all(row.get(field) is not None for field in required_fields) for row in rows
    )
    provenance_complete = sum(
        bool(row["code_version"])
        and set(row["stage_bindings"]) == {"P0", "P1", "P2", "P3", "P4"}
        and all(
            binding["model_id"] and binding["model_version"]
            for binding in row["stage_bindings"].values()
        )
        for row in rows
    )
    grouped: dict[float, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[row["effective_entry_volume_scale"]].append(row)
    violations = []
    minimality_failures = []
    for scale, group in grouped.items():
        ordered = sorted(group, key=lambda row: row["lake_level_lowering_m"])
        group_base = ordered[0]
        for row in ordered:
            lowering = float(row["lake_level_lowering_m"])
            minimal = (
                math.isclose(
                    float(row["lake_surface_elevation_m"]),
                    float(group_base["lake_surface_elevation_m"]) - lowering,
                    abs_tol=1e-9,
                )
                and math.isclose(
                    float(row["dam_freeboard_m"]),
                    float(group_base["dam_freeboard_m"]) + lowering,
                    abs_tol=1e-9,
                )
                and math.isclose(
                    float(row["effective_entry_volume_m3"]),
                    float(group_base["effective_entry_volume_m3"]),
                    abs_tol=1e-9,
                )
            )
            if not minimal:
                minimality_failures.append(row["scenario_id"])
        for left, right in zip(ordered, ordered[1:]):
            for field in (
                "p2_maximum_water_level_elevation_m",
                "p3_peak_discharge_m3_s",
                "p3_overtopping_volume_m3",
                "p4_erosion_depth_upper_m",
            ):
                if float(right[field]) > float(left[field]) + 1e-9:
                    violations.append(
                        {
                            "volume_scale": scale,
                            "from_lowering_m": left["lake_level_lowering_m"],
                            "to_lowering_m": right["lake_level_lowering_m"],
                            "field": field,
                        }
                    )
    p3_states = sorted({row["p3_overtopping_state"] for row in rows})
    p4_states = sorted({row["p4_erosion_state"] for row in rows})
    bracketed = sum(item["status"] == "bracketed" for item in critical_results)
    checks = {
        "nonempty": total > 0,
        "all_runs_succeeded": succeeded == total,
        "scenario_id_unique": len(ids) == len(set(ids)),
        "scenario_hash_unique": len(hashes) == len(set(hashes)),
        "physical_input_unique": len(physical_hashes) == len(set(physical_hashes)),
        "required_fields_complete": complete_rows == total,
        "p3_state_coverage": {"pulse_overtopping", "no_overtopping"}.issubset(
            set(p3_states)
        ),
        "p4_state_coverage": {"local_erosion", "none"}.issubset(set(p4_states)),
        "directionality_consistent": not violations,
        "counterfactual_minimality_complete": not minimality_failures,
        "provenance_complete": provenance_complete == total,
        "all_critical_searches_bracketed": bracketed == len(critical_results),
    }
    return {
        "schema_version": "0.1",
        "dataset_grain": "one_row_per_executed_scenario",
        "primary_key": "scenario_id",
        "row_count": total,
        "metrics": {
            "valid_run_rate": succeeded / total if total else 0.0,
            "duplicate_id_rate": (total - len(set(ids))) / total if total else 0.0,
            "duplicate_hash_rate": (total - len(set(hashes))) / total if total else 0.0,
            "duplicate_physical_input_rate": (
                (total - len(set(physical_hashes))) / total if total else 0.0
            ),
            "required_field_completeness_rate": complete_rows / total if total else 0.0,
            "counterfactual_minimality_rate": (
                (total - len(minimality_failures)) / total if total else 0.0
            ),
            "provenance_completeness_rate": provenance_complete / total if total else 0.0,
            "directionality_violation_count": len(violations),
            "critical_search_success_rate": (
                bracketed / len(critical_results) if critical_results else 0.0
            ),
        },
        "state_coverage": {"P3": p3_states, "P4": p4_states},
        "directionality_violations": violations,
        "minimality_failures": minimality_failures,
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "limitations": [
            "This is a deterministic stratified pilot library, not a probability sample.",
            "Only effective entry volume and controlled lake-level lowering vary.",
            "The physical-model limitations of P1-P4 remain unchanged.",
        ],
    }


def write_catalog_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    fields = [key for key in rows[0] if key != "stage_bindings"]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows({key: row[key] for key in fields} for row in rows)


def export_scenario_library(
    baseline: dict[str, Any],
    *,
    project_root: Path,
    output_root: Path,
    artifact_root: Path,
) -> dict[str, Any]:
    design = generate_scenario_design(baseline)
    rows = execute_scenario_design(
        design,
        project_root=project_root,
        output_root=output_root,
    )
    critical = []
    for scale in DEFAULT_VOLUME_SCALES:
        result = find_critical_lowering(
            create_volume_scaled_scenario(baseline, volume_scale=scale),
            project_root=project_root,
            output_root=output_root,
        )
        result["effective_entry_volume_scale"] = scale
        critical.append(result)
    quality = assess_scenario_library_quality(rows, critical)
    catalog = {
        "schema_version": "0.1",
        "design": {
            "type": "deterministic_stratified_control_design",
            "effective_entry_volume_scales": list(DEFAULT_VOLUME_SCALES),
            "lake_level_lowerings_m": list(DEFAULT_LOWERINGS_M),
            "scenario_count": len(rows),
        },
        "rows": rows,
    }
    write_json(artifact_root / "scenario_catalog_v0.1.json", catalog)
    write_catalog_csv(artifact_root / "scenario_catalog_v0.1.csv", rows)
    write_json(artifact_root / "critical_lowering_results_v0.1.json", critical)
    write_json(artifact_root / "quality_report_v0.1.json", quality)
    return {
        "catalog": catalog,
        "critical_results": critical,
        "quality_report": quality,
    }
