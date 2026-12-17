"""Predefined time-gap family checks."""

from pathlib import Path
from hashlib import sha256
import sys
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from r014_gaps import OUT, design, previous, run
from r014_gaps_audit import audit, read


def test_design_identity():
    raw = (OUT / "design.csv").read_bytes().replace(b"\r\n", b"\n")
    assert (
        sha256(raw).hexdigest() == "b90dce4bb81893e4ab596a2b446ca4dfa7daab3794cc4c9ac6823239f684b5ba"
    )
    groups = set()
    for r in design():
        gaps = np.diff([r[k] for k in ("t1", "t2", "t3")])
        key = tuple(sorted(gaps))
        assert key == (r["short"], r["long"])
        assert key not in previous() and r["t3"] <= 65 and min(gaps) >= 4
        assert r["near"] == int(min(gaps) < 10)
        groups.add(key)
    assert len(groups) == 24


def test_replay():
    for i in (0, 3, 95):
        row = run((design()[i], 200, 1))
        saved = read("grid_200_1")[i]
        for field in ("peak", "net", "pre"):
            assert row[field] == pytest.approx(float(saved[field]), abs=1e-8, rel=1e-6)


def test_all_comparisons():
    data = audit()
    for name, rows in data.items():
        assert read(name) == [{k: str(v) for k, v in r.items()} for r in rows]
    for kind in ("slope", "order"):
        subset = [r for r in data["pairs"] if r["kind"] == kind]
        assert len(subset) == 48
        assert all(r["change"] == "" for r in subset if not r["valid"])
        for r in subset:
            if r["valid"]:
                assert r["change"] == int(r["a"] != r["b"])
        stats = next(r for r in data["summary"] if r["kind"] == kind and r["fixed"] == "all")
        assert stats["eligible"] + stats["excluded"] == 48
        assert stats["keep"] + stats["change"] == stats["eligible"]
        assert stats["rise"] + stats["fall"] == stats["change"]
        assert stats["changed_groups"] <= stats["eligible_groups"] <= 24


def test_followup_and_rule_counts():
    from r014_gaps_audit import verify_extra

    data = audit()
    accepted = [r for r in data["checks"] if r["label"] != ""]
    assert len(accepted) == 93
    assert sum(r["label"] == r["near"] for r in accepted) == 42
    assert sum(r["label"] == 0 for r in accepted) == 75
    assert sum(r["label"] == int(r["short"] == 4) for r in accepted) == 90
    extra = verify_extra(data)
    assert len(extra) == 24
    assert all(r["retained"] for r in extra if r["changed_endpoint"])
    assert sum(r["changed_endpoint"] for r in extra) == 7
    assert read("followup") == [{k: str(v) for k, v in r.items()} for r in extra]
    assert [(r["kind"], r["change"]) for r in data["summary"] if r["fixed"] == "all"] == [
        ("slope", 1),
        ("order", 3),
    ]
