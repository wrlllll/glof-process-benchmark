"""Fixed timing contrasts, including held-apart model diagnostics."""

from pathlib import Path
import sys
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from r014_lead import design, inputs, verify, read, one
from r014_lead_audit import audit, LOCK, performance, validated, near_table
from r014_order import level


def test_timing():
    assert verify() == LOCK
    items = design()
    assert len(items) == 64
    assert len(inputs(1600)) == 16
    assert sum(row["pool"] == "new" for row in items) == 46
    reference = None
    for row in items:
        if not row["gap"]:
            assert row["pool"] == "anchor" and row["single_q"] == ""
            continue
        assert row["t1"] + row["gap"] == row["t2"] == 3700
        assert row["t3"] == 4100
        assert row["sign"] == int(row["single_q"] >= 0)
        assert row["weak"] == int(row["single_q"] >= -5)
        signal = sorted(
            round(sum(level(t / 100 - row[k] / 1000, 80.0, 0.4) for k in ("t1", "t2", "t3")), 10)
            for t in range(671)
        )
        if reference is None:
            reference = signal
        assert reference == signal


def test_exact_replay():
    initial = read("grid_200_1")
    for i in (0, 1, 2, 48, 63):
        result = one((design()[i], 200, 1))
        for name in ("peak", "net", "volume"):
            assert result[name] == pytest.approx(float(initial[i][name]), abs=1e-9)
    for rows in [initial[1:], initial + initial[:1], [dict(initial[0], n=400)] + initial[1:]]:
        with pytest.raises(ValueError):
            validated(rows, 200, 1, design())


def test_records_and_counts():
    output = audit()
    output["short_check"] = near_table(output["cases"])
    for name, records in output.items():
        assert read(name) == [{k: str(v) for k, v in r.items()} for r in records]
    assert len(output["pairs"]) == 31
    assert len(output["short_check"]) == 6
    assert len(output["shift"]) == 20
    assert all(r["equal_class"] for r in output["shift"])
    for row in output["pairs"]:
        if "" in (row["slope3"], row["slope6"]):
            assert row["change"] == ""
        else:
            assert row["change"] == int(row["slope3"] != row["slope6"])
    for r in output["scores"]:
        assert r["eligible"] == r["total"] - r["excluded"] == r["positive"] + r["negative"]
        assert r["correct"] == r["tp"] + r["tn"]
        assert r["eligible"] == r["correct"] + r["fp"] + r["fn"]
        if r["pool"] == "new":
            assert r["total"] == (46 if r["slope"] == "both" else 23)
        if r["positive"] and r["negative"]:
            assert r["balanced"] == pytest.approx(
                (r["tp"] / r["positive"] + r["tn"] / r["negative"]) / 2, abs=1e-6
            )


def test_excluded_not_counted_as_no():
    rows = [dict(label="", weak=0), dict(label=1, weak=0)]
    result = performance(rows, "weak")
    assert result["correct"] == 0 and result["excluded"] == 1 and result["balanced"] == ""
    with pytest.raises(ValueError):
        performance(rows, "typo")
