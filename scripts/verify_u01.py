"""Read-only verification of the U01 numerical release, not an independent scientific review."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
U01 = ROOT / "artifacts/benchmark/unified_v01"


def fingerprint(path):
    data = path.read_bytes()
    if path.suffix != ".npz":
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def verify():
    manifest = json.loads((U01/"release_manifest.json").read_text(encoding="utf8"))
    for name, digest in manifest["sha256"].items():
        if fingerprint(ROOT/name) != digest:
            raise ValueError(f"U01 artifact differs from release: {name}")
    return len(manifest["sha256"])


if __name__ == "__main__":
    print(f"{verify()} U01 files match this development snapshot. No scientific certification.")
