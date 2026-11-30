from __future__ import annotations

import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.executor import build_hybrid_p1_p3_pipeline  # noqa: E402
from glof_pipeline.serialization import read_json  # noqa: E402


def main() -> int:
    scenario = read_json(
        PROJECT_ROOT / "artifacts" / "s1" / "examples" / "scenario_valid_minimal.json"
    )
    pipeline = build_hybrid_p1_p3_pipeline(
        project_root=PROJECT_ROOT,
        effective_weir_length_m=25.0,
    )
    result = pipeline.run(
        scenario,
        output_root=PROJECT_ROOT / "simulation_runs",
        seed=41,
    )
    p1 = result.stage_results["P1"]
    p3 = result.stage_results["P3"]
    print(
        json.dumps(
            {
                "status": result.status,
                "run_dir": str(result.run_dir),
                "pipeline_semantics": result.manifest["label_semantics"],
                "P1": {
                    "module_id": p1.module_id,
                    "status": p1.status.value,
                    "impulse_product_parameter": p1.outputs.get(
                        "impulse_product_parameter"
                    ),
                    "maximum_wave_height_m": p1.outputs.get("initial_wave_height_m"),
                    "maximum_wave_amplitude_m": p1.outputs.get(
                        "initial_wave_amplitude_m"
                    ),
                    "maximum_wave_period_s": p1.outputs.get("initial_wave_period_s"),
                    "applicability": p1.applicability.get("status"),
                },
                "P3": {
                    "module_id": p3.module_id,
                    "status": p3.status.value,
                    "state": p3.outputs.get("overtopping_state"),
                    "peak_discharge_m3_s": p3.outputs.get(
                        "overtopping_peak_discharge_m3_s"
                    ),
                    "volume_m3": p3.outputs.get("overtopping_volume_m3"),
                },
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if result.status == "succeeded" else 1


if __name__ == "__main__":
    raise SystemExit(main())

