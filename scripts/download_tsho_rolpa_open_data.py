from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.serialization import read_json, write_json  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Download the small, openly licensed Tsho Rolpa intake subset."
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=PROJECT_ROOT / "data" / "raw" / "tsho_rolpa",
    )
    parser.add_argument(
        "--include-large",
        action="store_true",
        help="Also allow individually enumerated large assets; disabled by default.",
    )
    return parser.parse_args()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def download_asset(asset: dict, output_root: Path) -> dict:
    path = output_root / asset["relative_path"]
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.stat().st_size != asset["expected_bytes"]:
        temporary = path.with_suffix(path.suffix + ".part")
        request = urllib.request.Request(
            asset["url"],
            headers={"User-Agent": "glof-process-benchmark/0.1"},
        )
        with urllib.request.urlopen(request, timeout=120) as response:
            with temporary.open("wb") as handle:
                while True:
                    block = response.read(1024 * 1024)
                    if not block:
                        break
                    handle.write(block)
        if temporary.stat().st_size != asset["expected_bytes"]:
            actual = temporary.stat().st_size
            temporary.unlink()
            raise RuntimeError(
                f"Size mismatch for {asset['asset_id']}: "
                f"expected {asset['expected_bytes']}, got {actual}."
            )
        temporary.replace(path)
    actual_sha256 = sha256_file(path)
    expected_sha256 = asset.get("sha256")
    if expected_sha256 and actual_sha256 != expected_sha256:
        raise RuntimeError(
            f"SHA-256 mismatch for {asset['asset_id']}: "
            f"expected {expected_sha256}, got {actual_sha256}."
        )
    return {
        "asset_id": asset["asset_id"],
        "relative_path": asset["relative_path"],
        "bytes": path.stat().st_size,
        "sha256": actual_sha256,
        "sha256_verified": bool(expected_sha256),
        "source_url": asset["url"],
    }


def main() -> int:
    args = parse_args()
    manifest = read_json(
        PROJECT_ROOT
        / "artifacts"
        / "s7"
        / "tsho_rolpa_source_manifest_v0.1.json"
    )
    selected = []
    for asset in manifest["files"]:
        if "url" not in asset or "expected_bytes" not in asset:
            continue
        if asset["download_default"] or args.include_large:
            selected.append(asset)
    if not args.include_large and any(
        asset["size_class"] != "small" for asset in selected
    ):
        raise RuntimeError("Default download unexpectedly includes a large asset.")
    receipts = [download_asset(asset, args.output_root) for asset in selected]
    receipt = {
        "site_id": manifest["site_id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "output_root": str(args.output_root.resolve()),
        "include_large": args.include_large,
        "asset_count": len(receipts),
        "total_bytes": sum(item["bytes"] for item in receipts),
        "assets": receipts,
        "git_policy": "data/raw is ignored and downloaded data must not be committed",
    }
    write_json(args.output_root / "download_receipt.json", receipt)
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
