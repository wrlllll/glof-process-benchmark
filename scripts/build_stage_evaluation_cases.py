from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.stage_evaluation import export_p1_stage_evaluation  # noqa: E402


DEFAULT_RAW = REPO_ROOT / "data" / "raw" / "validation" / "darvenne_2024" / "Open_Access"
DEFAULT_DIR = REPO_ROOT / "artifacts" / "validation"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build and score the independent Darvenne 2024 P1 evaluation suite."
    )
    parser.add_argument("--raw", type=Path, default=DEFAULT_RAW)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_DIR)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.raw.exists():
        raise SystemExit(
            f"Missing raw dataset: {args.raw}\n"
            "Run scripts/download_darvenne_2024_data.py first."
        )
    audit, results = export_p1_stage_evaluation(
        args.raw,
        args.output_dir / "stage_evaluation_cases_v0.1.json",
        args.output_dir / "p1_darvenne_2024_results_v0.1.json",
        args.output_dir / "p1_darvenne_2024_results_v0.1.csv",
        args.output_dir / "stage_evaluation_quality_report_v0.1.json",
    )
    print(
        json.dumps(
            {
                "suite_id": results["suite_id"],
                "case_count": results["case_count"],
                "calibration_domain_counts": results["calibration_domain_counts"],
                "metrics": results["metrics"],
                "all_quality_checks_passed": audit["all_quality_checks_passed"],
                "output_dir": str(args.output_dir),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
