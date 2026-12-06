from __future__ import annotations

import argparse
import hashlib
import json
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_DIR = REPO_ROOT / "data" / "raw" / "validation" / "bullard_2019"
PERSISTENT_ID = "doi:10.5683/SP2/DREGYG"
API_ROOT = "https://borealisdata.ca/api"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Download the CC0 Bullard 2019 README and 41 wave-probe tables."
    )
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    return parser.parse_args()


def _json(url: str) -> dict[str, Any]:
    request = urllib.request.Request(url, headers={"User-Agent": "glof-process-benchmark/0.1"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _download(file_id: int, output: Path) -> None:
    request = urllib.request.Request(
        f"{API_ROOT}/access/datafile/{file_id}",
        headers={"User-Agent": "glof-process-benchmark/0.1"},
    )
    with tempfile.NamedTemporaryFile(
        prefix="bullard_", suffix=".download", delete=False, dir=output.parent
    ) as temporary:
        temporary_path = Path(temporary.name)
    try:
        with urllib.request.urlopen(request, timeout=180) as response, temporary_path.open(
            "wb"
        ) as target:
            while chunk := response.read(1024 * 1024):
                target.write(chunk)
        temporary_path.replace(output)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()


def main() -> int:
    args = parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    metadata_url = (
        f"{API_ROOT}/datasets/:persistentId/?persistentId="
        + urllib.parse.quote(PERSISTENT_ID, safe="")
    )
    metadata = _json(metadata_url)
    files = metadata["data"]["latestVersion"]["files"]
    selected = [
        item
        for item in files
        if item["label"] == "READ_ME.pdf" or item["label"].endswith(".tab")
    ]
    manifest = []
    for item in selected:
        output = args.output_dir / item["label"]
        if not output.exists():
            _download(int(item["dataFile"]["id"]), output)
        manifest.append(
            {
                "file_id": int(item["dataFile"]["id"]),
                "filename": item["label"],
                "downloaded_size": output.stat().st_size,
                "downloaded_sha256": _sha256(output),
                "dataverse_unf": item["dataFile"].get("UNF"),
                "original_filename": item["dataFile"].get("originalFileName"),
            }
        )
    local_manifest = {
        "persistent_id": PERSISTENT_ID,
        "dataset_version": metadata["data"]["latestVersion"]["versionNumber"],
        "file_count": len(manifest),
        "files": manifest,
    }
    (args.output_dir / "local_manifest.json").write_text(
        json.dumps(local_manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(
        f"Available locally: {len(manifest)} files, "
        f"{sum(item['downloaded_size'] for item in manifest)} bytes"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
