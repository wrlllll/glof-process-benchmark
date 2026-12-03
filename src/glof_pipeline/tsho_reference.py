from __future__ import annotations

import csv
import hashlib
import math
from pathlib import Path
from typing import Any

from .serialization import write_json


REFERENCE_SOURCE_ID = "TSHO_GLOF_SIM_EIDC_2021"
REFERENCE_SOURCE_DOI = "10.5285/f4292d99-de93-4a28-a821-b2a6a826df4c"
EXPECTED_SOURCE_SHA256 = (
    "c28a44fe1e1fa45f4fbba9625607e62c90ea752adfd7312e65c2154f5bf3c08d"
)


class TshoReferenceDataError(ValueError):
    pass


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _trapezoid(times: list[float], values: list[float]) -> float:
    return sum(
        (right_time - left_time) * (left_value + right_value) / 2.0
        for left_time, right_time, left_value, right_value in zip(
            times,
            times[1:],
            values,
            values[1:],
        )
    )


def _positive_duration(times: list[float], values: list[float]) -> float:
    positive_indices = [index for index, value in enumerate(values) if value > 0.0]
    if not positive_indices:
        return 0.0
    return times[positive_indices[-1]] - times[positive_indices[0]]


def _duration_above_fraction_of_peak(
    times: list[float],
    values: list[float],
    *,
    fraction: float,
) -> float:
    peak = max(values)
    if peak <= 0.0:
        return 0.0
    threshold = fraction * peak
    indices = [index for index, value in enumerate(values) if value >= threshold]
    return times[indices[-1]] - times[indices[0]] if indices else 0.0


def read_tsho_breach_flow_csv(
    path: Path,
    *,
    expected_sha256: str | None = None,
) -> dict[str, Any]:
    actual_sha256 = _sha256_file(path)
    if expected_sha256 and actual_sha256 != expected_sha256:
        raise TshoReferenceDataError(
            f"Source SHA-256 mismatch: expected {expected_sha256}, got {actual_sha256}."
        )
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        try:
            group_header = next(reader)
            scenario_header = next(reader)
        except StopIteration as error:
            raise TshoReferenceDataError("Reference CSV must contain two header rows.") from error
        if not group_header or group_header[0].strip() != "Time (s)":
            raise TshoReferenceDataError("First column must be 'Time (s)'.")
        if len(group_header) < 25 or len(scenario_header) < 25:
            raise TshoReferenceDataError("Reference CSV must contain 12 depth and 12 discharge columns.")
        if group_header[1].strip() != "Water depth of dam breach flow (m)":
            raise TshoReferenceDataError("Depth column group header is missing.")
        if group_header[13].strip() != "Discharge of dam breach flow (m3/s)":
            raise TshoReferenceDataError("Discharge column group header is missing.")
        expected_labels = [f"Scenario {index}" for index in range(1, 13)]
        depth_labels = [value.strip() for value in scenario_header[1:13]]
        discharge_labels = [value.strip() for value in scenario_header[13:25]]
        if depth_labels != expected_labels or discharge_labels != expected_labels:
            raise TshoReferenceDataError(
                "Scenario labels must be Scenario 1 through Scenario 12 in both groups."
            )
        times: list[float] = []
        depths = [[] for _ in range(12)]
        discharges = [[] for _ in range(12)]
        for line_number, row in enumerate(reader, start=3):
            if not row or not row[0].strip():
                continue
            if len(row) < 25:
                raise TshoReferenceDataError(
                    f"Data row {line_number} has {len(row)} columns; expected at least 25."
                )
            try:
                time_s = float(row[0])
                depth_values = [float(value) for value in row[1:13]]
                discharge_values = [float(value) for value in row[13:25]]
            except ValueError as error:
                raise TshoReferenceDataError(
                    f"Non-numeric value at data row {line_number}."
                ) from error
            if not math.isfinite(time_s) or any(
                not math.isfinite(value)
                for value in depth_values + discharge_values
            ):
                raise TshoReferenceDataError(
                    f"Non-finite value at data row {line_number}."
                )
            if any(value < 0.0 for value in depth_values + discharge_values):
                raise TshoReferenceDataError(
                    f"Negative depth or discharge at data row {line_number}."
                )
            if times and time_s <= times[-1]:
                raise TshoReferenceDataError(
                    f"Time must be strictly increasing at data row {line_number}."
                )
            times.append(time_s)
            for index in range(12):
                depths[index].append(depth_values[index])
                discharges[index].append(discharge_values[index])
    if len(times) < 2:
        raise TshoReferenceDataError("Reference CSV must contain at least two data rows.")
    time_steps = [right - left for left, right in zip(times, times[1:])]
    scenarios = []
    for index in range(12):
        depth_series = depths[index]
        discharge_series = discharges[index]
        max_depth = max(depth_series)
        peak_discharge = max(discharge_series)
        max_depth_index = depth_series.index(max_depth)
        peak_index = discharge_series.index(peak_discharge)
        scenarios.append(
            {
                "reference_scenario_id": f"TSHO_ROLPA_EIDC_SCENARIO_{index + 1:02d}",
                "source_scenario_label": f"Scenario {index + 1}",
                "parameter_mapping_status": "unresolved_in_public_machine_readable_metadata",
                "sample_count": len(times),
                "time_start_s": times[0],
                "time_end_s": times[-1],
                "time_step_s": time_steps[0],
                "maximum_breach_flow_depth_m": max_depth,
                "time_of_maximum_breach_flow_depth_s": times[max_depth_index],
                "peak_discharge_m3_s": peak_discharge,
                "time_of_peak_discharge_s": times[peak_index],
                "integrated_discharge_volume_m3": _trapezoid(times, discharge_series),
                "positive_discharge_duration_s": _positive_duration(
                    times,
                    discharge_series,
                ),
                "duration_above_1pct_peak_s": _duration_above_fraction_of_peak(
                    times,
                    discharge_series,
                    fraction=0.01,
                ),
                "state": (
                    "modelled_breach_outflow"
                    if peak_discharge > 0.0
                    else "no_modelled_breach_outflow"
                ),
                "source_id": REFERENCE_SOURCE_ID,
                "source_doi": REFERENCE_SOURCE_DOI,
                "source_sha256": actual_sha256,
                "label_semantics": (
                    "published_empirical_breach_plus_2d_swe_model_output_not_observation"
                ),
            }
        )
    return {
        "source": {
            "source_id": REFERENCE_SOURCE_ID,
            "doi": REFERENCE_SOURCE_DOI,
            "path": str(path),
            "sha256": actual_sha256,
            "license": "Open Government Licence v3.0",
        },
        "headers": {
            "time": group_header[0].strip(),
            "depth_group": group_header[1].strip(),
            "discharge_group": group_header[13].strip(),
            "scenario_labels": expected_labels,
        },
        "time_axis": {
            "sample_count": len(times),
            "start_s": times[0],
            "end_s": times[-1],
            "minimum_step_s": min(time_steps),
            "maximum_step_s": max(time_steps),
            "uniform": math.isclose(min(time_steps), max(time_steps), abs_tol=1e-12),
        },
        "scenarios": scenarios,
    }


