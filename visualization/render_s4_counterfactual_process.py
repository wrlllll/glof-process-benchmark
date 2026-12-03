from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.serialization import read_json  # noqa: E402
from glof_pipeline.visualization import export_visualization_bundle  # noqa: E402


DEFAULT_BASELINE = (
    PROJECT_ROOT
    / "artifacts"
    / "s3"
    / "scenarios"
    / "PALCACOCHA_TOY_001_BASELINE_EXECUTED.json"
)
DEFAULT_COUNTERFACTUAL = (
    PROJECT_ROOT
    / "artifacts"
    / "s3"
    / "scenarios"
    / "PALCACOCHA_TOY_001_LAKE_LEVEL_MINUS_5M_EXECUTED.json"
)
DEFAULT_MANIFEST = (
    PROJECT_ROOT
    / "visualization"
    / "outputs"
    / "s4_counterfactual_frame_manifest_v0.1.json"
)
DEFAULT_PNG = (
    PROJECT_ROOT
    / "visualization"
    / "outputs"
    / "s4_counterfactual_process_overview_v0.1.png"
)
DEFAULT_HTML = (
    PROJECT_ROOT
    / "visualization"
    / "outputs"
    / "s4_counterfactual_process_viewer_v0.1.html"
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Render the R014-R016 synchronized counterfactual viewer."
    )
    parser.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE)
    parser.add_argument("--counterfactual", type=Path, default=DEFAULT_COUNTERFACTUAL)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--png", type=Path, default=DEFAULT_PNG)
    parser.add_argument("--html", type=Path, default=DEFAULT_HTML)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    result = export_visualization_bundle(
        read_json(args.baseline),
        read_json(args.counterfactual),
        manifest_path=args.manifest,
        png_path=args.png,
        html_path=args.html,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
