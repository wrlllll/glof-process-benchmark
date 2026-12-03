from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.benchmarking import (  # noqa: E402
    TASK_IDS,
    read_jsonl,
    score_prediction_rows,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Score one GLOF Process Benchmark v0.1 prediction JSONL file."
    )
    parser.add_argument("--task-id", choices=TASK_IDS, required=True)
    parser.add_argument(
        "--split",
        choices=("train", "validation", "test"),
        default="test",
    )
    parser.add_argument(
        "--predictions",
        type=Path,
        required=True,
        help="JSONL with sample_id and prediction fields.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Optional JSON result path; metrics are always printed.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    references = read_jsonl(
        PROJECT_ROOT
        / "benchmark"
        / "v0.1"
        / "data"
        / args.task_id
        / f"{args.split}.jsonl"
    )
    predictions = read_jsonl(args.predictions)
    result = score_prediction_rows(references, predictions)
    rendered = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
