"""Deterministic parameter-envelope experiments for the S3 P3 adapter."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from .executor import build_hybrid_p3_pipeline
from .serialization import read_json


COEFFICIENTS_SI = (1.38, 1.45, 1.71)
EFFECTIVE_LENGTHS_M = (12.5, 25.0, 50.0)
BASELINE_COEFFICIENT_SI = 1.45
BASELINE_EFFECTIVE_LENGTH_M = 25.0


def _run_variant(
    *,
    project_root: Path,
    output_root: Path,
    scenario: dict[str, Any],
    variant_id: str,
    variant_type: str,
    coefficient_si: float,
    effective_length_m: float,
    include_velocity_head: bool,
) -> dict[str, Any]:
    pipeline = build_hybrid_p3_pipeline(
        project_root=project_root,
        effective_weir_length_m=effective_length_m,
        weir_coefficient_si=coefficient_si,
        include_velocity_head=include_velocity_head,
    )
    result = pipeline.run(
        scenario,
        output_root=output_root / variant_id,
        seed=31,
    )
    p3 = result.stage_results["P3"]
    if result.status != "succeeded":
        raise RuntimeError(f"Sensitivity variant failed: {variant_id}")
    return {
        "variant_id": variant_id,
        "variant_type": variant_type,
        "weir_coefficient_si": coefficient_si,
        "effective_weir_length_m": effective_length_m,
        "include_velocity_head": include_velocity_head,
        "overtopping_state": p3.outputs["overtopping_state"],
        "peak_discharge_m3_s": p3.outputs["overtopping_peak_discharge_m3_s"],
        "overtopping_volume_m3": p3.outputs["overtopping_volume_m3"],
        "overtopping_duration_s": p3.outputs["overtopping_duration_s"],
        "maximum_energy_head_above_crest_m": p3.outputs[
            "maximum_energy_head_above_crest_m"
        ],
        "applicability_status": p3.applicability["status"],
    }


def run_p3_sensitivity(
    *,
    project_root: Path,
    output_root: Path,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    project_root = project_root.resolve()
    scenario = read_json(
        project_root
        / "artifacts"
        / "s1"
        / "examples"
        / "scenario_valid_minimal.json"
    )
    rows: list[dict[str, Any]] = []
    for coefficient in COEFFICIENTS_SI:
        for length in EFFECTIVE_LENGTHS_M:
            rows.append(
                _run_variant(
                    project_root=project_root,
                    output_root=output_root,
                    scenario=scenario,
                    variant_id=f"grid_c{coefficient:.2f}_l{length:g}",
                    variant_type="coefficient_length_grid",
                    coefficient_si=coefficient,
                    effective_length_m=length,
                    include_velocity_head=True,
                )
            )
    rows.append(
        _run_variant(
            project_root=project_root,
            output_root=output_root,
            scenario=scenario,
            variant_id="ablation_no_velocity_head",
            variant_type="component_ablation",
            coefficient_si=BASELINE_COEFFICIENT_SI,
            effective_length_m=BASELINE_EFFECTIVE_LENGTH_M,
            include_velocity_head=False,
        )
    )
    summary = summarize_p3_sensitivity(rows)
    baseline = next(
        row
        for row in rows
        if row["weir_coefficient_si"] == BASELINE_COEFFICIENT_SI
        and row["effective_weir_length_m"] == BASELINE_EFFECTIVE_LENGTH_M
        and row["include_velocity_head"]
    )
    for row in rows:
        row["peak_ratio_to_baseline"] = round(
            row["peak_discharge_m3_s"] / baseline["peak_discharge_m3_s"], 9
        )
        row["volume_ratio_to_baseline"] = round(
            row["overtopping_volume_m3"] / baseline["overtopping_volume_m3"], 9
        )
    return rows, summary


def _strictly_increasing(values: list[float]) -> bool:
    return all(left < right for left, right in zip(values, values[1:]))


def summarize_p3_sensitivity(rows: list[dict[str, Any]]) -> dict[str, Any]:
    grid = [row for row in rows if row["variant_type"] == "coefficient_length_grid"]
    baseline = next(
        row
        for row in grid
        if row["weir_coefficient_si"] == BASELINE_COEFFICIENT_SI
        and row["effective_weir_length_m"] == BASELINE_EFFECTIVE_LENGTH_M
    )
    no_velocity_head = next(
        row for row in rows if row["variant_id"] == "ablation_no_velocity_head"
    )

    coefficient_monotonic = all(
        _strictly_increasing(
            [
                row[metric]
                for row in sorted(
                    [item for item in grid if item["effective_weir_length_m"] == length],
                    key=lambda item: item["weir_coefficient_si"],
                )
            ]
        )
        for length in EFFECTIVE_LENGTHS_M
        for metric in ("peak_discharge_m3_s", "overtopping_volume_m3")
    )
    length_monotonic = all(
        _strictly_increasing(
            [
                row[metric]
                for row in sorted(
                    [item for item in grid if item["weir_coefficient_si"] == coefficient],
                    key=lambda item: item["effective_weir_length_m"],
                )
            ]
        )
        for coefficient in COEFFICIENTS_SI
        for metric in ("peak_discharge_m3_s", "overtopping_volume_m3")
    )
    normalized_peak = [
        row["peak_discharge_m3_s"]
        / (row["weir_coefficient_si"] * row["effective_weir_length_m"])
        for row in grid
    ]
    normalized_volume = [
        row["overtopping_volume_m3"]
        / (row["weir_coefficient_si"] * row["effective_weir_length_m"])
        for row in grid
    ]
    linear_tolerance = 1e-6
    linear_scaling = (
        max(normalized_peak) - min(normalized_peak) <= linear_tolerance
        and max(normalized_volume) - min(normalized_volume) <= linear_tolerance
    )
    grid_states = {row["overtopping_state"] for row in grid}
    grid_durations = {row["overtopping_duration_s"] for row in grid}
    min_peak = min(row["peak_discharge_m3_s"] for row in grid)
    max_peak = max(row["peak_discharge_m3_s"] for row in grid)
    min_volume = min(row["overtopping_volume_m3"] for row in grid)
    max_volume = max(row["overtopping_volume_m3"] for row in grid)
    expected_envelope_ratio = (
        max(COEFFICIENTS_SI)
        / min(COEFFICIENTS_SI)
        * max(EFFECTIVE_LENGTHS_M)
        / min(EFFECTIVE_LENGTHS_M)
    )
    return {
        "schema_version": "0.1",
        "scenario_id": "PALCACOCHA_TOY_001",
        "run_count": len(rows),
        "design": {
            "coefficients_si": list(COEFFICIENTS_SI),
            "effective_lengths_m": list(EFFECTIVE_LENGTHS_M),
            "effective_length_semantics": "design_factors_not_field_measurements",
            "component_ablation": "remove_velocity_head",
        },
        "checks": {
            "coefficient_monotonic_peak_and_volume": coefficient_monotonic,
            "effective_length_monotonic_peak_and_volume": length_monotonic,
            "coefficient_length_linear_scaling": linear_scaling,
            "grid_state_invariant": len(grid_states) == 1,
            "grid_duration_invariant": len(grid_durations) == 1,
            "velocity_head_does_not_reduce_peak": (
                baseline["peak_discharge_m3_s"]
                >= no_velocity_head["peak_discharge_m3_s"]
            ),
            "velocity_head_does_not_reduce_volume": (
                baseline["overtopping_volume_m3"]
                >= no_velocity_head["overtopping_volume_m3"]
            ),
        },
        "envelope": {
            "minimum_peak_discharge_m3_s": min_peak,
            "maximum_peak_discharge_m3_s": max_peak,
            "peak_ratio_max_to_min": round(max_peak / min_peak, 9),
            "minimum_overtopping_volume_m3": min_volume,
            "maximum_overtopping_volume_m3": max_volume,
            "volume_ratio_max_to_min": round(max_volume / min_volume, 9),
            "expected_linear_ratio_max_to_min": round(expected_envelope_ratio, 9),
        },
        "velocity_head_ablation": {
            "baseline_peak_discharge_m3_s": baseline["peak_discharge_m3_s"],
            "without_velocity_head_peak_discharge_m3_s": no_velocity_head[
                "peak_discharge_m3_s"
            ],
            "baseline_volume_m3": baseline["overtopping_volume_m3"],
            "without_velocity_head_volume_m3": no_velocity_head[
                "overtopping_volume_m3"
            ],
            "baseline_duration_s": baseline["overtopping_duration_s"],
            "without_velocity_head_duration_s": no_velocity_head[
                "overtopping_duration_s"
            ],
        },
        "interpretation_boundary": (
            "All values use a toy P2 dam-front hydrograph and validate P3 behavior only; "
            "they are not site predictions."
        ),
    }


def write_p3_sensitivity_artifacts(
    *,
    rows: list[dict[str, Any]],
    summary: dict[str, Any],
    artifact_dir: Path,
) -> tuple[Path, Path]:
    artifact_dir.mkdir(parents=True, exist_ok=True)
    csv_path = artifact_dir / "p3_sensitivity_results_v0.1.csv"
    json_path = artifact_dir / "p3_sensitivity_summary_v0.1.json"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    json_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return csv_path, json_path

