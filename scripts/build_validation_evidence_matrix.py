from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.validation_evidence import export_quality_report  # noqa: E402


DEFAULT_MATRIX = (
    REPO_ROOT / "artifacts" / "validation" / "P0_P4_validation_evidence_matrix_v0.1.csv"
)
DEFAULT_REPORT = REPO_ROOT / "artifacts" / "validation" / "quality_report_v0.1.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Audit the P0-P4 validation evidence matrix and export a quality report."
    )
    parser.add_argument("--matrix", type=Path, default=DEFAULT_MATRIX)
    parser.add_argument("--output", type=Path, default=DEFAULT_REPORT)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    report = export_quality_report(args.matrix, args.output)
    print(
        json.dumps(
            {
                "record_count": report["record_count"],
                "stage_counts": report["stage_counts"],
                "grade_counts": report["grade_counts"],
                "all_quality_checks_passed": report["all_quality_checks_passed"],
                "output": str(args.output),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if report["all_quality_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
