from __future__ import annotations

import csv
import hashlib
import json
import math
import statistics
import re
from collections import Counter
from pathlib import Path
from typing import Any, Iterable

from .physics_modules import (
    BroadCrestedWeirP3Module,
    HellerHagerP1Module,
    HellerHagerP2RadialPropagationModule,
)
from .serialization import content_hash, write_json
from .types import ModuleResult, PipelineContext, StageStatus


DARVENNE_DATASET_DOI = "https://doi.org/10.5281/zenodo.12070742"
DARVENNE_PAPER_DOI = "https://doi.org/10.1029/2024JC021145"
DARVENNE_RAW_SHA256 = (
    "2af65eb39b6c2689ec250ac6e91f952b5c6126cb829f36dfc0d6e60586f141dd"
)

REQUIRED_CASE_FIELDS = {
    "case_id",
    "stage",
    "evidence_grade",
    "truth_role",
    "independence",
    "split",
    "inputs",
    "target",
    "provenance",
}

P1_INPUT_FIELDS = {
    "effective_entry_volume_m3",
    "entry_velocity_m_s",
    "entry_angle_deg",
    "entry_density_kg_m3",
    "entry_width_m",
    "entry_thickness_m",
    "impact_water_depth_m",
    "water_density_kg_m3",
}

P2_BOUNDARY_INPUT_FIELDS = {
    "measured_reference_amplitude_m",
    "reference_distance_m",
    "target_distance_m",
    "impact_water_depth_m",
    "wave_propagation_angle_deg",
}

P3_STEADY_INPUT_FIELDS = {
    "measured_static_head_m",
    "measured_approach_velocity_m_s",
    "effective_weir_length_m",
    "weir_coefficient_si",
    "include_velocity_head",
}

