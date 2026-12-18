"""Locked primary analysis, paired denominator and read-only replay checks."""

import csv
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from r014_shape import OUT, check_design, design, load, centers, run
from r014_order import level
from r014_shape_audit import audit, LOCK, classify, validated, explore
from r014_shape_probes import score


def same_table(name, records):
    assert load(name) == [{k: str(v) for k, v in r.items()} for r in records]


def test_equal_signal_invariants():
    assert check_design() == LOCK
    rows = design()
    assert len(rows) == 114
    assert [r["id"] for r in rows] == list(range(114))
    families = {}
    for r in rows:
        t = centers(r)
        assert np.all(np.diff(t) >= r["width"] / 1000.0 - 1e-12)
        if len(t) == 3:
            h = [
                round(sum(level(j / 100 - c, r["height"], r["width"] / 1000.0) for c in t), 10)
                for j in range(671)
            ]
            families.setdefault((r["height"], r["width"], r["gap"]), []).append(h)
    assert len(families) == 24
    for a, b, c, d in families.values():
        assert a == c and b == d and a != b and sorted(a) == sorted(b)


def test_failure_modes():
    b = dict(pre=0, peak=0.20, edge=0)
    assert classify([b, dict(b, peak=0.01)])["label"] == ""
    for v in (dict(pre=0.001), dict(edge=0.0001), dict(peak=0.1), dict(peak=0.11)):
        assert classify([{**b, **v}])["label"] == ""
    assert classify([b, b])["label"] == 1
    assert classify([dict(b, peak=0.01)])["label"] == 0
    rows = load("grid_200_1")
    for invalid in [
        rows[:-1],
        rows[::-1],
        [dict(rows[0], peak="nan")] + rows[1:],
        [dict(rows[0], first_end_s="1")] + rows[1:],
        [dict(rows[0], net="2")] + rows[1:],
    ]:
        with pytest.raises(ValueError):
            validated(invalid, 200, 1)


def test_anchor_replay():
    with (OUT.parent / "gaps" / "grid_200_1.csv").open(encoding="utf8") as fp:
        old = {
            (int(r["slope"]), int(r["rev"])): r
            for r in csv.DictReader(fp)
            if r["short"] == "4" and r["long"] == "19"
        }
    for row in design():
        if (row["height"], row["width"], row["gap"]) != (80, 400, 400) or row["mode"] not in (
            "early",
            "late",
        ):
            continue
        fresh = run((row, 200, 1))
        for k in ("peak", "net", "pre"):
            assert fresh[k] == pytest.approx(
                float(old[row["slope"], int(row["mode"] == "late")][k]), abs=1.0e-9
            )


def test_quartets_and_denominators():
    tables = audit()
    for name, records in tables.items():
        same_table(name, records)
    groups = tables["quartets"]
    assert len(groups) == 24 and sum(r["anchor"] for r in groups) == 1
    for r in groups:
        assert r["eligible"] == int("?" not in r["pattern"])
        assert r["repeats"] == (int(r["pattern"] == "1110") if r["eligible"] else "")
    pairs = tables["pairs"]
    for summary in tables["summary"]:
        subset = [
            r
            for r in pairs
            if r["kind"] == summary["kind"] and (summary["pool"] == "all" or not r["anchor"])
        ]
        assert len(subset) == summary["total"] == summary["excluded"] + summary["eligible"]
        assert sum(r["change"] == 1 for r in subset) == summary["rise"] + summary["fall"]
        assert summary["keep"] + summary["rise"] + summary["fall"] == summary["eligible"]
    assert sum(r["eligible"] for r in groups) == 15
    assert [r["height"] for r in groups if r["repeats"] == 1] == [80, 85]
    same_table("explore", explore(tables))


def test_pulse_and_direction_controls():
    records = audit()["removals"]
    for r in records:
        if r["kind"] == "time_shift":
            assert r["before800"] == pytest.approx(r["after800"], abs=1e-9)
        if r["kind"] == "add_first" and r["slope"] == 6:
            assert r["pattern"] == "10"
    result = score()
    assert len(result) == 54
    same_table("direction", result)


def test_extra_diagnostics():
    from r014_shape_audit import spot_scores
    from r014_shape_probes import gap_check

    data = audit()
    data["explore"] = explore(data)
    assert len(data["explore"]) == 12
    fine = spot_scores(data)
    assert len(fine) == 10 and len(set(r["id"] for r in fine)) == 10
    same_table("spot", fine)
    rows = score()
    shallow = [r for r in rows if r["station"] == "shallow"]
    assert len(shallow) == 18
    assert all((r["single"] < 0) == (r["slope"] == 6) for r in shallow)
    assert all((r["single_residual"] < 0) == (r["slope"] == 6) for r in shallow)
    gaps = gap_check(rows)
    assert len(gaps) == 36
    assert any(r["single"] < 0 and r["label"] == "1" for r in gaps)
    same_table("gap_check", gaps)


def test_read_only_observations():
    from r014_order import solve

    args = (80.0, 0.4, 0.0, 1.0, 1.0, 0.18, 0.005, 1200)
    kwargs = dict(slope=6.0, length=12.0, end_s=2, centers=np.array([0.6]))
    base = solve(*args, **kwargs)
    storage = np.empty((2400, 1, 2))
    measured = solve(*args, **kwargs, probe_windows=np.array([[2122, 2126]]), probe_values=storage)
    np.testing.assert_array_equal(measured[-1], base[-1])
    assert np.isfinite(storage).all()
    with pytest.raises(ValueError):
        solve(*args, **kwargs, probe_windows=np.array([[-1, 10]]), probe_values=storage)
    with pytest.raises(ValueError):
        solve(*args, **kwargs, probe_windows=np.array([[0, 10]]), probe_values=storage[:100])
