from __future__ import annotations

import copy
import math
from pathlib import Path
from typing import Any

from .executor import build_hybrid_p1_p2_p3_p4_pipeline
from .serialization import content_hash
from .types import PipelineRunResult


LAKE_LEVEL_INTERVENTION_SOURCE = "https://doi.org/10.1029/2022JF006826"
METAMORPHIC_TESTING_SOURCE = "https://doi.org/10.5194/hess-28-2505-2024"


def _lowering_token(lowering_m: float) -> str:
    rendered = f"{lowering_m:g}".replace("-", "NEG").replace(".", "P")
    return f"{rendered}M"


def _changed_paths(left: Any, right: Any, prefix: str = "") -> list[str]:
    if isinstance(left, dict) and isinstance(right, dict):
        paths: list[str] = []
        for key in sorted(set(left) | set(right)):
            path = f"{prefix}.{key}" if prefix else key
            if key not in left or key not in right:
                paths.append(path)
            else:
                paths.extend(_changed_paths(left[key], right[key], path))
        return paths
    if isinstance(left, list) and isinstance(right, list):
        if len(left) != len(right):
            return [prefix]
        paths = []
        for index, (left_value, right_value) in enumerate(zip(left, right)):
            paths.extend(
                _changed_paths(left_value, right_value, f"{prefix}[{index}]")
            )
        return paths
    return [] if left == right else [prefix]


def create_lake_level_lowering_scenario(
    baseline: dict[str, Any],
    *,
    lowering_m: float,
    scenario_id: str | None = None,
) -> dict[str, Any]:
    """Create a controlled lake-surface/freeboard counterfactual.

    The v0.1 intervention isolates the geometric mitigation effect: lake surface
    elevation is lowered and freeboard is increased by the same amount. Lake
    volume, impact depth, bathymetry, trigger and material variables stay fixed
    because the prototype has no site hypsometry model yet.
    """

    lowering = float(lowering_m)
    if not math.isfinite(lowering) or lowering <= 0.0:
        raise ValueError("lowering_m must be finite and positive.")

    scenario = copy.deepcopy(baseline)
    lake = scenario["environment"]["lake"]
    dam = scenario["environment"]["dam"]
    baseline_surface = float(lake["surface_elevation_m"])
    crest = float(dam["crest_elevation_m"])
    baseline_freeboard = float(dam["freeboard_m"])
    expected_baseline_freeboard = crest - baseline_surface
    if abs(expected_baseline_freeboard - baseline_freeboard) > 0.1:
        raise ValueError(
            "Baseline freeboard is inconsistent with crest minus lake surface."
        )

    intervened_surface = baseline_surface - lowering
    intervened_freeboard = crest - intervened_surface
    token = _lowering_token(lowering)
    scenario["scenario_id"] = scenario_id or (
        f"{baseline['scenario_id']}_LAKE_LEVEL_MINUS_{token}"
    )
    scenario["scenario_type"] = "counterfactual"
    scenario["parent_scenario_id"] = baseline["scenario_id"]
    scenario["intervention"] = {
        "variable_id": "lake_surface_elevation_m",
        "baseline_value": baseline_surface,
        "intervened_value": intervened_surface,
        "other_variables_fixed": True,
    }
    lake["surface_elevation_m"] = intervened_surface
    dam["freeboard_m"] = intervened_freeboard

    expected_changes = {
        "scenario_id",
        "scenario_type",
        "parent_scenario_id",
        "intervention",
        "environment.lake.surface_elevation_m",
        "environment.dam.freeboard_m",
    }
    actual_changes = set(_changed_paths(baseline, scenario))
    if actual_changes != expected_changes:
        raise RuntimeError(
            "Counterfactual minimality violation: "
            f"expected {sorted(expected_changes)}, received {sorted(actual_changes)}"
        )
    return scenario


def _maximum_water_level(result: PipelineRunResult) -> float:
    series = result.stage_results["P2"].outputs["dam_front_water_level_ts"]
    return max(float(point["water_level_elevation_m"]) for point in series)


def _upper_interval_value(
    result: PipelineRunResult,
    stage: str,
    output_name: str,
) -> float:
    values = result.stage_results[stage].outputs[output_name]
    return float(values[1])


