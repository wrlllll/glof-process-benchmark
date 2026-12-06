from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.spatial_benchmark import (  # noqa: E402
    SPATIAL_TASK_IDS,
    score_spatial_predictions,
)


def _read_jsonl(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Score a spatial dynamics pilot prediction JSONL file."
    )
    parser.add_argument("--task-id", required=True, choices=SPATIAL_TASK_IDS)
    parser.add_argument(
        "--split", default="test", choices=("train", "validation", "test")
    )
    parser.add_argument("--predictions", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    reference_path = (
        REPO_ROOT
        / "benchmark"
        / "spatial_v0.1"
        / "data"
        / args.task_id
        / f"{args.split}.jsonl"
    )
    result = score_spatial_predictions(
        _read_jsonl(reference_path), _read_jsonl(args.predictions)
    )
    rendered = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
