from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.bathymetry_intake import (  # noqa: E402
    BathymetryGridSpec,
    build_relative_bathymetry_grid,
)


SOURCE_PATH = (
    REPO_ROOT
    / "data"
    / "raw"
    / "tsho_rolpa"
    / "topobathymetry"
    / "Bathymetry_TSHO_ROLPA_16MAY.csv"
)
OUTPUT_PATH = (
    REPO_ROOT / "artifacts" / "s7" / "tsho_rolpa_relative_bathymetry_grid_v0.1.json"
)


class TestBathymetryIntake(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(OUTPUT_PATH.read_text(encoding="utf-8"))

    def test_source_and_crs_are_verified(self) -> None:
        self.assertEqual(self.report["source"]["point_count"], 6651)
        self.assertEqual(self.report["grid"]["horizontal_crs"], "EPSG:32645")
        self.assertTrue(self.report["quality_checks"]["source_hash_matches"])

    def test_grid_has_explicit_nodata_and_valid_cells(self) -> None:
        cells = self.report["grid"]["relative_bed_value_m"]
        flat = [value for row in cells for value in row]
        self.assertIn(None, flat)
        self.assertTrue(any(value is not None for value in flat))
        self.assertGreater(self.report["interpolation"]["valid_cell_fraction"], 0.1)
        self.assertLess(self.report["interpolation"]["valid_cell_fraction"], 1.0)

    def test_vertical_datum_blocks_solver_readiness(self) -> None:
        readiness = self.report["solver_readiness"]
        self.assertFalse(readiness["ready"])
        self.assertIn(
            "absolute_vertical_datum_unresolved", readiness["blocking_reasons"]
        )
        self.assertIn("benchmark_ground_truth", readiness["prohibited_use"])

    def test_build_is_deterministic(self) -> None:
        rebuilt = build_relative_bathymetry_grid(
            SOURCE_PATH,
            spec=BathymetryGridSpec(cell_size_m=50.0),
        )
        self.assertEqual(
            rebuilt["grid_content_sha256"], self.report["grid_content_sha256"]
        )

    def test_grid_spec_rejects_invalid_values(self) -> None:
        with self.assertRaises(ValueError):
            BathymetryGridSpec(cell_size_m=0.0)


if __name__ == "__main__":
    unittest.main()
