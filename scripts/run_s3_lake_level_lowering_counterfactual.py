from __future__ import annotations

import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.counterfactual import (  # noqa: E402
    materialize_executed_scenario,
    run_lake_level_lowering_pair,
)
from glof_pipeline.serialization import read_json, write_json  # noqa: E402


def main() -> int:
    baseline = read_json(
        PROJECT_ROOT / "artifacts" / "s1" / "examples" / "scenario_valid_minimal.json"
    )
    counterfactual, baseline_result, counterfactual_result, comparison = (
        run_lake_level_lowering_pair(
            baseline,
            lowering_m=5.0,
            project_root=PROJECT_ROOT,
            output_root=PROJECT_ROOT / "simulation_runs",
            effective_weir_length_m=25.0,
            seed=42,
        )
    )
    baseline_path = (
        PROJECT_ROOT
        / "artifacts"
        / "s3"
        / "scenarios"
        / "PALCACOCHA_TOY_001_BASELINE_EXECUTED.json"
    )
    counterfactual_path = (
        PROJECT_ROOT
        / "artifacts"
        / "s3"
        / "scenarios"
        / "PALCACOCHA_TOY_001_LAKE_LEVEL_MINUS_5M_EXECUTED.json"
    )
    summary_path = (
        PROJECT_ROOT
        / "artifacts"
        / "s3"
        / "counterfactual_lake_lowering_summary_v0.1.json"
    )
    write_json(
        baseline_path,
        materialize_executed_scenario(baseline, baseline_result),
    )
    write_json(
        counterfactual_path,
        materialize_executed_scenario(counterfactual, counterfactual_result),
    )
    write_json(summary_path, comparison)
    print(json.dumps(comparison, ensure_ascii=False, indent=2))
    return 0 if comparison["all_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
