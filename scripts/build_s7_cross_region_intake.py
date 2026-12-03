from __future__ import annotations

import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.cross_region import export_cross_region_intake  # noqa: E402


def main() -> int:
    result = export_cross_region_intake(PROJECT_ROOT / "artifacts" / "s7")
    readiness = result["readiness_report"]
    summary = {
        "selected_candidate": result["candidate_comparison"][
            "selected_candidate_id"
        ],
        "candidate_scores": {
            item["candidate_id"]: item["weighted_score"]
            for item in result["candidate_comparison"]["candidates"]
        },
        "ready_requirement_count": readiness["ready_requirement_count"],
        "applicable_requirement_count": readiness[
            "applicable_requirement_count"
        ],
        "readiness_rate": readiness["readiness_rate"],
        "blocking_or_partial_fields": readiness["blocking_or_partial_fields"],
        "all_intake_checks_passed": readiness["all_intake_checks_passed"],
        "r021_status": readiness["r021_status"],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if readiness["all_intake_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
