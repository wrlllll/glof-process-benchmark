from __future__ import annotations

import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.sensitivity import (  # noqa: E402
    run_p3_sensitivity,
    write_p3_sensitivity_artifacts,
)


def main() -> int:
    rows, summary = run_p3_sensitivity(
        project_root=PROJECT_ROOT,
        output_root=PROJECT_ROOT / "simulation_runs" / "p3_sensitivity_v0.1",
    )
    csv_path, json_path = write_p3_sensitivity_artifacts(
        rows=rows,
        summary=summary,
        artifact_dir=PROJECT_ROOT / "artifacts" / "s3",
    )
    print(
        json.dumps(
            {
                "run_count": len(rows),
                "checks": summary["checks"],
                "envelope": summary["envelope"],
                "csv": str(csv_path),
                "summary": str(json_path),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if all(summary["checks"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())

