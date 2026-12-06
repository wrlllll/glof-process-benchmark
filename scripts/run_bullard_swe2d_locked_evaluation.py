from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any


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


FROZEN_SOLVER_COMMIT = "a16afe68758a29186d4ea4d82669d1b4bedcded5"
RAW_DIR = REPO_ROOT / "data" / "raw" / "validation" / "bullard_2019"
SUITE_PATH = (
    REPO_ROOT / "artifacts" / "validation" / "p2_stage_evaluation_cases_v0.1.json"
)
RADIAL_PATH = (
    REPO_ROOT / "artifacts" / "validation" / "p2_bullard_2019_results_v0.1.json"
)
OUTPUT_PATH = (
    REPO_ROOT / "artifacts" / "solver" / "bullard_swe2d_locked_all41_v0.2.json"
)


def _amplitude_metrics(predictions: list[dict[str, Any]]) -> dict[str, float]:
    return regression_metrics(
        [float(item["observed_amplitude_m"]) for item in predictions],
        [float(item["predicted_amplitude_m"]) for item in predictions],
    )


def _compact_run(run: dict[str, Any]) -> dict[str, Any]:
    return {
        key: value
        for key, value in run.items()
        if key not in {"trace", "metrics", "timing_metrics"}
    }


def main() -> int:
    suite = json.loads(SUITE_PATH.read_text(encoding="utf-8"))
    radial = json.loads(RADIAL_PATH.read_text(encoding="utf-8"))
    cases_by_file: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for case in suite["cases"]:
        cases_by_file[case["provenance"]["source_filename"]].append(case)

    runs = []
    for filename in sorted(cases_by_file):
        run = evaluate_bullard_solver_run(
            raw_path=RAW_DIR / filename,
            cases=cases_by_file[filename],
            dx_m=0.10,
            spatial_order=2,
        )
        runs.append(_compact_run(run))

    predictions = [item for run in runs for item in run["predictions"]]
    radial_predictions = radial["predictions"]
    case_ids = {item["case_id"] for item in predictions}
    radial_case_ids = {item["case_id"] for item in radial_predictions}
    probes = sorted({item["target_probe"] for item in predictions})
    depths = sorted({float(run["still_water_depth_m"]) for run in runs})
    amplitude = _amplitude_metrics(predictions)
    radial_amplitude = _amplitude_metrics(radial_predictions)
    checks = {
        "all_41_runs_executed": len(runs) == 41,
        "all_246_targets_scored": len(predictions) == 246,
        "case_ids_unique": len(case_ids) == len(predictions),
        "case_set_matches_r024_radial_baseline": case_ids == radial_case_ids,
        "all_runs_depth_positive": all(
            run["numerical_checks"]["depth_positive"] for run in runs
        ),
        "all_runs_cfl_within_target": all(
            run["numerical_checks"]["cfl_within_target"] for run in runs
        ),
        "no_parameter_fitting_performed": all(
            not run["claim_boundary"]["parameter_fitting_performed"] for run in runs
        ),
        "solver_configuration_identical_across_runs": all(
            run["solver_id"] == runs[0]["solver_id"]
            and run["grid"]["dx_m"] == 0.10
            and run["grid"]["spatial_order"] == 2
            for run in runs
        ),
    }
    report = {
        "schema_version": "0.2",
        "report_id": "BULLARD_SWE2D_LOCKED_ALL41_KNOWN_DATASET_EVALUATION_V0_2",
        "evaluation_semantics": (
            "frozen_model_full_known_dataset_evaluation_not_fully_independent_external_validation"
        ),
        "freeze": {
            "solver_commit": FROZEN_SOLVER_COMMIT,
            "solver_id": runs[0]["solver_id"],
            "spatial_order": 2,
            "dx_m": 0.10,
            "cfl_target": 0.35,
            "boundary_velocity_closure": (
                "u=2*(sqrt(g*h)-sqrt(g*h0)); v=0; no fitted coefficient"
            ),
            "modification_after_freeze": False,
        },
        "coverage": {
            "run_count": len(runs),
            "target_count": len(predictions),
            "target_probes": probes,
            "water_depths_m": depths,
            "source_file_count": len(cases_by_file),
            "selection": "all available R024 Bullard runs and all P2-P7 targets",
        },
        "metrics": {
            "swe2d_all_targets": amplitude,
            "swe2d_by_target_probe": {
                probe: _amplitude_metrics(
                    [item for item in predictions if item["target_probe"] == probe]
                )
                for probe in probes
            },
            "swe2d_by_water_depth_m": {
                f"{depth:.2f}": _amplitude_metrics(
                    [
                        item
                        for run in runs
                        if float(run["still_water_depth_m"]) == depth
                        for item in run["predictions"]
                    ]
                )
                for depth in depths
            },
            "radial_v0_1_all_same_targets": radial_amplitude,
            "mape_reduction_vs_radial": radial_amplitude["mape"] - amplitude["mape"],
            "mae_reduction_m_vs_radial": (
                radial_amplitude["mae_m"] - amplitude["mae_m"]
            ),
        },
        "timing_metrics": {
            "swe2d_all_targets": timing_error_metrics(predictions),
            "swe2d_by_target_probe": {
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
            "all_available_bullard_runs_included": True,
            "post_freeze_execution": True,
            "per_run_parameter_tuning": False,
            "physical_experiment_data_used": True,
            "fully_independent_external_validation": False,
            "reason_not_fully_independent": (
                "R024 aggregate Bullard decay errors informed solver architecture and the H45/V03 run informed grid choice"
            ),
            "natural_lake_validation": False,
            "next_required_evidence": (
                "a propagation dataset not consulted during architecture or grid selection"
            ),
        },
    }
    write_json(OUTPUT_PATH, report)
    print(
        json.dumps(
            {
                "output": str(OUTPUT_PATH.relative_to(REPO_ROOT)),
                "all_quality_checks_passed": report["all_quality_checks_passed"],
                "coverage": report["coverage"],
                "swe2d": amplitude,
                "radial": radial_amplitude,
                "timing": report["timing_metrics"]["swe2d_all_targets"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if report["all_quality_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
