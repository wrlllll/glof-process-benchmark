from __future__ import annotations

import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.executor import (  # noqa: E402
    build_hybrid_p1_p2_p3_p4_pipeline,
)
from glof_pipeline.serialization import read_json  # noqa: E402


def main() -> int:
    scenario = read_json(
        PROJECT_ROOT / "artifacts" / "s1" / "examples" / "scenario_valid_minimal.json"
    )
    pipeline = build_hybrid_p1_p2_p3_p4_pipeline(
        project_root=PROJECT_ROOT,
        effective_weir_length_m=25.0,
    )
    result = pipeline.run(
        scenario,
        output_root=PROJECT_ROOT / "simulation_runs",
        seed=42,
    )
    p1 = result.stage_results["P1"]
    p2 = result.stage_results["P2"]
    p3 = result.stage_results["P3"]
    p4 = result.stage_results["P4"]
    print(
        json.dumps(
            {
                "status": result.status,
                "run_dir": str(result.run_dir),
                "pipeline_semantics": result.manifest["label_semantics"],
                "P1_near_field": {
                    "maximum_wave_height_m": p1.outputs.get("initial_wave_height_m"),
                },
                "P2_dam_front": {
                    "wave_height_m": p2.outputs.get("dam_front_wave_height_m"),
                    "arrival_time_s": p2.outputs.get("dam_front_arrival_time_s"),
                },
                "P3_overtopping": {
                    "state": p3.outputs.get("overtopping_state"),
                    "peak_discharge_m3_s": p3.outputs.get(
                        "overtopping_peak_discharge_m3_s"
                    ),
                    "volume_m3": p3.outputs.get("overtopping_volume_m3"),
                    "duration_s": p3.outputs.get("overtopping_duration_s"),
                },
                "P4_erosion_screen": {
                    "module_id": p4.module_id,
                    "status": p4.status.value,
                    "erosion_state": p4.outputs.get("erosion_state"),
                    "erosion_depth_interval_m": p4.outputs.get(
                        "erosion_depth_interval_m"
                    ),
                    "maximum_bed_shear_stress_interval_pa": p4.outputs.get(
                        "maximum_bed_shear_stress_interval_pa"
                    ),
                    "critical_shear_stress_pa": p4.outputs.get(
                        "critical_shear_stress_pa"
                    ),
                    "failure_threshold_status": p4.outputs.get(
                        "failure_threshold_status"
                    ),
                    "breach_formed": p4.outputs.get("breach_formed"),
                    "probability_estimated": p4.uncertainty.get(
                        "probability_estimated"
                    ),
                },
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if result.status == "succeeded" else 1


if __name__ == "__main__":
    raise SystemExit(main())