def materialize_executed_scenario(
    scenario: dict[str, Any],
    result: PipelineRunResult,
) -> dict[str, Any]:
    """Attach actual stage results without mutating the execution input."""

    materialized = copy.deepcopy(scenario)
    run_uri = f"simulation_runs/{result.scenario_id}/{result.run_id}"
    materialized["workflow"] = {
        "workflow_id": "P0_P4_LOW_COST_PHYSICAL_V0_1",
        "modules": [
            {
                "stage": stage,
                "model_id": stage_result.module_id,
                "model_version": stage_result.module_version,
                "status": stage_result.status.value,
                "parameters": {},
            }
            for stage, stage_result in result.stage_results.items()
        ],
    }
    materialized["process_results"] = [
        {
            "stage": stage,
            "status": stage_result.status.value,
            "model_id": stage_result.module_id,
            "outputs": stage_result.outputs,
            "artifact_uris": [f"{run_uri}/stages/{stage}.json"],
            "label_confidence": (
                stage_result.outputs.get("label_confidence")
                if stage_result.outputs.get("label_confidence")
                in {"high", "medium", "low", "exploratory"}
                else "low"
            ),
        }
        for stage, stage_result in result.stage_results.items()
    ]
    materialized["uncertainty"] = {
        "input_uncertainty": materialized["uncertainty"]["input_uncertainty"],
        "model_uncertainty": [
            {
                "variable_id": stage_result.module_id,
                "representation": "unknown",
                "details": stage_result.uncertainty,
            }
            for stage_result in result.stage_results.values()
        ],
        "output_uncertainty": [
            {
                "variable_id": f"{stage}_outputs",
                "representation": "unknown",
                "details": stage_result.uncertainty,
            }
            for stage, stage_result in result.stage_results.items()
        ],
    }
    allowed_applicability_statuses = {
        "in_domain",
        "near_boundary",
        "out_of_domain",
        "unknown",
    }
    materialized["applicability"] = [
        {
            "model_id": stage_result.module_id,
            "status": (
                stage_result.applicability.get("status")
                if stage_result.applicability.get("status")
                in allowed_applicability_statuses
                else "unknown"
            ),
            "reason": stage_result.applicability.get("reason")
            or stage_result.applicability.get("intended_use")
            or "Stage applicability was evaluated during this run.",
        }
        for stage_result in result.stage_results.values()
    ]
    p3 = result.stage_results["P3"].outputs
    p4 = result.stage_results["P4"].outputs
    materialized["outcome"] = {
        "summary": (
            f"P3={p3.get('overtopping_state')}; "
            f"P4={p4.get('erosion_state')}; "
            "结果来自低成本弱耦合筛选链，不是场址危险性真值。"
        )
    }
    materialized["visualization"]["snapshot_manifest_uri"] = (
        f"{run_uri}/snapshots/process_timeline.json"
    )
    materialized["provenance"]["created_at"] = result.manifest["completed_at"]
    materialized["provenance"]["created_by"] = (
        "R013 lake-level lowering counterfactual runner"
    )
    materialized["provenance"]["code_version"] = result.manifest["code_version"]
    return materialized


