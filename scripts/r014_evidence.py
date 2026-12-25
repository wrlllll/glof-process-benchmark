"""Read-only R014 evidence checks. No model calls, downloads or writes."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "artifacts/benchmark/r014"
THRESHOLD = 0.1
PAIR_FILES = ["stations/overlaps.csv", "stations/midpoint.csv", "shape/cases.csv"]
UPDATE_FILES = ["update/cases.csv", "crosscheck/cases.csv", "update/scores.csv",
                "update/predictions.csv"]


def read(path):
    with (ROOT / path).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def pair_evidence():
    pairs = read(PAIR_FILES[0])
    kept = [p for p in pairs if int(p["keep"])]
    p, = [p for p in kept if (p["id_a"], p["id_b"]) == ("32", "70")]
    cases = {int(c["id"]): c for c in read(PAIR_FILES[2])}
    for field in ("width", "gap", "slope", "mode"):
        check(cases[32][field] == cases[70][field], f"Different {field}")
    levels = []
    for key, ident in (("a", 32), ("b", 70)):
        case = cases[ident]
        low, high = float(p[key + "_min"]), float(p[key + "_max"])
        check(low <= high and (high <= THRESHOLD or low > THRESHOLD), "Unstable label")
        check(int(p["label_" + key]) == int(case["label"]) == int(low > THRESHOLD), "Wrong side")
        levels.append(dict(id=ident, height=int(case["height"]), low=low, high=high,
                           outcome=low > THRESHOLD))
    check(levels[0]["outcome"] != levels[1]["outcome"], "Expected opposite outcomes")
    points = read(PAIR_FILES[1])
    expected = {f"{k}{x}_{t}" for k in "hq" for x in (2, 4, 6, 8) for t in range(1, 7)}
    check({r["field"] for r in points} == expected and len(points) == len(expected), "Station coverage")
    for row in points:
        a, b, mid, err = [float(row[k]) for k in ("a", "b", "common", "error")]
        check(math.isclose(mid, (a + b) / 2, abs_tol=1e-8), "Midpoint mismatch")
        check(math.isclose(err, abs(b-a)/2, abs_tol=1e-8) and err <= 5, "Error bound")
    inlet = abs(levels[0]["height"] - levels[1]["height"]) / 2
    check(inlet <= 5 and math.isclose(float(p["max_mm"]), 2 * inlet), "Incompatible inlet")
    return dict(cases=levels, threshold=THRESHOLD, inlet=inlet, readings=len(points),
                h=max(float(r["error"]) for r in points if r["field"].startswith("h")),
                q=max(float(r["error"]) for r in points if r["field"].startswith("q")),
                reviewed=len(kept), compatible=sum(float(r["both"]) <= 10 for r in kept))


def sampling():
    rows = [r for r in read("stations/phase.csv") if int(r["advance_ms"]) == 0]
    check(sorted(r["slope"] for r in rows) == ["3", "6"], "Slope coverage")
    return {k: sum(int(r[k]) for r in rows) for k in ("pairs", "base", "water30", "inlet30")}


def updates():
    lookup = {(int(r["slope"]), int(r["gap"])): int(r["label"]) for r in read(UPDATE_FILES[1])}
    seen, out = {}, []
    for r in read(UPDATE_FILES[0]):
        key, slope = int(r["key"]), int(r["slope"])
        gaps = [int(x) for x in r["support"].split("_")]
        labels = [lookup[slope, gap] for gap in gaps]
        answer = "Yes" if all(labels) else "No" if not any(labels) else "Unknown"
        check(key not in seen and answer == r["target"], f"Inconsistent target {key}")
        parent = int(r["parent"]) if r["parent"] else None
        times = [int(x) for x in r["times_ms"].split("_") if x]
        values = [int(x) / 100 for x in r["values_centi_mm"].split("_") if x]
        check(len(times) == len(values), "Missing value")
        if parent is not None:
            prev = seen[parent]
            check(prev["slope"] == slope and set(gaps) <= set(prev["gaps"])
                  and times[:-1] == prev["times"] and values[:-1] == prev["values"], "Invalid update")
        seen[key] = dict(id=key, slope=slope, parent=parent, times=times, values=values,
                         gaps=gaps, labels=labels, answer=answer)
        out.append(seen[key])
    predicted = read(UPDATE_FILES[3])
    check(len(predicted) == len(out) and {int(p["key"]) for p in predicted} == set(seen),
          "Missing or duplicate predictions")
    for p in predicted:
        case = seen[int(p["key"])]
        check(p["target"] == case["answer"], "Prediction label mismatch")
        check({p["text"], p["last"]} <= {"Yes", "No", "Unknown"}, "Unknown answer code")
        case.update(last=p["last"], text=p["text"])
    return out


def decision_error(target, answer):
    if target == answer:
        return "correct"
    if target == "Unknown":
        return "overclaim"
    if answer == "Unknown":
        return "abstention"
    return "false_alarm" if answer == "Yes" else "miss"


def report():
    rows = updates()
    last, = [r for r in read(UPDATE_FILES[2]) if r["mode"] == "last"]
    hits = sum(r["last"] == r["answer"] for r in rows)
    names = ("correct", "overclaim", "abstention", "false_alarm", "miss")
    errors = [decision_error(r["answer"], r["text"]) for r in rows]
    by_error = {k: errors.count(k) for k in names}
    check(all(r["text"] == "Yes" for r in rows), "Recheck primary text condition")
    check(by_error == dict(correct=11, overclaim=12, abstention=0, false_alarm=5, miss=0),
          "Recheck error breakdown")
    check(hits == int(last["correct"]), "Last-only score mismatch")
    pair = pair_evidence()
    stats = dict(sampling=sampling(), reviewed_pairs=pair["reviewed"], compatible_pairs=pair["compatible"],
                 station_values=pair["readings"], questions=len(rows),
                 unknown=sum(r["answer"] == "Unknown" for r in rows), last_only=hits)
    check(stats == dict(sampling=dict(pairs=310, base=148, water30=27, inlet30=0),
                        reviewed_pairs=11, compatible_pairs=9, station_values=48,
                        questions=28, unknown=12, last_only=25), "Recheck R014 README numbers")
    stats["primary_text"] = by_error
    return stats


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
