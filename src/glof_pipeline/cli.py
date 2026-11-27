from __future__ import annotations

import argparse
import json
from pathlib import Path

from .executor import build_toy_pipeline
from .serialization import read_json


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the S2 GLOF toy process pipeline.")
    parser.add_argument("scenario", type=Path, help="Scenario JSON file")
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path("simulation_runs"),
        help="Directory for run artifacts",
    )
    parser.add_argument("--seed", type=int, default=0)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    project_root = Path.cwd().resolve()
    scenario = read_json(args.scenario)
    executor = build_toy_pipeline(project_root)
    result = executor.run(scenario, output_root=args.output_root, seed=args.seed)
    print(
        json.dumps(
            {
                "scenario_id": result.scenario_id,
                "run_id": result.run_id,
                "status": result.status,
                "run_dir": str(result.run_dir),
                "stages": {
                    stage: module_result.status.value
                    for stage, module_result in result.stage_results.items()
                },
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if result.status == "succeeded" else 1