def compare_lake_level_lowering_pair(
    baseline_scenario: dict[str, Any],
    counterfactual_scenario: dict[str, Any],
    baseline_result: PipelineRunResult,
    counterfactual_result: PipelineRunResult,
) -> dict[str, Any]:
    baseline_surface = float(
        baseline_scenario["environment"]["lake"]["surface_elevation_m"]
    )
    counterfactual_surface = float(
        counterfactual_scenario["environment"]["lake"]["surface_elevation_m"]
    )
    lowering = baseline_surface - counterfactual_surface
    changed_paths = _changed_paths(baseline_scenario, counterfactual_scenario)

    baseline_p1 = baseline_result.stage_results["P1"].outputs
    counterfactual_p1 = counterfactual_result.stage_results["P1"].outputs
    baseline_p2 = baseline_result.stage_results["P2"].outputs
    counterfactual_p2 = counterfactual_result.stage_results["P2"].outputs
    baseline_p3 = baseline_result.stage_results["P3"].outputs
    counterfactual_p3 = counterfactual_result.stage_results["P3"].outputs
    baseline_p4 = baseline_result.stage_results["P4"].outputs
    counterfactual_p4 = counterfactual_result.stage_results["P4"].outputs

    baseline_levels = baseline_p2["dam_front_water_level_ts"]
    counterfactual_levels = counterfactual_p2["dam_front_water_level_ts"]
    paired_level_shift = len(baseline_levels) == len(counterfactual_levels) and all(
        math.isclose(
            float(base["water_level_elevation_m"])
            - float(intervened["water_level_elevation_m"]),
            lowering,
            abs_tol=1e-6,
        )
        and math.isclose(
            float(base["level_increment_m"]),
            float(intervened["level_increment_m"]),
            abs_tol=1e-9,
        )
        for base, intervened in zip(baseline_levels, counterfactual_levels)
    )

    overtopping_order = {
        "no_overtopping": 0,
        "pulse_overtopping": 1,
        "sustained_overflow": 2,
    }
    erosion_order = {"none": 0, "local_erosion": 1, "sustained_erosion": 2}
    expected_changes = {
        "scenario_id",
        "scenario_type",
        "parent_scenario_id",
        "intervention",
        "environment.lake.surface_elevation_m",
        "environment.dam.freeboard_m",
    }
    checks = {
        "both_runs_completed": (
            baseline_result.status == "succeeded"
            and counterfactual_result.status == "succeeded"
        ),
        "counterfactual_is_minimal": set(changed_paths) == expected_changes,
        "freeboard_increased_by_lowering": math.isclose(
            float(counterfactual_scenario["environment"]["dam"]["freeboard_m"])
            - float(baseline_scenario["environment"]["dam"]["freeboard_m"]),
            lowering,
            abs_tol=1e-9,
        ),
        "p1_outputs_invariant": baseline_p1 == counterfactual_p1,
        "p2_scalar_wave_invariant": math.isclose(
            float(baseline_p2["dam_front_wave_height_m"]),
            float(counterfactual_p2["dam_front_wave_height_m"]),
            abs_tol=1e-9,
        )
        and math.isclose(
            float(baseline_p2["dam_front_arrival_time_s"]),
            float(counterfactual_p2["dam_front_arrival_time_s"]),
            abs_tol=1e-9,
        ),
        "p2_absolute_level_shift_matches_intervention": paired_level_shift,
        "p3_peak_discharge_nonincreasing": (
            float(counterfactual_p3["overtopping_peak_discharge_m3_s"])
            <= float(baseline_p3["overtopping_peak_discharge_m3_s"])
        ),
        "p3_volume_nonincreasing": (
            float(counterfactual_p3["overtopping_volume_m3"])
            <= float(baseline_p3["overtopping_volume_m3"])
        ),
        "p3_duration_nonincreasing": (
            float(counterfactual_p3["overtopping_duration_s"])
            <= float(baseline_p3["overtopping_duration_s"])
        ),
        "p3_state_not_more_severe": (
            overtopping_order[counterfactual_p3["overtopping_state"]]
            <= overtopping_order[baseline_p3["overtopping_state"]]
        ),
        "p4_shear_nonincreasing": (
            _upper_interval_value(
                counterfactual_result,
                "P4",
                "maximum_bed_shear_stress_interval_pa",
            )
            <= _upper_interval_value(
                baseline_result,
                "P4",
                "maximum_bed_shear_stress_interval_pa",
            )
        ),
        "p4_erosion_depth_nonincreasing": (
            _upper_interval_value(
                counterfactual_result,
                "P4",
                "erosion_depth_interval_m",
            )
            <= _upper_interval_value(
                baseline_result,
                "P4",
                "erosion_depth_interval_m",
            )
        ),
        "p4_state_not_more_severe": (
            erosion_order[counterfactual_p4["erosion_state"]]
            <= erosion_order[baseline_p4["erosion_state"]]
        ),
    }

    metrics = {
        "lake_surface_elevation_m": {
            "baseline": baseline_surface,
            "counterfactual": counterfactual_surface,
            "delta": counterfactual_surface - baseline_surface,
        },
        "dam_freeboard_m": {
            "baseline": baseline_scenario["environment"]["dam"]["freeboard_m"],
            "counterfactual": counterfactual_scenario["environment"]["dam"][
                "freeboard_m"
            ],
        },
        "p2_maximum_water_level_elevation_m": {
            "baseline": _maximum_water_level(baseline_result),
            "counterfactual": _maximum_water_level(counterfactual_result),
        },
        "p3_overtopping": {
            "baseline_state": baseline_p3["overtopping_state"],
            "counterfactual_state": counterfactual_p3["overtopping_state"],
            "baseline_peak_discharge_m3_s": baseline_p3[
                "overtopping_peak_discharge_m3_s"
            ],
            "counterfactual_peak_discharge_m3_s": counterfactual_p3[
                "overtopping_peak_discharge_m3_s"
            ],
            "baseline_volume_m3": baseline_p3["overtopping_volume_m3"],
            "counterfactual_volume_m3": counterfactual_p3["overtopping_volume_m3"],
            "baseline_duration_s": baseline_p3["overtopping_duration_s"],
            "counterfactual_duration_s": counterfactual_p3["overtopping_duration_s"],
        },
        "p4_erosion": {
            "baseline_state": baseline_p4["erosion_state"],
            "counterfactual_state": counterfactual_p4["erosion_state"],
            "baseline_depth_interval_m": baseline_p4["erosion_depth_interval_m"],
            "counterfactual_depth_interval_m": counterfactual_p4[
                "erosion_depth_interval_m"
            ],
            "baseline_shear_interval_pa": baseline_p4[
                "maximum_bed_shear_stress_interval_pa"
            ],
            "counterfactual_shear_interval_pa": counterfactual_p4[
                "maximum_bed_shear_stress_interval_pa"
            ],
        },
    }
    return {
        "schema_version": "0.1",
        "pair_id": (
            f"{baseline_scenario['scenario_id']}__VS__"
            f"{counterfactual_scenario['scenario_id']}"
        ),
        "intervention": {
            "type": "controlled_lake_surface_lowering_freeboard_counterfactual",
            "lowering_m": lowering,
            "source": LAKE_LEVEL_INTERVENTION_SOURCE,
            "metamorphic_testing_source": METAMORPHIC_TESTING_SOURCE,
            "hypsometry_aware": False,
            "held_fixed": [
                "lake_volume_m3",
                "impact_water_depth_m",
                "bathymetry",
                "trigger",
                "dam_material",
                "model_versions",
            ],
        },
        "scenario_hashes": {
            "baseline_sha256": content_hash(baseline_scenario),
            "counterfactual_sha256": content_hash(counterfactual_scenario),
        },
        "run_references": {
            "baseline_run_id": baseline_result.run_id,
            "counterfactual_run_id": counterfactual_result.run_id,
            "baseline_run_uri": (
                f"simulation_runs/{baseline_result.scenario_id}/{baseline_result.run_id}"
            ),
            "counterfactual_run_uri": (
                "simulation_runs/"
                f"{counterfactual_result.scenario_id}/{counterfactual_result.run_id}"
            ),
        },
        "changed_paths": changed_paths,
        "metrics": metrics,
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "label_semantics": (
            "controlled_counterfactual_for_process_consistency_not_site_hazard_truth"
        ),
        "limitations": [
            "Lake volume and impact water depth are held fixed because no site hypsometry model is available.",
            "P2 omits reflected waves, bathymetric shoaling, refraction, and multi-wave interference.",
            "P4 is an erosion screen and does not simulate a final breach hydrograph.",
        ],
    }


def run_lake_level_lowering_pair(
    baseline_scenario: dict[str, Any],
    *,
    lowering_m: float,
    project_root: Path,
    output_root: Path,
    effective_weir_length_m: float = 25.0,
    seed: int = 42,
) -> tuple[dict[str, Any], PipelineRunResult, PipelineRunResult, dict[str, Any]]:
    counterfactual = create_lake_level_lowering_scenario(
        baseline_scenario,
        lowering_m=lowering_m,
    )
    pipeline = build_hybrid_p1_p2_p3_p4_pipeline(
        project_root=project_root,
        effective_weir_length_m=effective_weir_length_m,
    )
    baseline_result = pipeline.run(
        copy.deepcopy(baseline_scenario),
        output_root=output_root,
        seed=seed,
    )
    counterfactual_result = pipeline.run(
        counterfactual,
        output_root=output_root,
        seed=seed,
    )
    comparison = compare_lake_level_lowering_pair(
        baseline_scenario,
        counterfactual,
        baseline_result,
        counterfactual_result,
    )
    return counterfactual, baseline_result, counterfactual_result, comparison
