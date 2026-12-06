from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.stage_evaluation import (  # noqa: E402
    export_p3_stage_evaluation,
    export_p4_stage_evaluation,
)


DEFAULT_DABRAL_PDF = (
    REPO_ROOT / "data" / "raw" / "validation" / "dabral_2014" / "dabral_2014.pdf"
)
DEFAULT_BALMFORTH_PDF = (
    REPO_ROOT / "data" / "raw" / "validation" / "balmforth_2008" / "jgr.pdf"
)
DEFAULT_OUTPUT_DIR = REPO_ROOT / "artifacts" / "validation"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build the independent P3 numeric suite and P4 capability-gap suite."
    )
    parser.add_argument("--dabral-pdf", type=Path, default=DEFAULT_DABRAL_PDF)
    parser.add_argument("--balmforth-pdf", type=Path, default=DEFAULT_BALMFORTH_PDF)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    for path in (args.dabral_pdf, args.balmforth_pdf):
        if not path.exists():
            raise SystemExit(f"Missing source PDF: {path}")
    p3_audit, p3_results = export_p3_stage_evaluation(
        args.dabral_pdf,
        args.output_dir / "p3_stage_evaluation_cases_v0.1.json",
        args.output_dir / "p3_dabral_2014_results_v0.1.json",
        args.output_dir / "p3_dabral_2014_results_v0.1.csv",
        args.output_dir / "p3_stage_evaluation_quality_report_v0.1.json",
    )
    p4_audit, p4_results = export_p4_stage_evaluation(
        args.balmforth_pdf,
        args.output_dir / "p4_stage_evaluation_cases_v0.1.json",
        args.output_dir / "p4_balmforth_2008_coverage_v0.1.json",
        args.output_dir / "p4_stage_evaluation_quality_report_v0.1.json",
    )
    print(
        json.dumps(
            {
                "p3": {
                    "case_count": p3_results["case_count"],
                    "metrics": p3_results["metrics"],
                    "all_quality_checks_passed": p3_audit[
                        "all_quality_checks_passed"
                    ],
                },
                "p4": {
                    "case_count": p4_results["case_count"],
                    "scorable_case_count": p4_results["scorable_case_count"],
                    "coverage_fraction": p4_results["coverage_fraction"],
                    "all_quality_checks_passed": p4_audit[
                        "all_quality_checks_passed"
                    ],
                },
                "output_dir": str(args.output_dir),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
