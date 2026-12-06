from __future__ import annotations

import json
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.serialization import write_json  # noqa: E402
from glof_pipeline.solver_evaluation import (  # noqa: E402
    evaluate_bullard_solver_run,
    regression_metrics,
    timing_error_metrics,
)


RAW_DIR = REPO_ROOT / "data" / "raw" / "validation" / "bullard_2019"
SUITE_PATH = (
    REPO_ROOT / "artifacts" / "validation" / "p2_stage_evaluation_cases_v0.1.json"
)
RADIAL_RESULTS_PATH = (
    REPO_ROOT / "artifacts" / "validation" / "p2_bullard_2019_results_v0.1.json"
)
OUTPUT_PATH = (
    REPO_ROOT / "artifacts" / "solver" / "bullard_swe2d_diagnostic_v0.1.json"
)

# Declared before inspecting any SWE output. These runs span the available
# depth-volume matrix without parameter fitting. They are a development slice,
# not a fresh external test, because the full Bullard suite already motivated
# the solver architecture.
FROZEN_DEVELOPMENT_RUNS = (
    "WOW_h15_01m3.tab",
    "WOW_h30_02m3.tab",
    "WOW_h45_03m3.tab",
    "WOW_h60_04m3.tab",
)


def _metrics_for_predictions(
    predictions: list[dict[str, object]],
) -> dict[str, float]:
    return regression_metrics(
        [float(item["observed_amplitude_m"]) for item in predictions],
        [float(item["predicted_amplitude_m"]) for item in predictions],
    )


def main() -> int:
    suite = json.loads(SUITE_PATH.read_text(encoding="utf-8"))
    radial = json.loads(RADIAL_RESULTS_PATH.read_text(encoding="utf-8"))
    cases_by_file: dict[str, list[dict[str, object]]] = {}
    for case in suite["cases"]:
        filename = case["provenance"]["source_filename"]
        cases_by_file.setdefault(filename, []).append(case)

    runs = []
    for filename in FROZEN_DEVELOPMENT_RUNS:
        run = evaluate_bullard_solver_run(
            raw_path=RAW_DIR / filename,
            cases=cases_by_file[filename],
        )
        runs.append(run)

    solver_predictions = [
        prediction for run in runs for prediction in run["predictions"]
    ]
    selected_case_ids = {item["case_id"] for item in solver_predictions}
    radial_predictions = [
        item for item in radial["predictions"] if item["case_id"] in selected_case_ids
    ]
    if len(radial_predictions) != len(solver_predictions):
        raise RuntimeError("Radial and SWE2D diagnostic case sets do not match.")

    target_probes = sorted({item["target_probe"] for item in solver_predictions})
    by_probe = {
        probe: _metrics_for_predictions(
            [item for item in solver_predictions if item["target_probe"] == probe]
        )
        for probe in target_probes
    }
    radial_by_probe = {
        probe: _metrics_for_predictions(
            [item for item in radial_predictions if item["target_probe"] == probe]
        )
        for probe in target_probes
    }
    checks = {
        "all_runs_depth_positive": all(
            run["numerical_checks"]["depth_positive"] for run in runs
        ),
        "all_runs_cfl_within_target": all(
            run["numerical_checks"]["cfl_within_target"] for run in runs
        ),
        "all_six_targets_scored_per_run": all(
            len(run["predictions"]) == 6 for run in runs
        ),
        "no_parameter_fitting_performed": all(
            not run["claim_boundary"]["parameter_fitting_performed"] for run in runs
        ),
        "case_sets_match_radial_baseline": len(radial_predictions)
        == len(solver_predictions),
    }
    report = {
        "schema_version": "0.1",
        "report_id": "BULLARD_SWE2D_POSTHOC_DEVELOPMENT_DIAGNOSTIC_V0_1",
        "evaluation_semantics": (
            "post_hoc_solver_development_diagnostic_not_independent_validation"
        ),
        "selection": {
            "rule": (
                "four predeclared runs spanning low-to-high water depth and source volume"
            ),
            "frozen_runs": list(FROZEN_DEVELOPMENT_RUNS),
            "run_count": len(runs),
            "target_case_count": len(solver_predictions),
            "selection_timing": "declared in source before first SWE2D diagnostic execution",
        },
        "solver": {
            "id": runs[0]["solver_id"],
            "boundary_condition": (
                "measured P1 elevation plus coefficient-free nonlinear simple-wave velocity closure"
            ),
            "fitted_parameters": [],
        },
        "metrics": {
            "swe2d_all_targets": _metrics_for_predictions(solver_predictions),
            "swe2d_by_target_probe": by_probe,
            "radial_v0_1_same_cases": _metrics_for_predictions(radial_predictions),
            "radial_v0_1_by_target_probe": radial_by_probe,
        },
        "timing_metrics": {
            "swe2d_all_targets": timing_error_metrics(solver_predictions),
            "swe2d_by_target_probe": {
                probe: timing_error_metrics(
                    [
                        item
                        for item in solver_predictions
                        if item["target_probe"] == probe
                    ]
                )
                for probe in target_probes
            },
        },
        "quality_checks": checks,
        "all_quality_checks_passed": all(checks.values()),
        "runs": runs,
        "claim_boundary": {
            "software_verification": True,
            "physical_data_diagnostic": True,
            "independent_physical_validation": False,
            "generalization_claim": False,
            "model_selection_claim": False,
            "reason_not_independent": (
                "aggregate Bullard P2 failure was already inspected and motivated solver development"
            ),
            "future_requirement": (
                "freeze an independent dataset or hidden run split before calibration and solver selection"
            ),
        },
    }
    write_json(OUTPUT_PATH, report)
    summary = {
        "output": str(OUTPUT_PATH.relative_to(REPO_ROOT)),
        "all_quality_checks_passed": report["all_quality_checks_passed"],
        "swe2d": report["metrics"]["swe2d_all_targets"],
        "radial_same_cases": report["metrics"]["radial_v0_1_same_cases"],
        "step_counts": {
            run["source_filename"]: run["time"]["step_count"] for run in runs
        },
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if report["all_quality_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
