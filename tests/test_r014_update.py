"""Finite library claims, necessity witnesses and model-output integrity."""

import sys
from pathlib import Path
from itertools import combinations
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from r014_update import library, design, BANK, read, separations, resolve
from r014_update_expand import expanded, minimum_cover
from r014_update_pilot import observations
from r014_update_audit import audit, compare_rows, scores
from r014_crosscheck_sampling import forcing
import r014_update_joint as joint


def test_library():
    waves, labels = library()
    assert np.allclose(waves[:, ::1000], [[0, 0, 0, 0, 40, 0, 0]])
    assert np.allclose(waves[:, 3250], [0, 68.284271, 68.284271, 0])
    assert resolve(["No", "Yes"]) == "Unknown"
    with pytest.raises(ValueError):
        resolve([])
    rows = design()
    assert len(rows) == 28
    for r in rows:
        ids = set(r["support"].split("_"))
        if r["parent"] != "":
            parent = rows[r["parent"]]
            assert parent["slope"] == r["slope"]
            assert ids <= set(parent["support"].split("_"))
            if parent["target"] != "Unknown":
                assert r["target"] == parent["target"]
            if r["probe"] == "common":
                assert r["support"] == parent["support"]
        assert r["target"] == resolve(labels[r["slope"], int(g)] for g in ids)
        assert len(observations(r)) <= 2


def test_small_placement():
    stats = separations()
    assert [s["unique"] for s in stats] == [38, 24767, 0, 1482]
    assert stats[0]["t1_ms"] == 3150
    waves, labels = library()
    for slope, times in [(3, [3150]), (6, [1800, 3150])]:
        for i, j in combinations(range(4), 2):
            if labels[slope, BANK[i]] != labels[slope, BANK[j]]:
                assert max(abs(waves[i, times] - waves[j, times])) > 10
    assert not np.any((abs(waves[0] - waves[3]) > 1e-9) & (abs(waves[1] - waves[2]) > 1e-9))


def test_expansion_lower_and_upper_bounds():
    result, missed = expanded()
    compare_rows(result, read("expanded"))
    compare_rows(missed, read("collisions"))
    for r in result:
        s = r["slope"]
        answers = {
            int(a["gap"]): a["label"]
            for a in read("../lead/cases")
            if int(a["slope"]) == s and a["label"]
        }
        assert answers[0] == "1"
        gaps = [500, 900] if s == 3 else [500, 900, 1300, 1900]
        assert len(gaps) == r["minimum"]
        # All witnesses have identical base samples but disjoint pulse interiors.
        for g in gaps:
            assert answers[g] == "0"
            assert np.allclose(forcing(3700 - g)[::1000], forcing(-1000)[::1000])
        assert min(np.diff(gaps)) >= 400
        times = list(range(0, 6701, 1000)) + list(map(int, r["one_solution_ms"].split("_")))
        assert len(times) == 7 + len(gaps)
        v = {g: forcing(3700 - g if g else -1000)[times] for g in answers}
        for a, b in combinations(answers, 2):
            if answers[a] != answers[b]:
                assert np.max(abs(v[a] - v[b])) > 2 * r["error_mm"] + 1e-9
    with pytest.raises(ValueError):
        minimum_cover({0: 1}, 2)


def test_pilot():
    result, diagnostics, preds = audit()
    for name, rows in zip(("scores", "diagnostics", "predictions"), [result, diagnostics, preds]):
        compare_rows(rows, read(name))
    assert [r["correct"] for r in result[:5]] == [11, 5, 12, 25, 28]
    assert result[4]["changed_n"] == 11
    assert len(preds) == 28 and all(p["chart"] == p["text"] == "Yes" for p in preds)
    logs = read("pilot")
    assert len(logs) == 416 and len(set(r["sha256"] for r in logs)) == 372
    logs[0]["sha256"] = "invalid"
    with pytest.raises(ValueError):
        scores(design(), logs)


def test_joint():
    rows = joint.scores()
    compare_rows(rows, read("joint"))
    for t in ["1800", "3200"]:
        assert (
            next(r["target"] for r in rows if r["times_ms"] == t and r["values_centi_mm"] == "0")
            == "Unknown"
        )
    for t in ["1800_3200", "3200_1800"]:
        by_value = {r["values_centi_mm"]: r["target"] for r in rows if r["times_ms"] == t}
        assert by_value["0_0"] == "Yes" and by_value["8000_0"] == by_value["0_8000"] == "No"
