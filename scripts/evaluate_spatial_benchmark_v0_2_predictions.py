from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.spatial_benchmark_v0_2 import (  # noqa: E402
    SPATIAL_V02_TASK_IDS,
    score_v02_predictions,
)


def _read_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description="Score Spatial Dynamics v0.2 predictions.")
    parser.add_argument("--task-id", choices=SPATIAL_V02_TASK_IDS, required=True)
    parser.add_argument("--split", choices=("train", "validation", "test"), default="test")
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    reference = (
        REPO_ROOT / "benchmark" / "spatial_v0.2" / "data" / args.task_id / f"{args.split}.jsonl"
    )
    result = score_v02_predictions(_read_jsonl(reference), _read_jsonl(args.predictions))
    rendered = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
