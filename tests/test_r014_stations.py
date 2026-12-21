"""Independent input integrity, trajectory and finite-observation regression checks."""

import sys
from pathlib import Path
from itertools import product
import pytest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from r014_stations import cases, simulate, read, FIELDS, LEVELS
from r014_stations_audit import analyze, assemble
from r014_stations_phase import phases
from r014_stations_model import audit
from r014_update_audit import compare_rows
from r014_crosscheck_sampling import forcing


def test_live_station():
    row = cases()[1]
    assert int(row["gap"]) == 400
    fresh = simulate((row, 200, 2))
    saved = read("fields_200_2")[1]
    for k in FIELDS + ["peak", "net"]:
        assert fresh[k] == pytest.approx(float(saved[k]), abs=1e-8)
    assert fresh["peak"] == pytest.approx(float(read("../crosscheck/hll2_200_1")[1]["peak"]))
    assert abs(fresh["h8_1"]) < 1e-8 and fresh["h2_4"] != fresh["h2_6"]


def test_panel_and_counts():
    quality, rows, details = analyze()
    for name, table in zip(("quality", "summary", "pairs"), (quality, rows, details)):
        compare_rows(table, read(name))
    assert len(quality) == 55 and all(r["same"] for r in quality)
    assert [int(r["id"]) for r in quality if not r["keep"]] == [55]
    for s in (3, 6):
        for panel, e in product(("all", "retained"), (0, 5)):
            data = {
                (r["view"], r["end"]): r
                for r in rows
                if r["panel"] == panel and r["slope"] == s and r["error"] == e
            }
            for view in ("h", "q", "hq", "inlet"):
                v = [data[view, t]["unresolved"] for t in range(1, 7)]
                assert np.all(np.diff(v) <= 0)
            for t in range(1, 7):
                assert data["hq", t]["unresolved"] <= min(
                    data[x, t]["unresolved"] for x in ("h", "q", "hq_last", "inlet")
                )
            assert all(x["fine_only"] <= x["unresolved"] for x in data.values())


def test_cross_settings_by_enumeration():
    base, fields = assemble()
    sample = {int(r["id"]): i for i, r in enumerate(base)}
    for d in read("pairs"):
        if d["view"] != "hq":
            continue
        i, j = [sample[int(d[k])] for k in ("a", "b")]
        assert base[i]["slope"] == base[j]["slope"] and base[i]["label"] != base[j]["label"]
        x, y = [
            forcing(3700 - int(base[k]["gap"]) if int(base[k]["gap"]) else -1000)[1000:6001:1000]
            for k in (i, j)
        ]
        bounds = [np.max(abs(a - b)) for a, b in product(fields[i], fields[j])]
        assert float(d["distance"]) == pytest.approx(max(np.max(abs(x - y)), min(bounds)))


def test_phase():
    rows = phases()
    compare_rows(rows, read("phase"))
    assert len(rows) == 40
    for r in rows:
        assert r["common"] <= min(r["water30"], r["inlet30"])
        assert r["water30"] <= r["water_last"] <= r["base"]
        assert r["both54"] <= r["both54_q10"] <= r["both54_q20"] <= r["water30"]
    assert len({r["fast_first_ms"] for r in rows}) == 4
    for r in rows[::20]:
        assert r["advance_ms"] == 0
        for v, k in [("h", "water30"), ("q", "flow30"), ("hq", "both54")]:
            (match,) = [
                x
                for x in read("summary")
                if x["panel"] == "retained"
                and int(x["slope"]) == r["slope"]
                and x["error"] == "5"
                and x["end"] == "6"
                and x["view"] == v
            ]
            assert int(match["unresolved"]) == r[k]


def test_score_replay():
    summary, pred = audit()
    compare_rows(summary, read("models"))
    compare_rows(pred, read("answers"))
    assert len(pred) == 2 * (28 * 6 + 26 + 13 * 2)
    for r in summary:
        assert sum(r["pred_" + k] for k in ("Yes", "No", "Unknown")) == r["n"]
        assert sum(r["hit_" + k] for k in ("Yes", "No", "Unknown")) == r["correct"]
    assert all(
        r["pred_Yes"] == 28 for r in summary if r["model"] == "Smol" and r["n"] == 28 and not r["rot"]
    )


def test_transfer():
    from r014_stations_transfer import transfer, wave
    from r014_stations_recheck import summarize, midpoint

    for name, rows in zip(("transfer", "witnesses"), transfer()):
        compare_rows(rows, read(name))
    checks = summarize()
    compare_rows(checks, read("overlaps"))
    assert len(checks) == 12 and sum(p["keep"] for p in checks) == 11
    assert sum(p["keep"] and p["both"] > 10 for p in checks) == 2
    a, b = [read("../shape/cases")[i] for i in (32, 70)]
    assert np.max(abs(wave(a) - wave(b))) == pytest.approx(5)
    compare_rows(midpoint(), read("midpoint"))
    for r in midpoint():
        assert max(abs(r["common"] - r[k]) for k in ("a", "b")) < 5
    # Same mode string as the lead archive but a different pulse schedule.
    previous = read("../shape/cases")[35]
    assert previous["mode"] == cases()[1]["mode"] == "late"
    fresh = simulate((previous, 200, 2))
    (saved,) = [r for r in read("recheck") if r["id"] == "35" and r["n"] == "200"]
    for key in FIELDS:
        assert fresh[key] == pytest.approx(float(saved[key]), abs=1e-8)
