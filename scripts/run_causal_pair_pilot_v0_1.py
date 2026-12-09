from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.benchmark_causal_pairs import (  # noqa: E402
    assess_pair_geometry,
    assess_pde_smoke,
    default_causal_pair_specs,
    simulate_causal_pair_scenario,
)
from glof_pipeline.serialization import write_json  # noqa: E402


OUTPUT_PATH = (
    REPO_ROOT
    / "artifacts"
    / "benchmark"
    / "causal_pair_pde_smoke_v0.1.json"
)


def _git_metadata() -> dict[str, object]:
    revision = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    status = subprocess.run(
        ["git", "status", "--short"],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.splitlines()
    return {
        "revision": revision,
        "working_tree_dirty": bool(status),
        "status_entry_count": len(status),
    }


def main() -> int:
    specs = default_causal_pair_specs()
    geometry = assess_pair_geometry(specs)
    results = []
    for index, spec in enumerate(specs, start=1):
        print(f"[{index}/{len(specs)}] {spec.scenario_id} {spec.terrain_variant_id}")
        results.append(simulate_causal_pair_scenario(spec))
    report = assess_pde_smoke(results)
    report["geometry"] = geometry
    report["git"] = _git_metadata()
    write_json(OUTPUT_PATH, report)
    print(json.dumps(
        {
            "output": str(OUTPUT_PATH.relative_to(REPO_ROOT)),
            "smoke_gate_pass": report["smoke_gate_pass"],
            "meaningful_pair_fraction": report["meaningful_pair_fraction"],
            "blocking_requirements": report["blocking_requirements"],
        },
        ensure_ascii=False,
        indent=2,
    ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
