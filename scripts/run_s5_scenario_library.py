from __future__ import annotations

import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.scenario_library import export_scenario_library  # noqa: E402
from glof_pipeline.serialization import read_json  # noqa: E402


def main() -> int:
    baseline = read_json(
        PROJECT_ROOT / "artifacts" / "s1" / "examples" / "scenario_valid_minimal.json"
    )
    result = export_scenario_library(
        baseline,
        project_root=PROJECT_ROOT,
        output_root=PROJECT_ROOT / "simulation_runs",
        artifact_root=PROJECT_ROOT / "artifacts" / "s5",
    )
    summary = {
        "scenario_count": len(result["catalog"]["rows"]),
        "quality_metrics": result["quality_report"]["metrics"],
        "all_checks_passed": result["quality_report"]["all_checks_passed"],
        "critical_thresholds_m": {
            str(item["effective_entry_volume_scale"]): item.get(
                "threshold_estimate_m"
            )
            for item in result["critical_results"]
        },
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["all_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