P4_QUALITATIVE_INPUT_FIELDS = {
    "forcing_type",
    "overtopping_event_count_min",
    "overtopping_event_count_max",
    "dam_material_description",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _clean_row(row: dict[str, str | None]) -> dict[str, str]:
    return {(key or "").strip(): (value or "").strip() for key, value in row.items()}


def _number(row: dict[str, str], column: str) -> float:
    if column not in row or not row[column]:
        raise ValueError(f"Missing Darvenne column value: {column}")
    value = float(row[column])
    if not math.isfinite(value):
        raise ValueError(f"Non-finite Darvenne value: {column}")
    return value


def build_darvenne_p1_suite(raw_path: Path) -> dict[str, Any]:
    """Convert the open Darvenne et al. experiment table into P1 test cases.

    The conversion follows the paper's Section 3.2 definitions. It does not
    estimate missing finite-slide parameters: the continuous flow is mapped
    using the authors' explicit characteristic time t_c = 1 s.
    """

    source_sha256 = sha256_file(raw_path)
    if source_sha256 != DARVENNE_RAW_SHA256:
        raise ValueError(
            "Darvenne source hash mismatch: "
            f"expected {DARVENNE_RAW_SHA256}, observed {source_sha256}"
        )

    water_depth_m = 0.20
    channel_width_m = 0.20
    water_density_kg_m3 = 1000.0
    grain_density_kg_m3 = 2500.0
    solid_volume_fraction = 0.64
    bulk_density_kg_m3 = grain_density_kg_m3 * solid_volume_fraction
    characteristic_time_s = 1.0

    cases: list[dict[str, Any]] = []
    with raw_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        for raw_row in reader:
            row = _clean_row(raw_row)
            experiment_number = int(_number(row, "Exp Number"))
            thickness_m = _number(row, "h_s (mm)") / 1000.0
            mass_flow_rate_kg_s = _number(row, "q_m (kg/s)")
            characteristic_velocity_m_s = mass_flow_rate_kg_s / (
                thickness_m
                * grain_density_kg_m3
                * channel_width_m
                * solid_volume_fraction
            )
            characteristic_mass_kg = mass_flow_rate_kg_s * characteristic_time_s
            characteristic_volume_m3 = characteristic_mass_kg / bulk_density_kg_m3

            cases.append(
                {
                    "case_id": f"P1_DARVENNE_2024_EXP_{experiment_number:03d}",
                    "stage": "P1",
                    "evidence_grade": "B",
                    "truth_role": "physical_experiment",
                    "independence": "independent",
                    "split": "external_test_only",
                    "executable": True,
                    "inputs": {
                        "effective_entry_volume_m3": characteristic_volume_m3,
                        "entry_velocity_m_s": characteristic_velocity_m_s,
                        "entry_angle_deg": _number(row, "theta (deg)"),
                        "entry_density_kg_m3": bulk_density_kg_m3,
                        "entry_width_m": channel_width_m,
                        "entry_thickness_m": thickness_m,
                        "impact_water_depth_m": water_depth_m,
                        "water_density_kg_m3": water_density_kg_m3,
                    },
                    "target": {
                        "name": "initial_wave_amplitude_m",
                        "value": _number(row, "a_max (cm)") / 100.0,
                        "unit": "m",
                        "source_role": "measured_physical_experiment",
                    },
                    "observed_auxiliary": {
                        "time_of_maximum_amplitude_s": _number(row, "t_max (s)"),
                        "impact_front_velocity_m_s": _number(row, "U_i (cm/s)")
                        / 100.0,
                        "underwater_front_velocity_m_s": _number(row, "U_f (cm/s)")
                        / 100.0,
                        "effective_volume_flow_rate_m3_s": _number(
                            row, "q_eff (m³/s)"
                        ),
                        "effective_immersed_area_at_tmax_m2": _number(
                            row, "V_eff(t_max)  (cm²)"
                        )
                        / 10000.0,
                    },
                    "provenance": {
                        "dataset_doi": DARVENNE_DATASET_DOI,
                        "paper_doi": DARVENNE_PAPER_DOI,
                        "source_sha256": source_sha256,
                        "source_experiment_number": experiment_number,
                        "source_version": int(_number(row, "Version")),
                        "raw_control_parameters": {
                            "chute_length_m": _number(row, "L (cm)") / 100.0,
                            "slope_angle_deg": _number(row, "theta (deg)"),
                            "gate_opening_m": _number(row, "h_0 (cm)") / 100.0,
                        },
                        "target_origin": "measured_wave_amplitude_not_model_output",
                    },
                }
            )

    suite = {
        "schema_version": "0.1",
        "suite_id": "P1_DARVENNE_2024_EXTERNAL_V0_1",
        "suite_semantics": (
            "independent_physical_experiment_external_test_not_formula_calibration_data"
        ),
        "stage": "P1",
        "source": {
            "title": (
                "Physical Model of Landslide-Generated Impulse Waves: "
                "Experimental Investigation of the Wave-Granular Flow Coupling"
            ),
            "authors": ["Abigael Darvenne", "Sylvain Viroulet", "Laurent Lacaze"],
            "year": 2024,
            "dataset_doi": DARVENNE_DATASET_DOI,
            "paper_doi": DARVENNE_PAPER_DOI,
            "license": "Creative Commons Attribution 4.0 International",
            "raw_filename": raw_path.name,
            "raw_sha256": source_sha256,
        },
        "mapping_protocol": {
            "characteristic_thickness": "h_c = h_s (measured at shoreline)",
            "characteristic_velocity": (
                "U_c = U_s = q_m / (h_s * rho_p * W * phi_0)"
            ),
            "characteristic_mass": "m_c = q_m * t_c with t_c = 1 s",
            "characteristic_volume": "V_c = m_c / (rho_p * phi_0)",
            "fixed_parameters": {
                "water_depth_m": water_depth_m,
                "channel_width_m": channel_width_m,
                "water_density_kg_m3": water_density_kg_m3,
                "grain_density_kg_m3": grain_density_kg_m3,
                "solid_volume_fraction": solid_volume_fraction,
                "bulk_density_kg_m3": bulk_density_kg_m3,
                "characteristic_time_s": characteristic_time_s,
            },
            "mapping_limit": (
                "continuous granular inflow is an external applicability test for the "
                "finite-slide adapter; calibration-domain status must be reported separately"
            ),
        },
        "case_count": len(cases),
        "cases": cases,
    }
    suite["case_content_sha256"] = content_hash(cases)
    return suite


def audit_stage_evaluation_suite(suite: dict[str, Any]) -> dict[str, Any]:
    cases = suite.get("cases", [])
    case_ids = [case.get("case_id") for case in cases]
    source_hash = suite.get("source", {}).get("raw_sha256")
    expected_inputs = {
        "P1": P1_INPUT_FIELDS,
        "P2": P2_BOUNDARY_INPUT_FIELDS,
        "P3": P3_STEADY_INPUT_FIELDS,
        "P4": P4_QUALITATIVE_INPUT_FIELDS,
    }.get(suite.get("stage"))
    checks = {
        "cases_present": bool(cases),
        "case_count_matches": suite.get("case_count") == len(cases),
        "case_ids_unique": len(case_ids) == len(set(case_ids)),
        "required_case_fields_present": all(
            REQUIRED_CASE_FIELDS.issubset(case) for case in cases
        ),
        "stage_inputs_complete": expected_inputs is not None
        and all(expected_inputs == set(case.get("inputs", {})) for case in cases),
        "finite_numeric_inputs": all(
            all(
                not isinstance(value, (int, float))
                or isinstance(value, bool)
                or math.isfinite(value)
                for value in case.get("inputs", {}).values()
            )
            for case in cases
        ),
        "required_positive_inputs": all(
            all(
                not isinstance(value, (int, float))
                or isinstance(value, bool)
                or value > 0
                for name, value in case.get("inputs", {}).items()
                if name
                not in {
                    "wave_propagation_angle_deg",
                    "overtopping_event_count_max",
                }
            )
            for case in cases
        ),
        "measured_targets_positive": all(
            case.get("target", {}).get("source_role")
            == "measured_physical_experiment"
            and (
                isinstance(case.get("target", {}).get("value"), bool)
                or (
                    isinstance(case.get("target", {}).get("value"), (int, float))
                    and case["target"]["value"] > 0
                )
            )
            for case in cases
        ),
        "model_outputs_never_used_as_truth": all(
            str(case.get("provenance", {}).get("target_origin", "")).startswith(
                "measured_"
            )
            and str(case.get("provenance", {}).get("target_origin", "")).endswith(
                "_not_model_output"
            )
            for case in cases
        ),
        "external_test_split_only": all(
            case.get("split") == "external_test_only" for case in cases
        ),
        "independent_grade_b_experiments": all(
            case.get("evidence_grade") == "B"
            and case.get("truth_role") == "physical_experiment"
            and case.get("independence") == "independent"
            for case in cases
        ),
        "source_hashes_present": all(
            isinstance(case.get("provenance", {}).get("source_sha256"), str)
            and bool(
                re.fullmatch(
                    r"[0-9a-f]{64}",
                    case["provenance"]["source_sha256"],
                )
            )
            and (
                source_hash is None
                or case["provenance"]["source_sha256"] == source_hash
            )
            for case in cases
        ),
        "case_content_hash_matches": suite.get("case_content_sha256")
        == content_hash(cases),
    }
    return {
        "schema_version": "0.1",
        "suite_id": suite.get("suite_id"),
        "case_count": len(cases),
        "quality_checks": checks,
        "all_quality_checks_passed": all(checks.values()),
    }


def _probe_amplitude(
    rows: list[dict[str, str]],
    column: str,
    *,
    baseline_start_s: float = -1.0,
    baseline_end_s: float = 0.0,
    signal_start_s: float = 0.0,
    signal_end_s: float = 8.0,
) -> tuple[float, float, float, int, int]:
    baseline = [
        float(row[column])
        for row in rows
        if baseline_start_s <= float(row["Time(s)"]) < baseline_end_s
    ]
    signal = [
        (float(row["Time(s)"]), float(row[column]))
        for row in rows
        if signal_start_s <= float(row["Time(s)"]) <= signal_end_s
    ]
    if len(baseline) < 10 or len(signal) < 10:
        raise ValueError(f"Insufficient baseline or signal samples for {column}")
    baseline_mean = statistics.fmean(baseline)
    peak_time, raw_peak = max(signal, key=lambda item: item[1] - baseline_mean)
    return raw_peak - baseline_mean, peak_time, baseline_mean, len(baseline), len(signal)


def build_bullard_p2_suite(raw_dir: Path) -> dict[str, Any]:
    """Build a boundary-conditioned P2 decay test from CC0 wave-probe data."""

    filename_pattern = re.compile(
        r"^WOW_h(?P<depth_cm>\d+)_0(?P<volume_tenths>\d)m3(?P<replicate>-1)?\.tab$"
    )
    probe_distances_m = {
        "P1": 1.9,
        "P2": 3.1,
        "P3": 6.0,
        "P4": 8.8,
        "P5": 11.3,
        "P6": 16.8,
        "P7": 22.0,
        "P8": 26.6,
        "P9": 32.5,
    }
    evaluated_target_probes = ("P2", "P3", "P4", "P5", "P6", "P7")
    files = sorted(raw_dir.glob("WOW_*.tab"))
    cases: list[dict[str, Any]] = []
    for path in files:
        match = filename_pattern.match(path.name)
        if not match:
            raise ValueError(f"Unexpected Bullard data filename: {path.name}")
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            rows = [_clean_row(row) for row in csv.DictReader(handle, delimiter="\t")]
        if not rows:
            raise ValueError(f"Empty Bullard data file: {path.name}")
        expected_columns = {"Time(s)", "P1(m)"} | {
            f"{probe}(m)" for probe in evaluated_target_probes
        }
        if not expected_columns.issubset(rows[0]):
            raise ValueError(f"Missing required probe columns in {path.name}")

        reference_amplitude, reference_peak_time, p1_baseline, p1_base_n, p1_signal_n = (
            _probe_amplitude(rows, "P1(m)")
        )
        depth_m = int(match.group("depth_cm")) / 100.0
        source_volume_m3 = int(match.group("volume_tenths")) / 10.0
        replicate = "R2" if match.group("replicate") else "R1"
        file_sha256 = sha256_file(path)
        if reference_amplitude <= 0:
            raise ValueError(f"Non-positive P1 direct-wave amplitude in {path.name}")

        boundary_celerity = math.sqrt(9.81 * (depth_m + reference_amplitude))
        for target_probe in evaluated_target_probes:
            target_distance = probe_distances_m[target_probe]
            transit_time = (
                target_distance - probe_distances_m["P1"]
            ) / boundary_celerity
            expected_peak_time = reference_peak_time + transit_time
            half_window = max(1.5, 0.35 * transit_time)
            signal_start = max(0.0, expected_peak_time - half_window)
            signal_end = expected_peak_time + half_window
            (
                target_amplitude,
                target_peak_time,
                target_baseline,
                target_base_n,
                target_signal_n,
            ) = _probe_amplitude(
                rows,
                f"{target_probe}(m)",
                signal_start_s=signal_start,
                signal_end_s=signal_end,
            )
            if target_amplitude <= 0:
                raise ValueError(
                    f"Non-positive {target_probe} direct-wave amplitude in {path.name}"
                )
            case_id = (
                f"P2_BULLARD_2019_H{int(depth_m * 100):02d}_"
                f"V{int(source_volume_m3 * 10):02d}_{replicate}_TO_{target_probe}"
            )
            cases.append({
                "case_id": case_id,
                "stage": "P2",
                "evidence_grade": "B",
                "truth_role": "physical_experiment",
                "independence": "independent",
                "split": "external_test_only",
                "executable": True,
                "inputs": {
                    "measured_reference_amplitude_m": reference_amplitude,
                    "reference_distance_m": probe_distances_m["P1"],
                    "target_distance_m": target_distance,
                    "impact_water_depth_m": depth_m,
                    "wave_propagation_angle_deg": 0.0,
                },
                "target": {
                    "name": "propagated_wave_amplitude_m",
                    "value": target_amplitude,
                    "unit": "m",
                    "source_role": "measured_physical_experiment",
                    "instrument_accuracy_m": 0.001,
                },
                "observed_auxiliary": {
                    "source_volume_m3": source_volume_m3,
                    "target_probe": target_probe,
                    "reference_peak_time_s": reference_peak_time,
                    "target_peak_time_s": target_peak_time,
                    "boundary_conditioned_expected_peak_time_s": expected_peak_time,
                    "observed_peak_time_difference_s": (
                        target_peak_time - reference_peak_time
                    ),
                    "observed_amplitude_ratio": target_amplitude
                    / reference_amplitude,
                },
                "preprocessing": {
                    "baseline_window_s": [-1.0, 0.0],
                    "reference_direct_wave_search_window_s": [0.0, 8.0],
                    "target_direct_wave_search_window_s": [
                        signal_start,
                        signal_end,
                    ],
                    "reference_baseline_mean_m": p1_baseline,
                    "target_baseline_mean_m": target_baseline,
                    "reference_baseline_sample_count": p1_base_n,
                    "target_baseline_sample_count": target_base_n,
                    "reference_signal_sample_count": p1_signal_n,
                    "target_signal_sample_count": target_signal_n,
                    "rule": (
                        "maximum baseline-corrected elevation in a target window fixed from "
                        "P1 peak time, P1 amplitude, water depth, and probe distance"
                    ),
                },
                "provenance": {
                    "dataset_doi": "https://doi.org/10.5683/SP2/DREGYG",
                    "associated_paper_doi": "https://doi.org/10.1016/j.coastaleng.2019.103538",
                    "source_filename": path.name,
                    "source_sha256": file_sha256,
                    "target_probe": target_probe,
                    "target_origin": "measured_downstream_wave_probe_not_model_output",
                },
            })

    suite = {
        "schema_version": "0.1",
        "suite_id": "P2_BULLARD_2019_BOUNDARY_CONDITIONED_EXTERNAL_V0_1",
        "suite_semantics": (
            "independent_physical_experiment_geometry_stress_test_with_measured_p1_boundary"
        ),
        "stage": "P2",
        "source": {
            "title": "Queen's Landslide Tsunami Flume Dataset - Water Impulse Waves",
            "authors": ["Gemma Bullard", "Ryan Mulligan", "W. Andy Take"],
            "year": 2019,
            "dataset_doi": "https://doi.org/10.5683/SP2/DREGYG",
            "associated_paper_doi": "https://doi.org/10.1016/j.coastaleng.2019.103538",
            "license": "CC0 1.0 Universal",
            "probe_sampling_hz": 100,
            "probe_distances_m": probe_distances_m,
            "source_file_count": len(files),
            "evaluated_target_probes": list(evaluated_target_probes),
        },
        "mapping_protocol": {
            "reference_boundary": (
                "baseline-corrected direct-wave maximum at P1 (x=1.9 m)"
            ),
            "held_out_target": (
                "baseline-corrected direct-wave maximum at P2-P7 (x=3.1-22.0 m)"
            ),
            "model_isolation": (
                "infer impulse parameter from measured P1 amplitude, then apply the unchanged "
                "P2 radial amplitude kernel at P2; slide-generation error is excluded"
            ),
            "geometry_limit": (
                "2.10 m wide flume centerline is not unrestricted three-dimensional radial spreading"
            ),
            "material_limit": "source material is water, representing a high-mobility slide limit",
            "excluded_probes": (
                "P8-P9 are retained in raw data but excluded from v0.1 scoring to reduce "
                "terminal-ramp and reflected-wave contamination"
            ),
        },
        "case_count": len(cases),
        "cases": cases,
    }
    suite["case_content_sha256"] = content_hash(cases)
    return suite


def evaluate_p2_boundary_case(case: dict[str, Any]) -> dict[str, Any]:
    if case.get("stage") != "P2":
        raise ValueError(f"Expected P2 case, got {case.get('stage')}")
    inputs = case["inputs"]
    reference_amplitude = float(inputs["measured_reference_amplitude_m"])
    reference_distance = float(inputs["reference_distance_m"])
    target_distance = float(inputs["target_distance_m"])
    depth = float(inputs["impact_water_depth_m"])
    angle = float(inputs["wave_propagation_angle_deg"])
    angle_factor = math.cos(math.radians((2.0 / 3.0) * angle)) ** 2
    reference_relative_distance = reference_distance / depth
    denominator = (
        (4.0 / 5.0)
        * (3.0 / 2.0)
        * depth
        * angle_factor
        * reference_relative_distance ** (-2.0 / 3.0)
    )
    inferred_impulse = (reference_amplitude / denominator) ** (5.0 / 4.0)
    predicted = HellerHagerP2RadialPropagationModule.radial_wave_amplitude_m(
        impulse_product_parameter=inferred_impulse,
        water_depth_m=depth,
        radial_distance_m=target_distance,
        propagation_angle_deg=angle,
    )
    observed = float(case["target"]["value"])
    signed_error = predicted - observed
    lower, upper = HellerHagerP2RadialPropagationModule.RADIAL_DISTANCE_DOMAIN
    relative_distances = {
        "reference_relative_radial_distance": reference_distance / depth,
        "target_relative_radial_distance": target_distance / depth,
    }
    failed_checks = sorted(
        name
        for name, value in relative_distances.items()
        if not lower <= value <= upper
    )
    observed_ratio = observed / reference_amplitude
    observed_exponent = math.log(observed_ratio) / math.log(
        target_distance / reference_distance
    )
    return {
        "case_id": case["case_id"],
        "model_id": (
            HellerHagerP2RadialPropagationModule.module_id
            + "::MEASURED_P1_BOUNDARY"
        ),
        "model_status": "succeeded" if not failed_checks else "out_of_domain",
        "calibration_domain_status": "in_domain" if not failed_checks else "out_of_domain",
        "failed_domain_checks": failed_checks,
        "observed_amplitude_m": observed,
        "predicted_amplitude_m": predicted,
        "signed_error_m": signed_error,
        "absolute_error_m": abs(signed_error),
        "absolute_percentage_error": abs(signed_error) / observed,
        "reference_amplitude_m": reference_amplitude,
        "observed_amplitude_ratio": observed_ratio,
        "predicted_amplitude_ratio": predicted / reference_amplitude,
        "observed_decay_exponent": observed_exponent,
        "model_decay_exponent": -2.0 / 3.0,
        "inferred_impulse_product_parameter": inferred_impulse,
        "impact_water_depth_m": depth,
        "target_probe": case["provenance"]["target_probe"],
        "source_filename": case["provenance"]["source_filename"],
    }


def evaluate_p2_suite(suite: dict[str, Any]) -> dict[str, Any]:
    audit = audit_stage_evaluation_suite(suite)
    if not audit["all_quality_checks_passed"]:
        failed = [name for name, passed in audit["quality_checks"].items() if not passed]
        raise ValueError(f"Stage-evaluation suite failed quality checks: {failed}")
    predictions = [evaluate_p2_boundary_case(case) for case in suite["cases"]]
    in_domain = [row for row in predictions if row["calibration_domain_status"] == "in_domain"]
    out_of_domain = [row for row in predictions if row["calibration_domain_status"] == "out_of_domain"]
    by_target_probe = {
        probe: regression_metrics(
            row for row in predictions if row["target_probe"] == probe
        )
        for probe in sorted({row["target_probe"] for row in predictions})
    }
    return {
        "schema_version": "0.1",
        "suite_id": suite["suite_id"],
        "suite_case_content_sha256": suite["case_content_sha256"],
        "model_id": HellerHagerP2RadialPropagationModule.module_id,
        "evaluation_semantics": (
            "boundary_conditioned_external_physical_experiment_geometry_stress_test"
        ),
        "case_count": len(predictions),
        "calibration_domain_counts": {
            "in_domain": len(in_domain),
            "out_of_domain": len(out_of_domain),
        },
        "metrics": {
            "all_external_cases": regression_metrics(predictions),
            "calibration_domain_only": regression_metrics(in_domain),
            "out_of_domain_only": regression_metrics(out_of_domain),
            "by_target_probe": by_target_probe,
        },
        "decay_exponent_summary": {
            "model": -2.0 / 3.0,
            "observed_median": statistics.median(
                row["observed_decay_exponent"] for row in predictions
            ),
            "observed_mean": statistics.fmean(
                row["observed_decay_exponent"] for row in predictions
            ),
        },
        "predictions_sha256": content_hash(predictions),
        "predictions": predictions,
        "quality_audit": audit,
        "claim_boundary": {
            "external_p2_decay_evaluation_executed": True,
            "measured_near_field_boundary_used": True,
            "p1_generation_error_included": False,
            "geometry_matched_to_free_radial_spreading": False,
            "end_to_end_p0_p4_validation": False,
            "solver_validation": False,
        },
    }


DABRAL_2014_PDF_SHA256 = (
    "3678a21518b6dae63fbe8864b487b626179db491fb0a42a4739d56af20e7a72f"
)
BALMFORTH_2008_PDF_SHA256 = (
    "5347d7c2bac54c324be98f8bf4ad8b694dc46edc56b542303bfb86040f2b2596"
)


def build_dabral_p3_suite(pdf_path: Path) -> dict[str, Any]:
    source_sha256 = sha256_file(pdf_path)
    if source_sha256 != DABRAL_2014_PDF_SHA256:
        raise ValueError(
            "Dabral source hash mismatch: "
            f"expected {DABRAL_2014_PDF_SHA256}, observed {source_sha256}"
        )
    # Table 2, page 44 of the journal issue. Values are reported facts, not
    # values digitized from a plot.
    rows = [
        (1, 60.0, 3.44, 34.31),
        (2, 70.0, 3.85, 34.31),
        (3, 80.0, 4.27, 37.06),
        (4, 90.0, 4.65, 37.06),
        (5, 100.0, 4.92, 37.06),
        (6, 110.0, 5.24, 39.62),
        (7, 120.0, 5.52, 39.62),
    ]
    cases = []
    for run, discharge_l_min, head_cm, velocity_cm_s in rows:
        cases.append(
            {
                "case_id": f"P3_DABRAL_2014_BROAD_WEIR_RUN_{run:02d}",
                "stage": "P3",
                "evidence_grade": "B",
                "truth_role": "physical_experiment",
                "independence": "independent",
                "split": "external_test_only",
                "executable": True,
                "inputs": {
                    "measured_static_head_m": head_cm / 100.0,
                    "measured_approach_velocity_m_s": velocity_cm_s / 100.0,
                    "effective_weir_length_m": 0.0775,
                    "weir_coefficient_si": 1.45,
                    "include_velocity_head": True,
                },
                "target": {
                    "name": "steady_free_overflow_discharge_m3_s",
                    "value": discharge_l_min / 60000.0,
                    "unit": "m3/s",
                    "source_role": "measured_physical_experiment",
                },
                "observed_auxiliary": {
                    "reported_dimensionless_discharge_coefficient": [
                        0.45,
                        0.44,
                        0.44,
                        0.43,
                        0.44,
                        0.44,
                        0.44,
                    ][run - 1],
                    "crest_length_in_flow_direction_m": 0.30,
                    "weir_height_m": 0.0985,
                },
                "provenance": {
                    "source_title": (
                        "Determination of Discharge Coefficient and Head-Discharge "
                        "Relationships of Different Hydraulic Structures"
                    ),
                    "source_year": 2014,
                    "source_table": "Table 2, journal page 44",
                    "source_uri": "https://irrigation.sindh.gov.pk/files/Books/reports/27.pdf",
                    "source_sha256": source_sha256,
                    "target_origin": "measured_broad_crested_weir_discharge_not_model_output",
                },
            }
        )
    suite = {
        "schema_version": "0.1",
        "suite_id": "P3_DABRAL_2014_STEADY_BROAD_WEIR_EXTERNAL_V0_1",
        "suite_semantics": (
            "independent_steady_component_test_not_transient_moraine_breach_validation"
        ),
        "stage": "P3",
        "source": {
            "authors": [
                "P. P. Dabral",
                "P. K. Pandey",
                "Tushar Kumar",
                "Sourav Chakraborty",
            ],
            "year": 2014,
            "uri": "https://irrigation.sindh.gov.pk/files/Books/reports/27.pdf",
            "raw_sha256": source_sha256,
            "reuse_license": "not_stated",
            "extraction_method": "manual_transcription_from_numeric_table_not_plot_digitization",
        },
        "mapping_protocol": {
            "energy_head": "reported static head plus reported approach velocity head",
            "effective_weir_length": "reported 7.75 cm flume/weir breadth",
            "current_coefficient": "frozen pipeline default C_SI=1.45; no fitting to these cases",
            "limit": (
                "steady free-flow component data do not validate transient impulse-wave "
                "overtopping, changing crest geometry, or breach feedback"
            ),
        },
        "case_count": len(cases),
        "cases": cases,
    }
    suite["case_content_sha256"] = content_hash(cases)
    return suite


def evaluate_p3_case(case: dict[str, Any]) -> dict[str, Any]:
    inputs = case["inputs"]
    static_head = float(inputs["measured_static_head_m"])
    velocity = float(inputs["measured_approach_velocity_m_s"])
    velocity_head = (
        velocity**2 / (2.0 * BroadCrestedWeirP3Module.GRAVITY_M_S2)
        if inputs["include_velocity_head"]
        else 0.0
    )
    energy_head = static_head + velocity_head
    length = float(inputs["effective_weir_length_m"])
    coefficient = float(inputs["weir_coefficient_si"])
    predicted = BroadCrestedWeirP3Module.discharge_from_energy_head_m3_s(
        energy_head_m=energy_head,
        effective_weir_length_m=length,
        weir_coefficient_si=coefficient,
    )
    static_only = BroadCrestedWeirP3Module.discharge_from_energy_head_m3_s(
        energy_head_m=static_head,
        effective_weir_length_m=length,
        weir_coefficient_si=coefficient,
    )
    observed = float(case["target"]["value"])
    signed_error = predicted - observed
    observed_effective_coefficient = observed / (length * energy_head**1.5)
    lower, upper = BroadCrestedWeirP3Module.REFERENCE_COEFFICIENT_RANGE_SI
    coefficient_in_range = lower <= coefficient <= upper
    return {
        "case_id": case["case_id"],
        "model_id": BroadCrestedWeirP3Module.module_id + "::STEADY_KERNEL",
        "model_status": "succeeded" if coefficient_in_range else "outside_reference_range",
        "calibration_domain_status": "conditional" if coefficient_in_range else "out_of_domain",
        "failed_domain_checks": [] if coefficient_in_range else ["weir_coefficient_si"],
        "signed_error_m3_s": signed_error,
        "absolute_error_m3_s": abs(signed_error),
        "absolute_percentage_error": abs(signed_error) / observed,
        "observed_discharge_m3_s": observed,
        "predicted_discharge_m3_s": predicted,
        "static_head_only_prediction_m3_s": static_only,
        "measured_static_head_m": static_head,
        "velocity_head_m": velocity_head,
        "energy_head_m": energy_head,
        "observed_effective_coefficient_si": observed_effective_coefficient,
        "model_coefficient_si": coefficient,
    }


def evaluate_p3_suite(suite: dict[str, Any]) -> dict[str, Any]:
    audit = audit_stage_evaluation_suite(suite)
    if not audit["all_quality_checks_passed"]:
        failed = [name for name, passed in audit["quality_checks"].items() if not passed]
        raise ValueError(f"P3 suite failed quality checks: {failed}")
    predictions = [evaluate_p3_case(case) for case in suite["cases"]]
    return {
        "schema_version": "0.1",
        "suite_id": suite["suite_id"],
        "suite_case_content_sha256": suite["case_content_sha256"],
        "model_id": BroadCrestedWeirP3Module.module_id,
        "evaluation_semantics": "independent_steady_component_test",
        "case_count": len(predictions),
        "calibration_domain_counts": {"conditional": len(predictions), "out_of_domain": 0},
        "metrics": {
            "all_external_cases": regression_metrics(
                predictions,
                observed_field="observed_discharge_m3_s",
                predicted_field="predicted_discharge_m3_s",
                metric_unit_suffix="_m3_s",
            )
        },
        "observed_effective_coefficient_summary": {
            "minimum": min(row["observed_effective_coefficient_si"] for row in predictions),
            "maximum": max(row["observed_effective_coefficient_si"] for row in predictions),
            "mean": statistics.fmean(
                row["observed_effective_coefficient_si"] for row in predictions
            ),
            "frozen_model_value": 1.45,
        },
        "predictions_sha256": content_hash(predictions),
        "predictions": predictions,
        "quality_audit": audit,
        "claim_boundary": {
            "external_p3_component_evaluation_executed": True,
            "transient_wave_overtopping_validated": False,
            "erosion_breach_feedback_validated": False,
            "end_to_end_p0_p4_validation": False,
        },
    }


def build_balmforth_p4_suite(pdf_path: Path) -> dict[str, Any]:
    source_sha256 = sha256_file(pdf_path)
    if source_sha256 != BALMFORTH_2008_PDF_SHA256:
        raise ValueError(
            "Balmforth source hash mismatch: "
            f"expected {BALMFORTH_2008_PDF_SHA256}, observed {source_sha256}"
        )
    summaries = [
        (
            "P4_BALMFORTH_2008_SINGLE_FIRST_PASS",
            "single_launched_wave",
            1,
            1,
            False,
            "paragraph_9",
        ),
        (
            "P4_BALMFORTH_2008_SEICHE_5_TO_6",
            "reflected_seiche",
            5,
            6,
            True,
            "paragraph_10",
        ),
        (
            "P4_BALMFORTH_2008_SEICHE_ABOUT_10",
            "reflected_seiche",
            9,
            11,
            True,
            "paragraph_11",
        ),
        (
            "P4_BALMFORTH_2008_SEICHE_OVER_20",
            "reflected_seiche",
            21,
            None,
            True,
            "paragraph_10_figure_2",
        ),
    ]
    cases = []
    for case_id, forcing, count_min, count_max, outcome, locator in summaries:
        cases.append(
            {
                "case_id": case_id,
                "stage": "P4",
                "evidence_grade": "B",
                "truth_role": "physical_experiment",
                "independence": "independent",
                "split": "external_test_only",
                "executable": False,
                "inputs": {
                    "forcing_type": forcing,
                    "overtopping_event_count_min": count_min,
                    "overtopping_event_count_max": count_max,
                    "dam_material_description": (
                        "roughly_equal_fine_sand_0.25mm_and_angular_grit_about_1mm"
                    ),
                },
                "target": {
                    "name": "catastrophic_erosional_incision_observed",
                    "value": outcome,
                    "unit": "boolean",
                    "source_role": "measured_physical_experiment",
                },
                "execution_block": {
                    "current_adapter_can_score": False,
                    "reason": (
                        "publication reports outcome and event counts but not the synchronized "
                        "overtopping-depth series and material inputs required by P4"
                    ),
                    "missing_observed_inputs": [
                        "overtopping_discharge_or_depth_time_series",
                        "case_specific_freeboard",
                        "saturated_density",
                        "void_ratio",
                        "uniformity_coefficient",
                        "internal_friction_angle",
                    ],
                },
                "provenance": {
                    "paper_doi": "https://doi.org/10.1029/2007JF000756",
                    "source_locator": locator,
                    "source_sha256": source_sha256,
                    "target_origin": "measured_qualitative_dam_outcome_not_model_output",
                },
            }
        )
    suite = {
        "schema_version": "0.1",
        "suite_id": "P4_BALMFORTH_2008_QUALITATIVE_EXTERNAL_V0_1",
        "suite_semantics": (
            "independent_physical_experiment_process_outcomes_with_explicit_numeric_input_gap"
        ),
        "stage": "P4",
        "source": {
            "title": "Dam breaking by wave-induced erosional incision",
            "authors": [
                "N. J. Balmforth",
                "J. von Hardenberg",
                "A. Provenzale",
                "R. Zammett",
            ],
            "year": 2008,
            "paper_doi": "https://doi.org/10.1029/2007JF000756",
            "raw_sha256": source_sha256,
        },
        "mapping_protocol": {
            "observable": "reported overtopping-event count and catastrophic-incision outcome",
            "non_mapping_rule": (
                "no hydraulic or material parameter is imputed from approximate apparatus ranges"
            ),
            "future_solver_requirement": (
                "retain reflected multi-wave loading and cumulative erosion memory"
            ),
        },
        "case_count": len(cases),
        "cases": cases,
    }
    suite["case_content_sha256"] = content_hash(cases)
    return suite


def evaluate_p4_coverage(suite: dict[str, Any]) -> dict[str, Any]:
    audit = audit_stage_evaluation_suite(suite)
    if not audit["all_quality_checks_passed"]:
        failed = [name for name, passed in audit["quality_checks"].items() if not passed]
        raise ValueError(f"P4 suite failed quality checks: {failed}")
    records = []
    for case in suite["cases"]:
        block = case["execution_block"]
        records.append(
            {
                "case_id": case["case_id"],
                "observed_catastrophic_incision": case["target"]["value"],
                "current_adapter_prediction": None,
                "score_status": "insufficient_observed_inputs",
                "current_adapter_can_score": block["current_adapter_can_score"],
                "missing_observed_inputs": block["missing_observed_inputs"],
            }
        )
    scorable = sum(row["current_adapter_can_score"] for row in records)
    return {
        "schema_version": "0.1",
        "suite_id": suite["suite_id"],
        "suite_case_content_sha256": suite["case_content_sha256"],
        "model_id": "P4_EXCESS_SHEAR_EROSION_SCREEN_V0_1",
        "evaluation_semantics": "coverage_audit_no_parameter_imputation",
        "case_count": len(records),
        "scorable_case_count": scorable,
        "coverage_fraction": scorable / len(records),
        "records": records,
        "quality_audit": audit,
        "claim_boundary": {
            "external_p4_process_cases_created": True,
            "external_p4_numeric_evaluation_executed": False,
            "reason": "required synchronized hydraulic and material observations are absent",
            "current_adapter_already_abstains_on_breach_formed": True,
            "end_to_end_p0_p4_validation": False,
        },
    }


def _p1_context(case: dict[str, Any], run_dir: Path) -> PipelineContext:
    inputs = case["inputs"]
    scenario = {
        "scenario_id": case["case_id"],
        "trigger": {
            "entry_density_kg_m3": inputs["entry_density_kg_m3"],
            "entry_width_m": inputs["entry_width_m"],
            "entry_thickness_m": inputs["entry_thickness_m"],
        },
        "environment": {
            "lake": {
                "impact_water_depth_m": inputs["impact_water_depth_m"],
                "water_density_kg_m3": inputs["water_density_kg_m3"],
            }
        },
    }
    context = PipelineContext(
        scenario=scenario,
        scenario_id=case["case_id"],
        run_id=f"evaluation_{case['case_id']}",
        run_dir=run_dir,
        seed=0,
        code_version="stage-evaluation-v0.1",
    )
    context.results["P0"] = ModuleResult(
        stage="P0",
        module_id="P0_EXTERNAL_EXPERIMENT_MAPPING_V0_1",
        module_version="0.1",
        status=StageStatus.SUCCEEDED,
        outputs={
            "effective_entry_volume_m3": inputs["effective_entry_volume_m3"],
            "entry_velocity_m_s": inputs["entry_velocity_m_s"],
            "entry_angle_deg": inputs["entry_angle_deg"],
        },
    )
    return context


def evaluate_p1_case(case: dict[str, Any], *, run_dir: Path = Path(".")) -> dict[str, Any]:
    if case.get("stage") != "P1":
        raise ValueError(f"Expected P1 case, got {case.get('stage')}")
    result = HellerHagerP1Module().execute(_p1_context(case, run_dir))
    if not result.outputs:
        raise RuntimeError(
            f"P1 evaluation failed for {case['case_id']}: {'; '.join(result.warnings)}"
        )
    observed = float(case["target"]["value"])
    predicted = float(result.outputs["initial_wave_amplitude_m"])
    signed_error = predicted - observed
    domain_checks = result.applicability.get("domain_checks", {})
    failed_checks = sorted(
        name for name, check in domain_checks.items() if not check.get("in_domain")
    )
    return {
        "case_id": case["case_id"],
        "model_id": result.module_id,
        "model_status": result.status.value,
        "calibration_domain_status": result.applicability.get("status", "unknown"),
        "failed_domain_checks": failed_checks,
        "observed_amplitude_m": observed,
        "predicted_amplitude_m": predicted,
        "signed_error_m": signed_error,
        "absolute_error_m": abs(signed_error),
        "absolute_percentage_error": abs(signed_error) / observed,
        "impulse_product_parameter": result.outputs["impulse_product_parameter"],
        "slide_froude_number": result.outputs["slide_froude_number"],
        "relative_slide_thickness": result.outputs["relative_slide_thickness"],
        "relative_slide_mass": result.outputs["relative_slide_mass"],
        "source_experiment_number": case["provenance"]["source_experiment_number"],
    }


def regression_metrics(
    records: Iterable[dict[str, Any]],
    *,
    observed_field: str = "observed_amplitude_m",
    predicted_field: str = "predicted_amplitude_m",
    metric_unit_suffix: str = "_m",
) -> dict[str, Any]:
    selected = list(records)
    mae_key = "mae" + metric_unit_suffix
    rmse_key = "rmse" + metric_unit_suffix
    bias_key = "mean_bias" + metric_unit_suffix
    if not selected:
        return {
            "count": 0,
            mae_key: None,
            rmse_key: None,
            bias_key: None,
            "mape": None,
            "median_absolute_percentage_error": None,
            "r2": None,
            "within_30_percent_fraction": None,
        }
    observed = [float(row[observed_field]) for row in selected]
    predicted = [float(row[predicted_field]) for row in selected]
    errors = [estimate - truth for estimate, truth in zip(predicted, observed)]
    absolute_percentage_errors = [abs(error) / truth for error, truth in zip(errors, observed)]
    mean_observed = statistics.fmean(observed)
    sum_squared_total = sum((truth - mean_observed) ** 2 for truth in observed)
    sum_squared_error = sum(error**2 for error in errors)
    r2 = None if sum_squared_total == 0 else 1.0 - sum_squared_error / sum_squared_total
    return {
        "count": len(selected),
        mae_key: statistics.fmean(abs(error) for error in errors),
        rmse_key: math.sqrt(statistics.fmean(error**2 for error in errors)),
        bias_key: statistics.fmean(errors),
        "mape": statistics.fmean(absolute_percentage_errors),
        "median_absolute_percentage_error": statistics.median(
            absolute_percentage_errors
        ),
        "r2": r2,
        "within_30_percent_fraction": statistics.fmean(
            error <= 0.30 for error in absolute_percentage_errors
        ),
    }


def evaluate_p1_suite(suite: dict[str, Any], *, run_dir: Path = Path(".")) -> dict[str, Any]:
    audit = audit_stage_evaluation_suite(suite)
    if not audit["all_quality_checks_passed"]:
        failed = [
            name for name, passed in audit["quality_checks"].items() if not passed
        ]
        raise ValueError(f"Stage-evaluation suite failed quality checks: {failed}")

    predictions = [evaluate_p1_case(case, run_dir=run_dir) for case in suite["cases"]]
    in_domain = [
        row for row in predictions if row["calibration_domain_status"] == "in_domain"
    ]
    out_of_domain = [
        row for row in predictions if row["calibration_domain_status"] == "out_of_domain"
    ]
    failed_check_counts = Counter(
        check for row in predictions for check in row["failed_domain_checks"]
    )
    return {
        "schema_version": "0.1",
        "suite_id": suite["suite_id"],
        "suite_case_content_sha256": suite["case_content_sha256"],
        "model_id": HellerHagerP1Module.module_id,
        "evaluation_semantics": (
            "external_physical_experiment_stage_evaluation_with_domain_stratification"
        ),
        "case_count": len(predictions),
        "model_status_counts": dict(
            sorted(Counter(row["model_status"] for row in predictions).items())
        ),
        "calibration_domain_counts": {
            "in_domain": len(in_domain),
            "out_of_domain": len(out_of_domain),
        },
        "failed_domain_check_counts": dict(sorted(failed_check_counts.items())),
        "metrics": {
            "all_external_cases": regression_metrics(predictions),
            "calibration_domain_only": regression_metrics(in_domain),
            "out_of_domain_only": regression_metrics(out_of_domain),
        },
        "predictions_sha256": content_hash(predictions),
        "predictions": predictions,
        "quality_audit": audit,
        "claim_boundary": {
            "external_p1_physical_evaluation_executed": True,
            "finite_slide_calibration_reproduced": False,
            "continuous_flow_transfer_test": True,
            "end_to_end_p0_p4_validation": False,
            "solver_validation": False,
        },
    }


def export_p1_stage_evaluation(
    raw_path: Path,
    suite_path: Path,
    results_json_path: Path,
    results_csv_path: Path,
    quality_path: Path,
) -> tuple[dict[str, Any], dict[str, Any]]:
    suite = build_darvenne_p1_suite(raw_path)
    audit = audit_stage_evaluation_suite(suite)
    if not audit["all_quality_checks_passed"]:
        raise ValueError("Generated Darvenne suite failed quality audit")
    results = evaluate_p1_suite(suite, run_dir=results_json_path.parent)

    write_json(suite_path, suite)
    write_json(results_json_path, results)
    write_json(quality_path, audit)
    results_csv_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "case_id",
        "source_experiment_number",
        "model_id",
        "model_status",
        "calibration_domain_status",
        "failed_domain_checks",
        "observed_amplitude_m",
        "predicted_amplitude_m",
        "signed_error_m",
        "absolute_error_m",
        "absolute_percentage_error",
        "impulse_product_parameter",
        "slide_froude_number",
        "relative_slide_thickness",
        "relative_slide_mass",
    ]
    with results_csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in results["predictions"]:
            output = dict(row)
            output["failed_domain_checks"] = ";".join(row["failed_domain_checks"])
            writer.writerow(output)
    return audit, results


