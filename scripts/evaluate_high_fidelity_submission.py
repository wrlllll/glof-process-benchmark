from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.high_fidelity_audit import (  # noqa: E402
    compare_submission_to_reference,
)
from glof_pipeline.serialization import read_json  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate and compare one external high-fidelity submission."
    )
    parser.add_argument("submission", type=Path)
    parser.add_argument("--output", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    manifest = read_json(
        PROJECT_ROOT
        / "artifacts"
        / "s6"
        / "high_fidelity_audit_cases_v0.1.json"
    )
    submission = read_json(args.submission)
    case_id = submission.get("case_id")
    matches = [case for case in manifest["cases"] if case["case_id"] == case_id]
    if len(matches) != 1:
        result = {
            "valid": False,
            "case_id": case_id,
            "validation_errors": [f"Unknown or ambiguous case_id: {case_id!r}."],
            "comparison": None,
        }
    else:
        result = compare_submission_to_reference(matches[0], submission)
    rendered = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0 if result.get("valid") and result.get("evaluable") else 2


if __name__ == "__main__":
    raise SystemExit(main())
