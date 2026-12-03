from __future__ import annotations

import copy
import math
from pathlib import Path
from typing import Any

import jsonschema

from .counterfactual import create_lake_level_lowering_scenario
from .executor import build_hybrid_p1_p2_p3_p4_pipeline
from .scenario_library import create_volume_scaled_scenario
from .serialization import content_hash, write_json


AUDIT_ID = "GLOF_HIGH_FIDELITY_AUDIT_V0_1"


def high_fidelity_submission_schema() -> dict[str, Any]:
    nullable_number = {"type": ["number", "null"]}
    nullable_nonnegative = {
        "type": ["number", "null"],
        "minimum": 0.0,
    }
    nullable_hash = {
        "type": ["string", "null"],
        "pattern": "^[0-9a-f]{64}$",
    }
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "https://example.org/glof/high_fidelity_submission_v0.1.json",
        "title": "GLOF high-fidelity audit submission v0.1",
        "type": "object",
        "additionalProperties": False,
        "required": [
            "schema_version",
            "submission_kind",
            "submission_id",
            "case_id",
            "solver",
            "status",
            "covered_stages",
            "input_provenance",
            "outputs",
            "artifacts",
            "run_provenance",
            "limitations",
        ],
        "properties": {
            "schema_version": {"const": "0.1"},
            "submission_kind": {"enum": ["template", "result"]},
            "submission_id": {"type": "string", "minLength": 1},
            "case_id": {"type": "string", "pattern": "^HF_[AB][0-9]{2}$"},
            "solver": {
                "type": "object",
                "additionalProperties": False,
                "required": [
                    "name",
                    "version",
                    "fidelity_class",
                    "source_uri",
                    "configuration_sha256",
                ],
                "properties": {
                    "name": {"type": "string", "minLength": 1},
                    "version": {"type": "string", "minLength": 1},
                    "fidelity_class": {
                        "enum": [
                            "depth_averaged_2d",
                            "multiphase_depth_averaged",
                            "coupled_hydro_morphodynamic",
                            "three_dimensional_vof",
                            "other",
                        ]
                    },
                    "source_uri": {"type": "string", "minLength": 1},
                    "configuration_sha256": nullable_hash,
                },
            },
            "status": {"enum": ["succeeded", "partial", "failed"]},
            "covered_stages": {
                "type": "array",
                "items": {"enum": ["P0", "P1", "P2", "P3", "P4"]},
                "uniqueItems": True,
            },
            "input_provenance": {
                "type": "object",
                "additionalProperties": False,
                "required": [
                    "scenario_sha256",
                    "dem_sha256",
                    "bathymetry_sha256",
                    "mesh_sha256",
                    "parameter_bundle_sha256",
                ],
                "properties": {
                    "scenario_sha256": nullable_hash,
                    "dem_sha256": nullable_hash,
                    "bathymetry_sha256": nullable_hash,
                    "mesh_sha256": nullable_hash,
                    "parameter_bundle_sha256": nullable_hash,
                },
            },
            "outputs": {
                "type": "object",
                "additionalProperties": False,
                "required": [
                    "dam_front_max_water_level_elevation_m",
                    "overtopping_state",
                    "overtopping_peak_discharge_m3_s",
                    "overtopping_volume_m3",
                    "erosion_state",
                    "maximum_erosion_depth_m",
                ],
                "properties": {
                    "dam_front_max_water_level_elevation_m": nullable_number,
                    "overtopping_state": {
                        "type": ["string", "null"],
                        "enum": [
                            "no_overtopping",
                            "pulse_overtopping",
                            "sustained_overtopping",
                            "indeterminate",
                            None,
                        ],
                    },
                    "overtopping_peak_discharge_m3_s": nullable_nonnegative,
                    "overtopping_volume_m3": nullable_nonnegative,
                    "erosion_state": {
                        "type": ["string", "null"],
                        "enum": [
                            "none",
                            "local_erosion",
                            "progressive_erosion",
                            "breach_formed",
                            "indeterminate",
                            None,
                        ],
                    },
                    "maximum_erosion_depth_m": nullable_nonnegative,
                },
            },
            "artifacts": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["artifact_type", "uri", "sha256"],
                    "properties": {
                        "artifact_type": {
                            "enum": [
                                "time_series",
                                "spatial_field",
                                "mesh",
                                "log",
                                "configuration",
                                "visualization",
                                "other",
                            ]
                        },
                        "uri": {"type": "string", "minLength": 1},
                        "sha256": nullable_hash,
                    },
                },
            },
            "run_provenance": {
                "type": "object",
                "additionalProperties": False,
                "required": [
                    "created_at",
                    "runtime_seconds",
                    "hardware",
                    "operator",
                    "random_seed",
                ],
                "properties": {
                    "created_at": {"type": "string", "format": "date-time"},
                    "runtime_seconds": nullable_nonnegative,
                    "hardware": {"type": "string"},
                    "operator": {"type": "string"},
                    "random_seed": {"type": ["integer", "null"]},
                },
            },
            "limitations": {
                "type": "array",
                "items": {"type": "string", "minLength": 1},
            },
        },
    }