def export_p2_stage_evaluation(
    raw_dir: Path,
    suite_path: Path,
    results_json_path: Path,
    results_csv_path: Path,
    quality_path: Path,
) -> tuple[dict[str, Any], dict[str, Any]]:
    suite = build_bullard_p2_suite(raw_dir)
    audit = audit_stage_evaluation_suite(suite)
    if not audit["all_quality_checks_passed"]:
        raise ValueError("Generated Bullard suite failed quality audit")
    results = evaluate_p2_suite(suite)
    write_json(suite_path, suite)
    write_json(results_json_path, results)
    write_json(quality_path, audit)

    results_csv_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "case_id",
        "source_filename",
        "model_id",
        "model_status",
        "calibration_domain_status",
        "failed_domain_checks",
        "impact_water_depth_m",
        "target_probe",
        "reference_amplitude_m",
        "observed_amplitude_m",
        "predicted_amplitude_m",
        "signed_error_m",
        "absolute_error_m",
        "absolute_percentage_error",
        "observed_amplitude_ratio",
        "predicted_amplitude_ratio",
        "observed_decay_exponent",
        "model_decay_exponent",
        "inferred_impulse_product_parameter",
    ]
    with results_csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in results["predictions"]:
            output = dict(row)
            output["failed_domain_checks"] = ";".join(row["failed_domain_checks"])
            writer.writerow(output)
    return audit, results


