from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.tsho_visualization import export_tsho_reference_viewer  # noqa: E402


DEFAULT_BATHYMETRY = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "tsho_rolpa"
    / "topobathymetry"
    / "Bathymetry_TSHO_ROLPA_16MAY.csv"
)
DEFAULT_REFERENCE_FLOW = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "tsho_rolpa"
    / "reference_outputs"
    / "Breach_flow_under_different_GLOF_scenarios.csv"
)
DEFAULT_EVIDENCE_QUALITY = (
    PROJECT_ROOT
    / "artifacts"
    / "s7"
    / "tsho_rolpa_process_evidence_quality_v0.1.json"
)
DEFAULT_MANIFEST = (
    PROJECT_ROOT
    / "visualization"
    / "outputs"
    / "tsho_rolpa_reference_viewer_manifest_v0.1.json"
)
DEFAULT_PNG = (
    PROJECT_ROOT
    / "visualization"
    / "outputs"
    / "tsho_rolpa_reference_overview_v0.1.png"
)
DEFAULT_HTML = (
    PROJECT_ROOT
    / "visualization"
    / "outputs"
    / "tsho_rolpa_reference_viewer_v0.1.html"
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Render the Tsho Rolpa field-bathymetry and published reference-model "
            "viewer."
        )
    )
    parser.add_argument("--bathymetry", type=Path, default=DEFAULT_BATHYMETRY)
    parser.add_argument("--reference-flow", type=Path, default=DEFAULT_REFERENCE_FLOW)
    parser.add_argument(
        "--evidence-quality",
        type=Path,
        default=DEFAULT_EVIDENCE_QUALITY,
    )
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--png", type=Path, default=DEFAULT_PNG)
    parser.add_argument("--html", type=Path, default=DEFAULT_HTML)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    missing = [
        path
        for path in (args.bathymetry, args.reference_flow)
        if not path.exists()
    ]
    if missing:
        raise SystemExit(
            "Required Tsho Rolpa data are missing. Run "
            "'python scripts/download_tsho_rolpa_open_data.py' first. Missing: "
            + ", ".join(str(path) for path in missing)
        )
    result = export_tsho_reference_viewer(
        args.bathymetry,
        args.reference_flow,
        evidence_quality_path=args.evidence_quality,
        manifest_path=args.manifest,
        png_path=args.png,
        html_path=args.html,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["all_quality_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
