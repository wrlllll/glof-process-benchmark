from __future__ import annotations

import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.benchmarking import export_benchmark  # noqa: E402
from glof_pipeline.serialization import read_json  # noqa: E402


def main() -> int:
    catalog = read_json(
        PROJECT_ROOT / "artifacts" / "s5" / "scenario_catalog_v0.1.json"
    )
    result = export_benchmark(
        catalog,
        output_root=PROJECT_ROOT / "benchmark" / "v0.1",
    )
    summary = {
        "benchmark_id": result["manifest"]["benchmark_id"],
        "task_count": len(result["task_definitions"]["tasks"]),
        "total_task_samples": result["quality_report"]["total_task_samples"],
        "asset_count": result["manifest"]["asset_count"],
        "all_quality_checks_passed": result["quality_report"][
            "all_checks_passed"
        ],
        "test_metrics": {
            task_id: task["baselines"].get("test", {})
            for task_id, task in result["baseline_results"]["tasks"].items()
        },
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["all_quality_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
