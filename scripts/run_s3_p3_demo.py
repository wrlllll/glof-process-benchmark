from __future__ import annotations

import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.executor import build_hybrid_p3_pipeline  # noqa: E402
from glof_pipeline.serialization import read_json  # noqa: E402


def main() -> int:
    scenario_path = (
        PROJECT_ROOT / "artifacts" / "s1" / "examples" / "scenario_valid_minimal.json"
    )
    scenario = read_json(scenario_path)
    pipeline = build_hybrid_p3_pipeline(
        project_root=PROJECT_ROOT,
        effective_weir_length_m=25.0,
        weir_coefficient_si=1.45,
        include_velocity_head=True,
    )
    result = pipeline.run(
        scenario,
        output_root=PROJECT_ROOT / "simulation_runs",
        seed=31,
    )
    p3 = result.stage_results["P3"]
    print(
        json.dumps(
            {
                "status": result.status,
                "run_dir": str(result.run_dir),
                "pipeline_semantics": result.manifest["label_semantics"],
                "P3": {
                    "module_id": p3.module_id,
                    "state": p3.outputs.get("overtopping_state"),
                    "peak_discharge_m3_s": p3.outputs.get(
                        "overtopping_peak_discharge_m3_s"
                    ),
                    "volume_m3": p3.outputs.get("overtopping_volume_m3"),
                    "duration_s": p3.outputs.get("overtopping_duration_s"),
                    "applicability": p3.applicability.get("status"),
                },
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if result.status == "succeeded" else 1


if __name__ == "__main__":
    raise SystemExit(main())

