from __future__ import annotations

import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.executor import build_hybrid_p1_p2_p3_pipeline  # noqa: E402
from glof_pipeline.serialization import read_json  # noqa: E402


def main() -> int:
    scenario = read_json(
        PROJECT_ROOT / "artifacts" / "s1" / "examples" / "scenario_valid_minimal.json"
    )
    pipeline = build_hybrid_p1_p2_p3_pipeline(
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
    print(
        json.dumps(
            {
                "status": result.status,
                "run_dir": str(result.run_dir),
                "pipeline_semantics": result.manifest["label_semantics"],
                "P1_near_field": {
                    "maximum_wave_height_m": p1.outputs.get("initial_wave_height_m"),
                    "maximum_wave_amplitude_m": p1.outputs.get(
                        "initial_wave_amplitude_m"
                    ),
                    "maximum_wave_location_m": p1.outputs.get(
                        "maximum_wave_location_from_impact_m"
                    ),
                },
                "P2_dam_front": {
                    "module_id": p2.module_id,
                    "status": p2.status.value,
                    "distance_m": p2.outputs.get("impact_to_dam_distance_m"),
                    "direction_deg": p2.outputs.get("wave_propagation_angle_deg"),
                    "wave_height_m": p2.outputs.get("dam_front_wave_height_m"),
                    "maximum_level_increment_m": p2.outputs.get(
                        "dam_front_max_level_increment_m"
                    ),
                    "period_s": p2.outputs.get("dam_front_wave_period_s"),
                    "arrival_time_s": p2.outputs.get("dam_front_arrival_time_s"),
                    "applicability": p2.applicability.get("status"),
                    "waveform_closure": p2.outputs.get("waveform_closure"),
                },
                "P3_overtopping": {
                    "status": p3.status.value,
                    "state": p3.outputs.get("overtopping_state"),
                    "peak_discharge_m3_s": p3.outputs.get(
                        "overtopping_peak_discharge_m3_s"
                    ),
                    "volume_m3": p3.outputs.get("overtopping_volume_m3"),
                    "duration_s": p3.outputs.get("overtopping_duration_s"),
                },
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if result.status == "succeeded" else 1


if __name__ == "__main__":
    raise SystemExit(main())
