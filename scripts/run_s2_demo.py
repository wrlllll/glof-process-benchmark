from __future__ import annotations

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.cli import main  # noqa: E402


if __name__ == "__main__":
    default_scenario = PROJECT_ROOT / "artifacts" / "s1" / "examples" / "scenario_valid_minimal.json"
    if len(sys.argv) == 1:
        sys.argv.extend(
            [
                str(default_scenario),
                "--output-root",
                str(PROJECT_ROOT / "simulation_runs"),
            ]
        )
    raise SystemExit(main())
