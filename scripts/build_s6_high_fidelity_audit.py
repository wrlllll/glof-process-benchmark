from __future__ import annotations

import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.high_fidelity_audit import (  # noqa: E402
    export_high_fidelity_audit_package,
)
from glof_pipeline.serialization import read_json  # noqa: E402


def main() -> int:
    result = export_high_fidelity_audit_package(
        read_json(
            PROJECT_ROOT
            / "artifacts"
            / "s1"
            / "examples"
            / "scenario_valid_minimal.json"
        ),
        read_json(
            PROJECT_ROOT
            / "artifacts"
            / "s5"
            / "critical_lowering_results_v0.1.json"
        ),
        project_root=PROJECT_ROOT,
        output_root=PROJECT_ROOT / "artifacts" / "s6",
        run_output_root=PROJECT_ROOT / "simulation_runs",
    )
    quality = result["quality_report"]
    summary = {
        "audit_id": result["manifest"]["audit_id"],
        "case_count": quality["case_count"],
        "mandatory_case_count": quality["mandatory_case_count"],
        "extended_case_count": quality["extended_case_count"],
        "external_solver_ready_case_count": quality[
            "external_solver_ready_case_count"
        ],
        "external_result_count": quality["external_result_count"],
        "all_package_checks_passed": quality["all_package_checks_passed"],
        "r020_status": quality["r020_status"],
        "blocker_counts": quality["blocker_counts"],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if quality["all_package_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