def assess_reference_quality(parsed: dict[str, Any]) -> dict[str, Any]:
    scenarios = parsed["scenarios"]
    ids = [item["reference_scenario_id"] for item in scenarios]
    peak_values = [float(item["peak_discharge_m3_s"]) for item in scenarios]
    depth_values = [float(item["maximum_breach_flow_depth_m"]) for item in scenarios]
    triplet_peak_monotonic = all(
        group[0] < group[1] < group[2]
        for group in (
            peak_values[start : start + 3]
            for start in range(0, len(peak_values), 3)
        )
    )
    triplet_depth_monotonic = all(
        group[0] < group[1] < group[2]
        for group in (
            depth_values[start : start + 3]
            for start in range(0, len(depth_values), 3)
        )
    )
    checks = {
        "twelve_scenarios_present": len(scenarios) == 12,
        "scenario_ids_unique": len(ids) == len(set(ids)),
        "time_axis_uniform": parsed["time_axis"]["uniform"],
        "all_series_nonempty": all(item["sample_count"] > 1 for item in scenarios),
        "all_peaks_positive": all(value > 0.0 for value in peak_values),
        "all_volumes_positive": all(
            item["integrated_discharge_volume_m3"] > 0.0 for item in scenarios
        ),
        "anonymous_triplet_peak_order_consistent": triplet_peak_monotonic,
        "anonymous_triplet_depth_order_consistent": triplet_depth_monotonic,
        "parameter_mapping_not_invented": all(
            item["parameter_mapping_status"]
            == "unresolved_in_public_machine_readable_metadata"
            for item in scenarios
        ),
    }
    return {
        "source_id": parsed["source"]["source_id"],
        "source_sha256": parsed["source"]["sha256"],
        "scenario_count": len(scenarios),
        "peak_discharge_range_m3_s": [min(peak_values), max(peak_values)],
        "maximum_breach_flow_depth_range_m": [min(depth_values), max(depth_values)],
        "integrated_volume_range_m3": [
            min(item["integrated_discharge_volume_m3"] for item in scenarios),
            max(item["integrated_discharge_volume_m3"] for item in scenarios),
        ],
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "mapping_status": (
            "P3_reference_metrics_extracted_scenario_parameter_mapping_unresolved"
        ),
        "limitations": [
            "The 12 series are model outputs, not observed GLOF hydrographs.",
            "Scenario numbers are retained because a machine-readable parameter map was not found.",
            "Integrated volume uses trapezoidal integration of rounded published CSV values.",
            "Positive duration is based on published values strictly greater than zero.",
            "The 1%-of-peak duration is reported to reduce sensitivity to rounded positive tails.",
        ],
    }


def export_tsho_reference_metrics(
    source_path: Path,
    *,
    output_root: Path,
    expected_sha256: str = EXPECTED_SOURCE_SHA256,
) -> dict[str, Any]:
    parsed = read_tsho_breach_flow_csv(
        source_path,
        expected_sha256=expected_sha256,
    )
    quality = assess_reference_quality(parsed)
    output_root.mkdir(parents=True, exist_ok=True)
    write_json(output_root / "tsho_rolpa_p3_reference_metrics_v0.1.json", parsed)
    write_json(output_root / "tsho_rolpa_p3_reference_quality_v0.1.json", quality)
    csv_path = output_root / "tsho_rolpa_p3_reference_metrics_v0.1.csv"
    fields = [
        "reference_scenario_id",
        "source_scenario_label",
        "parameter_mapping_status",
        "sample_count",
        "time_start_s",
        "time_end_s",
        "time_step_s",
        "maximum_breach_flow_depth_m",
        "time_of_maximum_breach_flow_depth_s",
        "peak_discharge_m3_s",
        "time_of_peak_discharge_s",
        "integrated_discharge_volume_m3",
        "positive_discharge_duration_s",
        "duration_above_1pct_peak_s",
        "state",
        "source_id",
        "source_doi",
        "source_sha256",
        "label_semantics",
    ]
    with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(parsed["scenarios"])
    return {"parsed": parsed, "quality_report": quality}
