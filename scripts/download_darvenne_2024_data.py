from __future__ import annotations

import argparse
import hashlib
import tempfile
import urllib.request
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = (
    REPO_ROOT / "data" / "raw" / "validation" / "darvenne_2024" / "Open_Access"
)
SOURCE_URL = "https://zenodo.org/records/12070742/files/Open_Access?download=1"
EXPECTED_SHA256 = "2af65eb39b6c2689ec250ac6e91f952b5c6126cb829f36dfc0d6e60586f141dd"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Download the 17 kB CC BY 4.0 Darvenne 2024 experiment table."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    args = parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        prefix="darvenne_", suffix=".download", delete=False, dir=args.output.parent
    ) as temporary:
        temporary_path = Path(temporary.name)
    try:
        request = urllib.request.Request(
            SOURCE_URL, headers={"User-Agent": "glof-process-benchmark/0.1"}
        )
        with urllib.request.urlopen(request, timeout=60) as response, temporary_path.open(
            "wb"
        ) as output:
            output.write(response.read())
        observed = sha256_file(temporary_path)
        if observed != EXPECTED_SHA256:
            raise RuntimeError(
                f"Source hash mismatch: expected {EXPECTED_SHA256}, observed {observed}"
            )
        temporary_path.replace(args.output)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()
    print(f"Downloaded {args.output} ({args.output.stat().st_size} bytes, SHA-256 {observed})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
