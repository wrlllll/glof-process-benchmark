from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.tsho_reference import export_tsho_reference_metrics  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Extract shared P3 metrics from the open Tsho Rolpa reference CSV."
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=(
            PROJECT_ROOT
            / "data"
            / "raw"
            / "tsho_rolpa"
            / "reference_outputs"
            / "Breach_flow_under_different_GLOF_scenarios.csv"
        ),
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.source.exists():
        raise SystemExit(
            "Tsho Rolpa source CSV is missing. Run "
            "'python scripts/download_tsho_rolpa_open_data.py' first."
        )
    result = export_tsho_reference_metrics(
        args.source,
        output_root=PROJECT_ROOT / "artifacts" / "s7",
    )
    quality = result["quality_report"]
    summary = {
        "scenario_count": quality["scenario_count"],
        "peak_discharge_range_m3_s": quality["peak_discharge_range_m3_s"],
        "maximum_breach_flow_depth_range_m": quality[
            "maximum_breach_flow_depth_range_m"
        ],
        "integrated_volume_range_m3": quality["integrated_volume_range_m3"],
        "all_checks_passed": quality["all_checks_passed"],
        "mapping_status": quality["mapping_status"],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if quality["all_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