def export_p3_stage_evaluation(
    pdf_path: Path,
    suite_path: Path,
    results_json_path: Path,
    results_csv_path: Path,
    quality_path: Path,
) -> tuple[dict[str, Any], dict[str, Any]]:
    suite = build_dabral_p3_suite(pdf_path)
    audit = audit_stage_evaluation_suite(suite)
    if not audit["all_quality_checks_passed"]:
        raise ValueError("Generated Dabral P3 suite failed quality audit")
    results = evaluate_p3_suite(suite)
    write_json(suite_path, suite)
    write_json(results_json_path, results)
    write_json(quality_path, audit)

    results_csv_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "case_id",
        "model_id",
        "model_status",
        "calibration_domain_status",
        "measured_static_head_m",
        "velocity_head_m",
        "energy_head_m",
        "observed_discharge_m3_s",
        "predicted_discharge_m3_s",
        "static_head_only_prediction_m3_s",
        "signed_error_m3_s",
        "absolute_error_m3_s",
        "absolute_percentage_error",
        "observed_effective_coefficient_si",
        "model_coefficient_si",
    ]
    with results_csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in results["predictions"]:
            writer.writerow({name: row[name] for name in fieldnames})
    return audit, results


def export_p4_stage_evaluation(
    pdf_path: Path,
    suite_path: Path,
    results_json_path: Path,
    quality_path: Path,
) -> tuple[dict[str, Any], dict[str, Any]]:
    suite = build_balmforth_p4_suite(pdf_path)
    audit = audit_stage_evaluation_suite(suite)
    if not audit["all_quality_checks_passed"]:
        raise ValueError("Generated Balmforth P4 suite failed quality audit")
    results = evaluate_p4_coverage(suite)
    write_json(suite_path, suite)
    write_json(results_json_path, results)
    write_json(quality_path, audit)
    return audit, results


