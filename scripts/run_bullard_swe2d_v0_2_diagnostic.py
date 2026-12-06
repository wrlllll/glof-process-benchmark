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
RADIAL_PATH = (
    REPO_ROOT / "artifacts" / "validation" / "p2_bullard_2019_results_v0.1.json"
)
FIRST_ORDER_PATH = (
    REPO_ROOT / "artifacts" / "solver" / "bullard_swe2d_diagnostic_v0.1.json"
)
OUTPUT_PATH = (
    REPO_ROOT
    / "artifacts"
    / "solver"
    / "bullard_swe2d_second_order_diagnostic_v0.2.json"
)
FROZEN_DEVELOPMENT_RUNS = (
    "WOW_h15_01m3.tab",
    "WOW_h30_02m3.tab",
    "WOW_h45_03m3.tab",
    "WOW_h60_04m3.tab",
)


def _metrics(predictions: list[dict[str, object]]) -> dict[str, float]:
    return regression_metrics(
        [float(item["observed_amplitude_m"]) for item in predictions],
        [float(item["predicted_amplitude_m"]) for item in predictions],
    )


def main() -> int:
    suite = json.loads(SUITE_PATH.read_text(encoding="utf-8"))
    radial = json.loads(RADIAL_PATH.read_text(encoding="utf-8"))
    first_order = json.loads(FIRST_ORDER_PATH.read_text(encoding="utf-8"))
    cases_by_file: dict[str, list[dict[str, object]]] = {}
    for case in suite["cases"]:
        filename = case["provenance"]["source_filename"]
        cases_by_file.setdefault(filename, []).append(case)

    runs = [
        evaluate_bullard_solver_run(
            raw_path=RAW_DIR / filename,
            cases=cases_by_file[filename],
            dx_m=0.10,
            spatial_order=2,
        )
        for filename in FROZEN_DEVELOPMENT_RUNS
    ]
    predictions = [item for run in runs for item in run["predictions"]]
    case_ids = {item["case_id"] for item in predictions}
    radial_predictions = [
        item for item in radial["predictions"] if item["case_id"] in case_ids
    ]
    first_order_predictions = [
        item
        for run in first_order["runs"]
        for item in run["predictions"]
        if item["case_id"] in case_ids
    ]
    if not (
        len(predictions) == len(radial_predictions) == len(first_order_predictions) == 24
    ):
        raise RuntimeError("Comparator case sets do not match the 24-case frozen slice.")

    probes = sorted({item["target_probe"] for item in predictions})
    second_order_metrics = _metrics(predictions)
    first_order_metrics = _metrics(first_order_predictions)
    radial_metrics = _metrics(radial_predictions)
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
        "comparator_case_sets_identical": len(predictions)
        == len(radial_predictions)
        == len(first_order_predictions),
        "second_order_mape_below_first_order_on_development_slice": (
            second_order_metrics["mape"] < first_order_metrics["mape"]
        ),
    }
    report = {
        "schema_version": "0.2",
        "report_id": "BULLARD_SWE2D_SECOND_ORDER_POSTHOC_DIAGNOSTIC_V0_2",
        "evaluation_semantics": (
            "post_hoc_solver_development_diagnostic_not_independent_validation"
        ),
        "selection": {
            "frozen_runs": list(FROZEN_DEVELOPMENT_RUNS),
            "run_count": len(runs),
            "target_case_count": len(predictions),
            "grid_selection": (
                "dx=0.10 m chosen after H45/V03 development convergence study"
            ),
            "leakage_status": (
                "development-only; neither grid nor architecture may be assessed as independent on this slice"
            ),
        },
        "solver": {
            "id": runs[0]["solver_id"],
            "spatial_order": 2,
            "time_integrator": "SSP-RK2",
            "limiter": "component-wise minmod",
            "interface_flux": "Rusanov",
            "dx_m": 0.10,
            "boundary_condition": (
                "measured P1 elevation plus coefficient-free nonlinear simple-wave velocity closure"
            ),
            "fitted_parameters": [],
        },
        "metrics": {
            "second_order_all_targets": second_order_metrics,
            "second_order_by_target_probe": {
                probe: _metrics(
                    [item for item in predictions if item["target_probe"] == probe]
                )
                for probe in probes
            },
            "first_order_dx_0_20_same_cases": first_order_metrics,
            "radial_v0_1_same_cases": radial_metrics,
            "development_slice_mape_reduction_vs_first_order": (
                first_order_metrics["mape"] - second_order_metrics["mape"]
            ),
            "development_slice_mape_reduction_vs_radial": (
                radial_metrics["mape"] - second_order_metrics["mape"]
            ),
        },
        "timing_metrics": {
            "second_order_all_targets": timing_error_metrics(predictions),
            "second_order_by_target_probe": {
                probe: timing_error_metrics(
                    [item for item in predictions if item["target_probe"] == probe]
                )
                for probe in probes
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
            "parameter_calibration_claim": False,
            "future_requirement": (
                "freeze unseen cases or an independent dataset before any further model choice"
            ),
        },
    }
    write_json(OUTPUT_PATH, report)
    print(
        json.dumps(
            {
                "output": str(OUTPUT_PATH.relative_to(REPO_ROOT)),
                "all_quality_checks_passed": report["all_quality_checks_passed"],
                "second_order": second_order_metrics,
                "first_order": first_order_metrics,
                "radial": radial_metrics,
                "step_counts": {
                    run["source_filename"]: run["time"]["step_count"]
                    for run in runs
                },
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if report["all_quality_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