def validate_high_fidelity_submission(
    submission: dict[str, Any],
    *,
    schema: dict[str, Any] | None = None,
) -> list[str]:
    validator = jsonschema.Draft202012Validator(
        schema or high_fidelity_submission_schema(),
        format_checker=jsonschema.FormatChecker(),
    )
    return [
        f"{'/'.join(str(part) for part in error.absolute_path) or '<root>'}: "
        f"{error.message}"
        for error in sorted(validator.iter_errors(submission), key=str)
    ]


def _critical_lookup(
    critical_results: list[dict[str, Any]],
) -> dict[float, dict[str, Any]]:
    lookup = {
        float(item["effective_entry_volume_scale"]): item
        for item in critical_results
    }
    if set(lookup) != {0.75, 1.0, 1.25}:
        raise ValueError("Critical results must cover volume scales 0.75, 1.0, 1.25.")
    if any(item["status"] != "bracketed" for item in lookup.values()):
        raise ValueError("Every critical result must be bracketed.")
    return lookup


def select_audit_case_specs(
    critical_results: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    critical = _critical_lookup(critical_results)
    specs = [
        {
            "case_id": "HF_A01",
            "tier": "mandatory",
            "category": "typical_overtopping",
            "effective_entry_volume_scale": 1.0,
            "lake_level_lowering_m": 0.0,
            "source_scenario_id": "PALCACOCHA_TOY_001_VOLSCALE_1",
            "selection_reason": (
                "Central volume stratum with pulse overtopping and local erosion."
            ),
        },
        {
            "case_id": "HF_A02",
            "tier": "mandatory",
            "category": "clear_no_overtopping_control",
            "effective_entry_volume_scale": 1.0,
            "lake_level_lowering_m": 5.0,
            "source_scenario_id": (
                "PALCACOCHA_TOY_001_VOLSCALE_1_LAKE_MINUS_5M"
            ),
            "selection_reason": (
                "Central volume stratum far from the reduced-order overtopping boundary."
            ),
        },
        {
            "case_id": "HF_A03",
            "tier": "mandatory",
            "category": "high_forcing_erosion",
            "effective_entry_volume_scale": 1.25,
            "lake_level_lowering_m": 0.0,
            "source_scenario_id": "PALCACOCHA_TOY_001_VOLSCALE_1P25",
            "selection_reason": (
                "Largest pilot forcing with the highest reduced-order discharge and erosion."
            ),
        },
    ]
    critical_case_ids = {
        1.0: ("HF_A04", "HF_A05", "mandatory"),
        0.75: ("HF_B01", "HF_B02", "extended"),
        1.25: ("HF_B03", "HF_B04", "extended"),
    }
    for scale in (1.0, 0.75, 1.25):
        overtopping_id, no_overtopping_id, tier = critical_case_ids[scale]
        result = critical[scale]
        for case_id, side, category in (
            (overtopping_id, "last_overtopping", "critical_overtopping_side"),
            (no_overtopping_id, "first_no_overtopping", "critical_safe_side"),
        ):
            state = result[side]
            specs.append(
                {
                    "case_id": case_id,
                    "tier": tier,
                    "category": category,
                    "effective_entry_volume_scale": scale,
                    "lake_level_lowering_m": float(state["lowering_m"]),
                    "source_scenario_id": state["scenario_id"],
                    "selection_reason": (
                        f"Reduced-order {side.replace('_', ' ')} of the bracketed "
                        f"transition at volume scale {scale:g}."
                    ),
                    "critical_interval_m": result["threshold_interval_m"],
                }
            )
    return specs


def _scenario_from_spec(
    baseline: dict[str, Any],
    spec: dict[str, Any],
) -> dict[str, Any]:
    volume_base = create_volume_scaled_scenario(
        baseline,
        volume_scale=float(spec["effective_entry_volume_scale"]),
    )
    lowering = float(spec["lake_level_lowering_m"])
    if math.isclose(lowering, 0.0, abs_tol=1e-12):
        scenario = volume_base
    else:
        lowering_parent = copy.deepcopy(volume_base)
        lowering_parent["intervention"] = None
        scenario = create_lake_level_lowering_scenario(
            lowering_parent,
            lowering_m=lowering,
            scenario_id=spec["source_scenario_id"],
        )
    if scenario["scenario_id"] != spec["source_scenario_id"]:
        raise RuntimeError(
            f"Scenario ID mismatch for {spec['case_id']}: "
            f"{scenario['scenario_id']} != {spec['source_scenario_id']}."
        )
    return scenario


def _readiness(scenario: dict[str, Any], project_root: Path) -> dict[str, Any]:
    blockers = []
    dem = scenario["environment"]["dem"]
    dem_uri = dem.get("uri")
    if not dem_uri or not (project_root / dem_uri).exists():
        blockers.append(
            {
                "code": "MISSING_DEM",
                "field": "environment.dem.uri",
                "detail": f"Referenced DEM is unavailable: {dem_uri!r}.",
            }
        )
    if not scenario["environment"]["lake"].get("bathymetry_uri"):
        blockers.append(
            {
                "code": "MISSING_BATHYMETRY",
                "field": "environment.lake.bathymetry_uri",
                "detail": "No bathymetry or defensible lake-depth raster is provided.",
            }
        )
    vertical_datum = dem.get("vertical_datum")
    if not vertical_datum or "unspecified" in str(vertical_datum).lower():
        blockers.append(
            {
                "code": "UNSPECIFIED_VERTICAL_DATUM",
                "field": "environment.dem.vertical_datum",
                "detail": f"Vertical datum is not operational: {vertical_datum!r}.",
            }
        )
    if scenario["trigger"].get("source_type") != "observed":
        blockers.append(
            {
                "code": "ASSUMED_TRIGGER_INPUTS",
                "field": "trigger.source_type",
                "detail": "Trigger geometry and kinematics are synthetic/assumed.",
            }
        )
    if scenario["environment"]["dam"].get("material_source_type") != "observed":
        blockers.append(
            {
                "code": "ASSUMED_DAM_MATERIAL",
                "field": "environment.dam.material_source_type",
                "detail": "Dam material inputs are analogue assumptions, not site observations.",
            }
        )
    return {
        "ready_for_external_solver": not blockers,
        "blockers": blockers,
    }


def _summarize_reference(result) -> dict[str, Any]:
    p2 = result.stage_results["P2"]
    p3 = result.stage_results["P3"]
    p4 = result.stage_results["P4"]
    levels = p2.outputs["dam_front_water_level_ts"]
    erosion_interval = p4.outputs["erosion_depth_interval_m"]
    return {
        "run_status": result.status,
        "run_id": result.run_id,
        "run_uri": f"simulation_runs/{result.scenario_id}/{result.run_id}",
        "code_version": result.manifest["code_version"],
        "label_semantics": result.manifest["label_semantics"],
        "outputs": {
            "dam_front_max_water_level_elevation_m": max(
                float(point["water_level_elevation_m"]) for point in levels
            ),
            "overtopping_state": p3.outputs["overtopping_state"],
            "overtopping_peak_discharge_m3_s": p3.outputs[
                "overtopping_peak_discharge_m3_s"
            ],
            "overtopping_volume_m3": p3.outputs["overtopping_volume_m3"],
            "erosion_state": p4.outputs["erosion_state"],
            "maximum_erosion_depth_m": float(erosion_interval[-1]),
        },
        "stage_bindings": {
            stage: {
                "model_id": stage_result.module_id,
                "model_version": stage_result.module_version,
                "status": stage_result.status.value,
            }
            for stage, stage_result in result.stage_results.items()
        },
    }


def submission_template(case: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": "0.1",
        "submission_kind": "template",
        "submission_id": f"TEMPLATE_{case['case_id']}",
        "case_id": case["case_id"],
        "solver": {
            "name": "REPLACE_WITH_SOLVER_NAME",
            "version": "REPLACE_WITH_SOLVER_VERSION",
            "fidelity_class": "other",
            "source_uri": "REPLACE_WITH_OFFICIAL_SOURCE_URI",
            "configuration_sha256": None,
        },
        "status": "partial",
        "covered_stages": [],
        "input_provenance": {
            "scenario_sha256": case["scenario_sha256"],
            "dem_sha256": None,
            "bathymetry_sha256": None,
            "mesh_sha256": None,
            "parameter_bundle_sha256": None,
        },
        "outputs": {
            "dam_front_max_water_level_elevation_m": None,
            "overtopping_state": None,
            "overtopping_peak_discharge_m3_s": None,
            "overtopping_volume_m3": None,
            "erosion_state": None,
            "maximum_erosion_depth_m": None,
        },
        "artifacts": [],
        "run_provenance": {
            "created_at": "1970-01-01T00:00:00Z",
            "runtime_seconds": None,
            "hardware": "REPLACE_WITH_HARDWARE",
            "operator": "REPLACE_WITH_OPERATOR",
            "random_seed": None,
        },
        "limitations": [
            "Template only; replace placeholders and set submission_kind=result."
        ],
    }


def compare_submission_to_reference(
    case: dict[str, Any],
    submission: dict[str, Any],
) -> dict[str, Any]:
    errors = validate_high_fidelity_submission(submission)
    if errors:
        return {
            "valid": False,
            "case_id": case["case_id"],
            "validation_errors": errors,
            "comparison": None,
        }
    if submission["case_id"] != case["case_id"]:
        return {
            "valid": False,
            "case_id": case["case_id"],
            "validation_errors": [
                f"Submission case_id {submission['case_id']!r} does not match "
                f"{case['case_id']!r}."
            ],
            "comparison": None,
        }
    if submission["submission_kind"] != "result":
        return {
            "valid": True,
            "evaluable": False,
            "case_id": case["case_id"],
            "reason": "Submission is a template, not an external solver result.",
            "comparison": None,
        }
    reference = case["low_cost_reference"]["outputs"]
    outputs = submission["outputs"]

    def numeric_difference(field: str) -> dict[str, Any]:
        low_cost = reference[field]
        high_fidelity = outputs[field]
        if low_cost is None or high_fidelity is None:
            return {
                "low_cost": low_cost,
                "high_fidelity": high_fidelity,
                "absolute_difference": None,
                "relative_difference": None,
            }
        absolute = float(high_fidelity) - float(low_cost)
        relative = absolute / abs(float(low_cost)) if abs(float(low_cost)) > 1e-12 else None
        return {
            "low_cost": low_cost,
            "high_fidelity": high_fidelity,
            "absolute_difference": absolute,
            "relative_difference": relative,
        }

    high_overtopping = outputs["overtopping_state"]
    high_erosion = outputs["erosion_state"]
    state_agreement = (
        high_overtopping == reference["overtopping_state"]
        if high_overtopping not in {None, "indeterminate"}
        else None
    )
    erosion_agreement = (
        high_erosion == reference["erosion_state"]
        if high_erosion not in {None, "indeterminate"}
        else None
    )
    return {
        "valid": True,
        "evaluable": any(value is not None for value in outputs.values()),
        "case_id": case["case_id"],
        "solver": submission["solver"],
        "comparison": {
            "overtopping_state_agreement": state_agreement,
            "erosion_state_agreement": erosion_agreement,
            "dam_front_max_water_level": numeric_difference(
                "dam_front_max_water_level_elevation_m"
            ),
            "overtopping_peak_discharge": numeric_difference(
                "overtopping_peak_discharge_m3_s"
            ),
            "overtopping_volume": numeric_difference("overtopping_volume_m3"),
            "maximum_erosion_depth": numeric_difference(
                "maximum_erosion_depth_m"
            ),
        },
    }


def export_high_fidelity_audit_package(
    baseline: dict[str, Any],
    critical_results: list[dict[str, Any]],
    *,
    project_root: Path,
    output_root: Path,
    run_output_root: Path,
    seed: int = 42,
) -> dict[str, Any]:
    specs = select_audit_case_specs(critical_results)
    pipeline = build_hybrid_p1_p2_p3_p4_pipeline(
        project_root=project_root,
        effective_weir_length_m=25.0,
    )
    cases = []
    for spec in specs:
        scenario = _scenario_from_spec(baseline, spec)
        result = pipeline.run(
            copy.deepcopy(scenario),
            output_root=run_output_root,
            seed=seed,
        )
        case_dir = output_root / "cases" / spec["case_id"]
        scenario_relative = f"cases/{spec['case_id']}/scenario_input.json"
        request_relative = f"cases/{spec['case_id']}/solver_request.json"
        write_json(case_dir / "scenario_input.json", scenario)
        readiness = _readiness(scenario, project_root)
        case = {
            **spec,
            "scenario_path": scenario_relative,
            "solver_request_path": request_relative,
            "scenario_sha256": content_hash(scenario),
            "physical_input_sha256": content_hash(
                {
                    "environment": scenario["environment"],
                    "trigger": scenario["trigger"],
                }
            ),
            "readiness": readiness,
            "required_comparison_outputs": [
                "dam_front_max_water_level_elevation_m",
                "overtopping_state",
                "overtopping_peak_discharge_m3_s",
                "overtopping_volume_m3",
                "erosion_state",
                "maximum_erosion_depth_m",
            ],
            "low_cost_reference": _summarize_reference(result),
        }
        solver_request = {
            "audit_id": AUDIT_ID,
            "case_id": spec["case_id"],
            "status": (
                "ready" if readiness["ready_for_external_solver"] else "blocked"
            ),
            "scenario_path": scenario_relative,
            "scenario_sha256": case["scenario_sha256"],
            "required_outputs": case["required_comparison_outputs"],
            "readiness": readiness,
            "instructions": [
                "Do not run until all readiness blockers are resolved and hashed.",
                "Preserve solver version, configuration, mesh, input hashes, and logs.",
                "Map solver outputs to the shared submission schema without inventing unavailable fields.",
            ],
        }
        write_json(case_dir / "solver_request.json", solver_request)
        cases.append(case)

    schema = high_fidelity_submission_schema()
    template = submission_template(cases[0])
    manifest = {
        "audit_id": AUDIT_ID,
        "schema_version": "0.1",
        "status": "awaiting_spatial_inputs_and_external_solver_runs",
        "selection_policy": {
            "mandatory_tier": (
                "central typical, clear control, high forcing, and central critical pair"
            ),
            "extended_tier": "critical pairs at low and high volume strata",
            "disagreement_cases": (
                "deferred until at least two independent solver outputs exist"
            ),
        },
        "case_count": len(cases),
        "cases": cases,
        "submission_schema_path": "high_fidelity_submission_schema_v0.1.json",
        "submission_template_path": "submission_template_HF_A01.json",
        "external_result_count": 0,
        "label_semantics": (
            "low_cost_reference_for_model_discrepancy_audit_not_field_truth"
        ),
    }
    write_json(output_root / "high_fidelity_submission_schema_v0.1.json", schema)
    write_json(output_root / "submission_template_HF_A01.json", template)
    write_json(output_root / "high_fidelity_audit_cases_v0.1.json", manifest)

    unique_case_ids = len({case["case_id"] for case in cases}) == len(cases)
    unique_hashes = len({case["scenario_sha256"] for case in cases}) == len(cases)
    mandatory = sum(case["tier"] == "mandatory" for case in cases)
    extended = sum(case["tier"] == "extended" for case in cases)
    ready = sum(
        case["readiness"]["ready_for_external_solver"] for case in cases
    )
    template_errors = validate_high_fidelity_submission(template, schema=schema)
    checks = {
        "nine_cases_selected": len(cases) == 9,
        "tier_counts_correct": mandatory == 5 and extended == 4,
        "case_ids_unique": unique_case_ids,
        "scenario_hashes_unique": unique_hashes,
        "all_low_cost_references_succeeded": all(
            case["low_cost_reference"]["run_status"] == "succeeded"
            for case in cases
        ),
        "all_case_inputs_written": all(
            (output_root / case["scenario_path"]).exists() for case in cases
        ),
        "all_solver_requests_written": all(
            (output_root / case["solver_request_path"]).exists() for case in cases
        ),
        "submission_template_valid": not template_errors,
        "missing_readiness_inputs_explicit": all(
            case["readiness"]["blockers"] for case in cases
        ),
        "external_results_not_fabricated": manifest["external_result_count"] == 0,
    }
    quality = {
        "audit_id": AUDIT_ID,
        "package_checks": checks,
        "all_package_checks_passed": all(checks.values()),
        "case_count": len(cases),
        "mandatory_case_count": mandatory,
        "extended_case_count": extended,
        "external_solver_ready_case_count": ready,
        "external_solver_readiness_rate": ready / len(cases),
        "external_result_count": 0,
        "template_validation_errors": template_errors,
        "blocker_counts": {
            code: sum(
                blocker["code"] == code
                for case in cases
                for blocker in case["readiness"]["blockers"]
            )
            for code in sorted(
                {
                    blocker["code"]
                    for case in cases
                    for blocker in case["readiness"]["blockers"]
                }
            )
        },
        "r020_status": "IN_PROGRESS_BLOCKED_ON_REAL_INPUTS_AND_EXTERNAL_RUNS",
    }
    write_json(output_root / "quality_report_v0.1.json", quality)
    return {
        "manifest": manifest,
        "quality_report": quality,
        "submission_schema": schema,
        "submission_template": template,
    }
