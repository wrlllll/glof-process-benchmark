"""Closed-library evidence updates. Each observable record occurs once per slope and probe."""

import csv
from pathlib import Path
from itertools import combinations
import numpy as np
from r014_crosscheck_sampling import forcing

OUT = Path(__file__).resolve().parents[1] / "artifacts/benchmark/r014/update"
BANK = (0, 400, 500, 1900)
PROBES = ((), (3250,), (3250, 1800), (3250, 3200), (3250, 3300), (3250, 3700))
NAMES = ("base", "split", "early", "left", "right", "common")
LEVELS = ("Yes", "No", "Unknown")


def read(name):
    with (OUT / (name + ".csv")).open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def write(name, rows):
    OUT.mkdir(exist_ok=True, parents=True)
    with (OUT / (name + ".csv")).open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def library():
    records = read("../crosscheck/cases")
    labels = {(int(r["slope"]), int(r["gap"])): {"0": "No", "1": "Yes"}[r["label"]] for r in records}
    if len(records) != 8 or set(labels) != {(s, g) for s in (3, 6) for g in BANK}:
        raise ValueError("Incomplete panel")
    waves = np.stack([forcing(3700 - g if g else -1000) for g in BANK])
    if not np.array_equal(np.round(waves[:, ::1000], 8), np.tile([0, 0, 0, 0, 40, 0, 0], (4, 1))):
        raise ValueError("Base records disagree")
    return waves, labels


def resolve(labels):
    values = set(labels)
    if not values or not values <= {"Yes", "No"}:
        raise ValueError("Invalid support")
    return next(iter(values)) if len(values) == 1 else "Unknown"


def design():
    waves, labels = library()
    rows = []
    for slope in (3, 6):
        index = {}
        for probe, times in zip(NAMES, PROBES):
            # Use the same hundredths of a mm as shown in the prompts.
            candidates = np.rint(100 * waves[:, list(times)]).astype(int)
            for obs in sorted(set(map(tuple, candidates))):
                keep = np.flatnonzero(np.all(candidates == np.array(obs), axis=1))
                key = len(rows)
                index[probe, obs] = key
                parent = (
                    ""
                    if not times
                    else index["base", ()] if len(times) == 1 else index["split", obs[:1]]
                )
                rows.append(
                    dict(
                        key=key,
                        slope=slope,
                        probe=probe,
                        parent=parent,
                        times_ms="_".join(map(str, times)),
                        values_centi_mm="_".join(map(str, obs)),
                        support="_".join(str(BANK[i]) for i in keep),
                        target=resolve(labels[slope, BANK[i]] for i in keep),
                    )
                )
    return rows


def separations():
    # Exact enumeration on a 10 ms grid. For each pair of read times, find the
    # smallest L-infinity distance between any two opposite outcome records.
    waves, labels = library()
    times = np.arange(0, 6701, 10)
    results = []
    for slope in (3, 6):
        diff = np.stack(
            [
                abs(waves[i, times] - waves[j, times])
                for i, j in combinations(range(4), 2)
                if labels[slope, BANK[i]] != labels[slope, BANK[j]]
            ]
        )
        one = diff.min(axis=0)
        two = np.full((len(times), len(times)), np.inf)
        for d in diff:
            np.minimum(two, np.maximum.outer(d, d), out=two)
        i, j = np.triu_indices(len(times), 1)
        for k, margin in [(1, one), (2, two[i, j])]:
            best = margin.max()
            winners = np.flatnonzero(abs(margin - best) < 1e-9)
            idx = winners[0]
            results.append(
                dict(
                    slope=slope,
                    reads=k,
                    choices=len(margin),
                    unique=int(np.sum(margin > 1e-9)),
                    robust5=int(np.sum(margin > 10 + 1e-9)),
                    separation_mm=best,
                    ties=len(winners),
                    t1_ms=times[idx if k == 1 else i[idx]],
                    t2_ms="" if k == 1 else times[j[idx]],
                )
            )
    return results


if __name__ == "__main__":
    write("cases", design())
    write("placement", separations())
