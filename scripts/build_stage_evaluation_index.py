from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.stage_evaluation import export_stage_evaluation_index  # noqa: E402


DEFAULT_DIR = REPO_ROOT / "artifacts" / "validation"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build the unified P1-P4 independent evaluation index and solver gate."
    )
    parser.add_argument("--validation-dir", type=Path, default=DEFAULT_DIR)
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_DIR / "stage_evaluation_index_v0.1.json",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    index = export_stage_evaluation_index(args.validation_dir, args.output)
    print(
        json.dumps(
            {
                "total_case_count": index["total_case_count"],
                "numeric_scorable_case_count": index[
                    "numeric_scorable_case_count"
                ],
                "all_quality_checks_passed": index[
                    "all_quality_checks_passed"
                ],
                "solver_development_gate": index["solver_development_gate"],
                "output": str(args.output),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if index["all_quality_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
