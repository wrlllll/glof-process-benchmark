from __future__ import annotations

import csv
import tempfile
import unittest
from pathlib import Path

from glof_pipeline.tsho_reference import (
    TshoReferenceDataError,
    assess_reference_quality,
    export_tsho_reference_metrics,
    read_tsho_breach_flow_csv,
)


def write_fixture(path: Path, *, descending_time: bool = False) -> None:
    labels = [f"Scenario {index}" for index in range(1, 13)]
    group_header = ["Time (s)"] + ["Water depth of dam breach flow (m)"] + [""] * 11
    group_header += ["Discharge of dam breach flow (m3/s)"] + [""] * 11
    scenario_header = [""] + labels + labels
    times = [0.0, 10.0, 20.0]
    if descending_time:
        times[2] = 5.0
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(group_header)
        writer.writerow(scenario_header)
        for row_index, time_s in enumerate(times):
            depths = [
                float(row_index * (scenario_index + 1))
                for scenario_index in range(12)
            ]
            discharges = [
                float(row_index * (scenario_index + 1) * 2)
                for scenario_index in range(12)
            ]
            writer.writerow([time_s] + depths + discharges)


class TestTshoReferenceMetrics(unittest.TestCase):
    def test_two_row_header_and_metrics_are_parsed(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "reference.csv"
            write_fixture(path)
            parsed = read_tsho_breach_flow_csv(path)
            self.assertEqual(len(parsed["scenarios"]), 12)
            self.assertEqual(parsed["time_axis"]["sample_count"], 3)
            self.assertTrue(parsed["time_axis"]["uniform"])
            scenario = parsed["scenarios"][0]
            self.assertEqual(scenario["peak_discharge_m3_s"], 4.0)
            self.assertEqual(scenario["integrated_discharge_volume_m3"], 40.0)
            self.assertEqual(scenario["duration_above_1pct_peak_s"], 10.0)
            self.assertEqual(scenario["parameter_mapping_status"], "unresolved_in_public_machine_readable_metadata")

    def test_quality_keeps_parameter_mapping_unresolved(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "reference.csv"
            write_fixture(path)
            quality = assess_reference_quality(read_tsho_breach_flow_csv(path))
            self.assertTrue(quality["all_checks_passed"])
            self.assertTrue(quality["checks"]["parameter_mapping_not_invented"])

    def test_hash_mismatch_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "reference.csv"
            write_fixture(path)
            with self.assertRaises(TshoReferenceDataError):
                read_tsho_breach_flow_csv(path, expected_sha256="0" * 64)

    def test_non_increasing_time_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "reference.csv"
            write_fixture(path, descending_time=True)
            with self.assertRaises(TshoReferenceDataError):
                read_tsho_breach_flow_csv(path)

    def test_export_writes_json_csv_and_quality(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "reference.csv"
            write_fixture(source)
            result = export_tsho_reference_metrics(
                source,
                output_root=root / "out",
                expected_sha256=None,
            )
            self.assertTrue(result["quality_report"]["all_checks_passed"])
            self.assertEqual(len(list((root / "out").glob("*"))), 3)


if __name__ == "__main__":
    unittest.main()
