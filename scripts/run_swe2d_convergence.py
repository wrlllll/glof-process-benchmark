from __future__ import annotations

import json
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.serialization import write_json  # noqa: E402
from glof_pipeline.solver_evaluation import evaluate_bullard_solver_run  # noqa: E402


CASE_FILENAME = "WOW_h45_03m3.tab"
SUITE_PATH = (
    REPO_ROOT / "artifacts" / "validation" / "p2_stage_evaluation_cases_v0.1.json"
)
RAW_PATH = REPO_ROOT / "data" / "raw" / "validation" / "bullard_2019" / CASE_FILENAME
OUTPUT_PATH = REPO_ROOT / "artifacts" / "solver" / "swe2d_convergence_v0.2.json"
CONFIGURATIONS = (
    (1, 0.40),
    (1, 0.20),
    (1, 0.10),
    (1, 0.05),
    (1, 0.025),
    (1, 0.0125),
    (2, 0.40),
    (2, 0.20),
    (2, 0.10),
    (2, 0.05),
)


def main() -> int:
    suite = json.loads(SUITE_PATH.read_text(encoding="utf-8"))
    cases = [
        case
        for case in suite["cases"]
        if case["provenance"]["source_filename"] == CASE_FILENAME
    ]
    records = []
    for spatial_order, dx_m in CONFIGURATIONS:
        run = evaluate_bullard_solver_run(
            raw_path=RAW_PATH,
            cases=cases,
            dx_m=dx_m,
            spatial_order=spatial_order,
        )
        records.append(
            {
                "spatial_order": spatial_order,
                "dx_m": dx_m,
                "solver_id": run["solver_id"],
                "step_count": run["time"]["step_count"],
                "metrics": run["metrics"],
                "numerical_checks": run["numerical_checks"],
                "predictions": run["predictions"],
            }
        )
    checks = {
        "all_depths_positive": all(
            record["numerical_checks"]["depth_positive"] for record in records
        ),
        "all_cfl_values_within_target": all(
            record["numerical_checks"]["cfl_within_target"] for record in records
        ),
        "first_order_mape_decreases_with_refinement": all(
            first["metrics"]["mape"] > second["metrics"]["mape"]
            for first, second in zip(records[:6], records[1:6])
        ),
        "second_order_mape_decreases_with_refinement": all(
            first["metrics"]["mape"] > second["metrics"]["mape"]
            for first, second in zip(records[6:], records[7:])
        ),
        "second_order_dx_0_1_better_than_first_order_dx_0_1": (
            records[8]["metrics"]["mape"] < records[2]["metrics"]["mape"]
        ),
    }
    report = {
        "schema_version": "0.2",
        "report_id": "SWE2D_H45_V03_DEVELOPMENT_CONVERGENCE_V0_2",
        "semantics": "single_run_development_convergence_not_external_validation",
        "source_filename": CASE_FILENAME,
        "target_count": len(cases),
        "records": records,
        "quality_checks": checks,
        "all_quality_checks_passed": all(checks.values()),
        "interpretation_rule": (
            "refinement trend diagnoses numerical diffusion; the nonzero fine-grid residual remains a model/boundary discrepancy"
        ),
        "claim_boundary": {
            "independent_validation": False,
            "grid_convergence_diagnostic": True,
            "asymptotic_order_estimated": False,
        },
    }
    write_json(OUTPUT_PATH, report)
    print(
        json.dumps(
            {
                "output": str(OUTPUT_PATH.relative_to(REPO_ROOT)),
                "all_quality_checks_passed": report["all_quality_checks_passed"],
                "records": [
                    {
                        "order": record["spatial_order"],
                        "dx_m": record["dx_m"],
                        "mape": record["metrics"]["mape"],
                    }
                    for record in records
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if report["all_quality_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