def build_stage_evaluation_index(validation_dir: Path) -> dict[str, Any]:
    paths = {
        "P1": validation_dir / "p1_darvenne_2024_results_v0.1.json",
        "P2": validation_dir / "p2_bullard_2019_results_v0.1.json",
        "P3": validation_dir / "p3_dabral_2014_results_v0.1.json",
        "P4": validation_dir / "p4_balmforth_2008_coverage_v0.1.json",
    }
    missing = [str(path) for path in paths.values() if not path.exists()]
    if missing:
        raise FileNotFoundError(f"Missing stage-evaluation result files: {missing}")
    reports = {
        stage: json.loads(path.read_text(encoding="utf-8"))
        for stage, path in paths.items()
    }
    stage_summary = {
        "P1": {
            "case_count": reports["P1"]["case_count"],
            "numeric_scorable_count": reports["P1"]["case_count"],
            "domain_counts": reports["P1"]["calibration_domain_counts"],
            "primary_metrics": reports["P1"]["metrics"]["all_external_cases"],
            "evidence_role": "independent_continuous_granular_flow_experiment",
        },
        "P2": {
            "case_count": reports["P2"]["case_count"],
            "numeric_scorable_count": reports["P2"]["case_count"],
            "domain_counts": reports["P2"]["calibration_domain_counts"],
            "primary_metrics": reports["P2"]["metrics"]["all_external_cases"],
            "by_target_probe": reports["P2"]["metrics"]["by_target_probe"],
            "evidence_role": "independent_flume_geometry_stress_test",
        },
        "P3": {
            "case_count": reports["P3"]["case_count"],
            "numeric_scorable_count": reports["P3"]["case_count"],
            "domain_counts": reports["P3"]["calibration_domain_counts"],
            "primary_metrics": reports["P3"]["metrics"]["all_external_cases"],
            "evidence_role": "independent_steady_broad_crested_weir_component_test",
        },
        "P4": {
            "case_count": reports["P4"]["case_count"],
            "numeric_scorable_count": reports["P4"]["scorable_case_count"],
            "coverage_fraction": reports["P4"]["coverage_fraction"],
            "evidence_role": "independent_qualitative_multi_overtopping_experiment",
        },
    }
    total_cases = sum(stage["case_count"] for stage in stage_summary.values())
    numeric_cases = sum(
        stage["numeric_scorable_count"] for stage in stage_summary.values()
    )
    all_audits_pass = all(
        report["quality_audit"]["all_quality_checks_passed"]
        for report in reports.values()
    )
    checks = {
        "all_four_stages_have_independent_cases": all(
            stage["case_count"] > 0 for stage in stage_summary.values()
        ),
        "p1_p2_p3_numeric_evaluations_executed": all(
            stage_summary[stage]["numeric_scorable_count"] > 0
            for stage in ("P1", "P2", "P3")
        ),
        "p4_numeric_gap_is_explicit": stage_summary["P4"][
            "numeric_scorable_count"
        ]
        == 0
        and reports["P4"]["claim_boundary"][
            "external_p4_numeric_evaluation_executed"
        ]
        is False,
        "all_source_suite_quality_audits_pass": all_audits_pass,
        "p2_systematic_over_decay_detected": reports["P2"]["metrics"][
            "all_external_cases"
        ]["mean_bias_m"]
        < 0,
        "no_end_to_end_validation_claim": all(
            not report.get("claim_boundary", {}).get(
                "end_to_end_p0_p4_validation", False
            )
            for report in reports.values()
        ),
    }
    benchmark_gate_passed = all(checks.values())
    return {
        "schema_version": "0.1",
        "index_id": "P1_P4_STAGE_EVALUATION_INDEX_V0_1",
        "index_semantics": (
            "independent_stage_cases_and_solver_development_gate_not_end_to_end_validation"
        ),
        "total_case_count": total_cases,
        "numeric_scorable_case_count": numeric_cases,
        "qualitative_or_blocked_case_count": total_cases - numeric_cases,
        "stage_summary": stage_summary,
        "quality_checks": checks,
        "all_quality_checks_passed": all(checks.values()),
        "solver_development_gate": {
            "benchmark_case_gate_passed": benchmark_gate_passed,
            "start_solver_development": benchmark_gate_passed,
            "first_solver_scope": (
                "two_dimensional_depth_averaged_wave_propagation_with_mass_conservation"
            ),
            "first_solver_target_stage": "P2",
            "primary_objective": (
                "replace free-radial scalar decay with a spatially resolved conservative baseline"
            ),
            "development_evidence": (
                "P2 x^(-2/3) law systematically underpredicts measured downstream amplitudes "
                "and error grows with probe distance"
            ),
            "p4_erosion_solver_status": (
                "defer_numeric_calibration_until_synchronized_hydraulic_and_material_data_exist"
            ),
            "solver_success_must_be_measured_against": [
                "mass_conservation_residual",
                "arrival_time_error",
                "probe_amplitude_error",
                "spatial_field_reproducibility",
                "stability_and_cfl_report",
            ],
        },
        "claim_boundary": {
            "stage_cases_created": True,
            "p1_p2_p3_external_numeric_evaluation_executed": True,
            "p4_external_numeric_evaluation_executed": False,
            "natural_lake_validation_complete": False,
            "end_to_end_p0_p4_validation_complete": False,
        },
        "source_result_sha256": {
            stage: sha256_file(path) for stage, path in paths.items()
        },
    }


def export_stage_evaluation_index(validation_dir: Path, output_path: Path) -> dict[str, Any]:
    index = build_stage_evaluation_index(validation_dir)
    write_json(output_path, index)
    return index
