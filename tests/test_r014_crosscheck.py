"""Numerical verification, prespecified contrasts, and same-flume diagnostics."""

import sys
from pathlib import Path
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from r014_crosscheck import read, simulate, IDS, EXCLUDED
from r014_crosscheck_audit import compare, verify, validate, cutoff_check, indexed
from r014_crosscheck_lab import summarize, timing
from r014_hll import hll, integrate


def match(rows, path):
    archived = read(path)
    assert len(rows) == len(archived)
    for r, a in zip(rows, archived):
        assert r.keys() == a.keys()
        for k, v in r.items():
            if isinstance(v, str):
                assert v == a[k]
            else:
                assert float(a[k]) == pytest.approx(v, rel=1e-8, abs=1e-12)


def test_front_and_bounds():
    assert hll(0.0, 0.0, 0.0, 0.0) == (0.0, 0.0, 0.0)
    assert hll(0.3, 0.0, 0.0, 0.0)[0] > 0
    assert hll(0.3, 0.0, 0.0, 0.0)[0] == -hll(0.0, 0.0, 0.3, 0.0)[0]
    a = np.zeros(8)
    with pytest.raises(ValueError):
        integrate(a, a, a, 0.01, 600, 10, 4, np.empty(0), 2, np.empty(0), False, False, -1.0)
    with pytest.raises(ArithmeticError):
        integrate(a + 0.3, a, a, 0.01, 20, 1, 4, np.empty(0), 2, np.empty(0), False, True)


def test_benchmarks():
    data = [verify(n, o) for o in (1, 2) for n in (100, 200, 400, 800)]
    match(data, "verification")
    for r in data:
        assert max(r["still_h_max"], r["still_q_max"], r["mass_error"]) < 1e-10
        assert r["min_depth"] >= 0 and r["max_cfl"] < 0.5
    for key in ("ritter_h_mae", "ritter_q_mae"):
        for group in (data[:4], data[4:]):
            assert np.all(np.diff([r[key] for r in group]) < 0)


def test_matched_contrasts():
    cases, details = compare()
    match(cases, "cases")
    match(details, "comparisons")
    assert len(details) == 96
    assert {r["id"]: r["label"] for r in cases} == dict(zip(IDS, [1, 1, 0, 1, 1, 1, 0, 0]))
    assert min(r["margin"] for r in details) >= 0.05
    for r in cases:
        if r["label"]:
            assert r["HLL2_first"] < r["LLF_first"]
    assert max(abs(r["dt"]) for r in details if r["n"] == 800 and r["dt"] != "") > 0.1


def test_exclusions_and_dry_cutoff():
    cases, details = compare(True)
    match(cases, "uncertain")
    match(details, "uncertain_details")
    original = indexed(read("../lead/cases"), range(64))
    assert {i for i, r in original.items() if r["reason"]} == set(EXCLUDED)
    assert all(r["label"] == "" and r["LLF_pattern"] == original[r["id"]]["pattern"] for r in cases)
    assert [r["id"] for r in cases if r["LLF_pattern"] != r["HLL2_pattern"]] == [11, 12]
    cut = cutoff_check()
    match(cut, "sensitivity")
    assert len(cut) == 16 and all(r["same"] and abs(r["dq"]) < 1e-5 for r in cut)


def test_reject_corruption():
    rows = read("hll2_200_1")
    with pytest.raises(ValueError):
        indexed(rows + [rows[0]], IDS)
    for key, bad in [
        ("pre", "1"),
        ("peak", "nan"),
        ("first", "1"),
        ("edge", "1"),
        ("rate", "1"),
        ("cfl", "0.51"),
    ]:
        with pytest.raises(ValueError):
            validate(dict(rows[0], **{key: bad}), 0, 200, 1, 2)


def test_live_pulse():
    actual = simulate((1, 200, 1, 2))
    saved = read("hll2_200_1")[1]
    for k in ("peak", "first", "volume", "net"):
        assert actual[k] == pytest.approx(float(saved[k]), rel=1e-7)


def test_external_gauges():
    labs = read("lab")
    assert len(labs) == 6
    assert all(0 < float(r["cfl"]) <= 0.5 and float(r["error"]) < 1e-10 for r in labs)
    scores = summarize()
    assert len(scores) == 90
    match(scores, "gauges")
    rows = timing(labs, scores)
    match(rows, "timing")
    fine = [r for r in rows if r["n"] == 400]
    assert len(fine) == 3
    for r in fine:
        assert r["net_Lm"] < 0.8 * r["ref_Lm"] and r["ref_Lm"] == 30.6
        assert r["crest_error"] < 0 and r["lag"] > r["ref_lag"]
        assert r["crest_error"] - r["toe_error"] == pytest.approx(r["lag"] - r["ref_lag"])


def test_sampling_offsets():
    from r014_crosscheck_sampling import forcing, diagnostic

    a, b = forcing(3300), forcing(3200)
    assert a[3300] == b[3200] == 80
    np.testing.assert_allclose(a[::250], b[::250], rtol=0, atol=1e-10)
    rows = diagnostic()
    match(rows, "sampling")
    for r in rows:
        period = r["period_ms"]
        separation = [max(abs(a[j::period] - b[j::period])) for j in range(period)]
        for e in (0, 1, 5, 10):
            assert r[f"overlap_{e}mm"] == sum(d <= 2 * e + 1e-10 for d in separation)
    assert next(r for r in rows if r["period_ms"] == 100)["min_separation_mm"] == pytest.approx(40)
