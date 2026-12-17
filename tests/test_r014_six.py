"""Checks for the six-pulse development panel. Model weights are not required."""

import csv
from pathlib import Path
import sys
from itertools import combinations, product

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from r014_six import (
    BITS,
    DESIGNS,
    LIMIT,
    OUT,
    WIDTHS,
    bounds,
    choose,
    commands,
    groups,
    heights,
    load,
    one,
    screen,
)
from r014_six_audit import PAIRED, balanced_indices, balanced_sensitivity, collect, complexity, pilot
from r014_six_pixels import analyse, read_chart
from r014_six_vlm import chart, question


def test_inputs():
    assert len(set(map(tuple, BITS))) == 20
    assert (BITS.sum(axis=1) == 3).all()
    for d in range(len(DESIGNS)):
        x = commands(d)
        np.testing.assert_array_equal(np.sort(x), np.tile(np.sort(x[0]), (20, 1)))
        assert len(np.unique(x, axis=0)) == 20
        assert not x[:, [0, -1]].any()
        for column in x.T:
            assert any(
                len(set(column[BITS[:, j] == 0])) == len(set(column[BITS[:, j] == 1])) == 1
                for j in range(6)
            )
        for i in range(20):
            for j, height in enumerate(heights(d, i)):
                t = 0.6 + (j // 2 * 2.2 + j % 2 * WIDTHS[d] if WIDTHS[d] else 1.1 * j)
                assert x[i, round(t * 10)] == height


def test_solver_replay():
    for name, d, f, i in [
        ("scan", 0, 180, 2),
        ("pairs", 6, 180, 5),
        ("pairs", 7, 180, 0),
        ("long_coarse", 6, 100, 0),
    ]:
        stored = next(r for r in load(name) if (int(r["d"]), int(r["F"]), int(r["i"])) == (d, f, i))
        fresh = one((d, f, i, 200, 1, 24.0 if name == "long_coarse" else 12.0))
        for key in ["net", "peak", "volume", "pre", "cfl"]:
            assert fresh[key] == pytest.approx(float(stored[key]), abs=1e-9, rel=1e-7)


def test_screening_and_audit():
    for path in OUT.glob("*_summary.csv"):
        name = path.stem[:-8]
        expected = screen(groups(load(name)))
        assert load(path.stem) == [{k: str(v) for k, v in r.items()} for r in expected]
    locked = choose(screen(groups(load("scan"))))
    assert locked == [(0, 180), (1, 180), (2, 220), (3, 200), (4, 180), (5, 200)]
    reports, labels = collect()
    assert len(reports) == 21 and len(labels) == 420
    for r in reports:
        if r["stage"] == "pairs":
            assert (r["strict_pos"], r["strict_neg"], r["pair"], r["old"]) == (12, 8, 20, 10)
            assert (r["one"], r["two"], r["adaptive"]) == (12, 16, 16)
    for r in labels:
        if not r["strict"]:
            assert r["label"] == ""
    for name, data in [("audit", reports), ("labels", labels)]:
        assert load(name) == [{k: str(v) for k, v in row.items()} for row in data]


def test_groups_fail_closed():
    rows = load("pairs")[:20]
    for broken in (
        rows[1:],
        rows + rows,
        [],
        [dict(rows[0], net="nan")] + rows[1:],
        [dict(rows[0], pre="nan")] + rows[1:],
    ):
        with pytest.raises(ValueError):
            groups(broken)


def test_spot():
    data = groups(load("pairs_extra"))
    rows = load("spot")
    assert len(rows) == 4
    cases = set()
    for row in rows:
        d, i = int(row["d"]), int(row["i"])
        q, _ = data[d, 180, 1600, 1]
        label = q[i] > LIMIT
        candidates = np.flatnonzero((q > LIMIT) == label)
        assert i == min(candidates, key=lambda j: (abs(q[j] - LIMIT), j))
        assert int(row["n"]) == 3200 and float(row["pre"]) == 0
        assert (float(row["peak"]) > LIMIT) == label
        cases.add((d, label))
    assert len(cases) == 4


def test_bound_independent_trees():
    # Enumerate adaptive reading policies and four-leaf answers independently.
    leaves = np.array(list(product((0, 1), repeat=4)))
    for y in (PAIRED, BITS[:, 0].astype(bool), np.arange(20) % 3 == 0):
        best = 0
        for j, k, m in product(range(6), repeat=3):
            node = BITS[:, j]
            answer = leaves[:, 2 * node + np.where(node, BITS[:, m], BITS[:, k])]
            best = max(best, (answer == y).sum(axis=1).max())
        assert bounds(y)[2] == best
    full = complexity(PAIRED, list(range(20)))
    balanced = complexity(PAIRED, balanced_indices(PAIRED))
    assert [r["adaptive"] for r in full] == [12, 12, 16, 16, 20, 20, 20]
    assert [r["adaptive"] for r in balanced] == [8, 9, 14, 16, 16, 16, 16]
    counts = balanced_sensitivity(PAIRED)
    assert sum(r["subsets"] for r in counts) == 495
    assert sum(r["subsets"] for r in counts if r["two"] == 16) == 3


def test_images_and_counterfactuals():
    _, labels = collect()
    assert chart(6, 0, True).tobytes() == chart(7, 19, True).tobytes()
    assert question("forecast", 180).replace("180", "260") == question("forecast", 260)
    assert len(set(chart(6, i).tobytes() for i in range(20))) == 20
    for i in range(20):
        assert read_chart(chart(7, i)) == (BITS[i, 0], PAIRED[i])
    rows = analyse(labels)
    assert load("pixels") == [{k: str(v) for k, v in r.items()} for r in rows]
    outputs = load("vlm")
    for broken in (
        outputs[:-1],
        outputs + outputs[:1],
        [dict(outputs[0], yes_minus_no="nan")] + outputs[1:],
    ):
        with pytest.raises(ValueError):
            pilot(labels, broken)
    scores, changes = pilot(labels, outputs)
    assert len(outputs) == 323
    assert [r["need_change"] for r in changes[:3]] == [16, 40, 24]
    for name, data in [("scores", scores), ("changes", changes)]:
        assert load(name) == [{k: str(v) for k, v in r.items()} for r in data]


def test_condition_changes():
    from r014_six_audit import slope_detail, geometry_scores, repeats

    _, labels = collect()
    detail = slope_detail()
    assert len(detail) == 40
    assert [r["i"] for r in detail if r["d"] == 19 and r["q3200"] != ""] == [10, 19]
    for r in detail:
        if r["q3200"] != "":
            assert r["label"] == int(r["d"] == 6)
        if r["d"] == 19 and r["i"] in (4, 18):
            assert r["q800"] < LIMIT < r["q1600"] and r["label"] == ""
    np.testing.assert_array_equal(commands(6), commands(19))
    np.testing.assert_array_equal(commands(7), commands(20))
    # The two positive-only counterexamples are time translations.
    np.testing.assert_array_equal(np.roll(commands(6)[10], 22), commands(6)[19])
    assert not np.array_equal(np.roll(commands(7)[10], 22), commands(7)[19])
    for name, rows in [
        ("geometry_scores", geometry_scores(labels, load("vlm_geometry"))),
        ("slope_detail", detail),
        ("repeat_results", repeats(labels)),
    ]:
        assert load(name) == [{k: str(v) for k, v in r.items()} for r in rows]
    checks = load("repeat_spot")
    assert {(int(r["d"]), int(r["i"])) for r in checks} == set(product((7, 20), (10, 19)))
    for row in checks:
        assert int(row["n"]) == 3200 and float(row["pre"]) == 0
        assert (float(row["peak"]) > LIMIT) == (row["d"] == "7")
    for r in load("boundary"):
        assert (float(r["edge_m"]) == 0) == (float(r["downstream"]) == 24)
