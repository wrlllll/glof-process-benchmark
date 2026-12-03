from __future__ import annotations

import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.tsho_evidence import export_tsho_evidence  # noqa: E402


def main() -> int:
    result = export_tsho_evidence(
        PROJECT_ROOT / "artifacts" / "s7",
        PROJECT_ROOT / "artifacts" / "s1" / "process_variables_v0.1.csv",
    )
    quality = result["quality_report"]
    summary = {
        "evidence_package_id": quality["evidence_package_id"],
        "record_count": quality["record_count"],
        "target_variable_count": quality["target_variable_count"],
        "evidence_status_counts": quality["evidence_status_counts"],
        "gap_variable_ids": quality["gap_variable_ids"],
        "all_structural_and_semantic_checks_passed": quality[
            "all_structural_and_semantic_checks_passed"
        ],
        "ready_for_current_site_simulation": quality[
            "ready_for_current_site_simulation"
        ],
        "readiness_decision": quality["readiness_decision"],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if quality["all_structural_and_semantic_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
