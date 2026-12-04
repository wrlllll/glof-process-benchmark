from __future__ import annotations

import csv
import json
import tempfile
import unittest
from pathlib import Path

from glof_pipeline.tsho_visualization import (
    TshoVisualizationDataError,
    build_tsho_reference_viewer_manifest,
    export_tsho_reference_viewer,
    read_tsho_bathymetry_points,
)


def write_bathymetry_fixture(path: Path, *, bad_column: bool = False) -> None:
    fields = ["PT_ID", "East", "North", "Elev(m)", "No_Sats", "Date", "Time"]
    if bad_column:
        fields[3] = "Depth"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(fields)
        for index in range(40):
            writer.writerow(
                [
                    index + 1,
                    447000.0 + index * 3.0,
                    3082000.0 + (index % 8) * 5.0,
                    -float((index * 7) % 31),
                    "SATS:5",
                    "DATE:05-07-2019",
                    f"TIME:04:52:{index:02d}",
                ]
            )


def write_reference_fixture(path: Path) -> None:
    labels = [f"Scenario {index}" for index in range(1, 13)]
    group_header = ["Time (s)"] + ["Water depth of dam breach flow (m)"] + [""] * 11
    group_header += ["Discharge of dam breach flow (m3/s)"] + [""] * 11
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(group_header)
        writer.writerow([""] + labels + labels)
        for time_index in range(61):
            time_s = float(time_index * 10)
            pulse = max(0.0, 1.0 - abs(time_index - 22) / 22.0)
            depths = [
                round(pulse * (scenario_index + 1) * 0.7, 5)
                for scenario_index in range(12)
            ]
            discharges = [
                round(pulse * (scenario_index + 1) * 15.0, 5)
                for scenario_index in range(12)
            ]
            writer.writerow([time_s, *depths, *discharges])


class TestTshoReferenceVisualization(unittest.TestCase):
    def _fixtures(self, root: Path) -> tuple[Path, Path]:
        bathymetry = root / "bathymetry.csv"
        reference = root / "reference.csv"
        write_bathymetry_fixture(bathymetry)
        write_reference_fixture(reference)
        return bathymetry, reference

    def test_manifest_preserves_peaks_and_stage_coverage_semantics(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bathymetry, reference = self._fixtures(Path(temp))
            manifest = build_tsho_reference_viewer_manifest(
                bathymetry,
                reference,
                expected_bathymetry_sha256=None,
                expected_reference_sha256=None,
                maximum_base_frames=12,
                maximum_map_points=10,
            )
            self.assertEqual(len(manifest["scenarios"]), 12)
            self.assertEqual(manifest["bathymetry"]["full_point_count"], 40)
            self.assertLess(manifest["bathymetry"]["display_point_count"], 40)
            self.assertTrue(manifest["all_quality_checks_passed"])
            self.assertTrue(
                manifest["quality_checks"][
                    "exact_depth_and_discharge_peaks_preserved"
                ]
            )
            coverage = {item["stage"]: item["status"] for item in manifest["process_coverage"]}
            self.assertEqual(coverage["P3"], "published_reference_model_output")
            self.assertEqual(coverage["P1"], "not_available")
            self.assertIn("not_completed_local_p0_p4_run", manifest["viewer_semantics"])

    def test_parameter_mapping_is_not_invented(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bathymetry, reference = self._fixtures(Path(temp))
            manifest = build_tsho_reference_viewer_manifest(
                bathymetry,
                reference,
                expected_bathymetry_sha256=None,
                expected_reference_sha256=None,
            )
            self.assertTrue(
                manifest["quality_checks"][
                    "scenario_parameter_mapping_remains_unresolved"
                ]
            )
            self.assertTrue(
                all(
                    "unresolved" in scenario["parameter_mapping_status"]
                    for scenario in manifest["scenarios"]
                )
            )

    def test_bathymetry_hash_and_schema_failures_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bathymetry = root / "bathymetry.csv"
            write_bathymetry_fixture(bathymetry)
            with self.assertRaises(TshoVisualizationDataError):
                read_tsho_bathymetry_points(
                    bathymetry,
                    expected_sha256="0" * 64,
                )
            write_bathymetry_fixture(bathymetry, bad_column=True)
            with self.assertRaises(TshoVisualizationDataError):
                read_tsho_bathymetry_points(bathymetry)

    def test_export_creates_reviewable_dependency_free_bundle(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bathymetry, reference = self._fixtures(root)
            manifest_path = root / "manifest.json"
            png_path = root / "overview.png"
            html_path = root / "viewer.html"
            result = export_tsho_reference_viewer(
                bathymetry,
                reference,
                evidence_quality_path=None,
                manifest_path=manifest_path,
                png_path=png_path,
                html_path=html_path,
                expected_bathymetry_sha256=None,
                expected_reference_sha256=None,
            )
            self.assertTrue(result["all_quality_checks_passed"])
            self.assertGreater(png_path.stat().st_size, 40_000)
            self.assertEqual(png_path.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")
            html = html_path.read_text(encoding="utf-8")
            self.assertIn('id="manifest-data"', html)
            self.assertIn("reference_data_driven_cross_region_preview", html)
            self.assertIn("非观测事件", html)
            self.assertNotIn("<script src=", html)
            exported = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(exported["viewer_id"], result["viewer_id"])


if __name__ == "__main__":
    unittest.main()
