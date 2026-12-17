"""R014 round 6: all 20 permutations of three low and three high pulses.
Choose one control per family by 5 mm results only. No fine-grid reselection.
"""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from itertools import combinations, product
import csv
from argparse import ArgumentParser

import numpy as np
from r014_order import solve, level
from r014_history import write

OUT = Path(__file__).resolve().parents[1] / "artifacts/benchmark/r014/six"
BITS = np.array([[int(j in ix) for j in range(6)] for ix in combinations(range(6), 3)])
TIMES = np.round(np.arange(68) / 10, 1)
# low, high, slope, crest length, sill height
DESIGNS = [
    (0.0, 65.0, 3.0, 0.24, 0.0),
    (-30.0, 70.0, 3.0, 0.24, 0.0),
    (5.0, 80.0, 4.0, 0.18, 0.05),
    (-40.0, 80.0, 4.0, 0.18, 0.05),
    (-15.0, 75.0, 2.0, 0.24, 0.10),
    (10.0, 70.0, 5.0, 0.24, 0.0),
]
REGULAR = len(DESIGNS)
DESIGNS.extend(
    [
        (0.0, 80.0, 3.0, 0.24, 0.0),
        (-20.0, 80.0, 3.0, 0.24, 0.0),
        (0.0, 80.0, 3.0, 0.24, 0.0),
        (-20.0, 80.0, 3.0, 0.24, 0.0),
        (0.0, 80.0, 3.0, 0.24, 0.0),
        (-20.0, 80.0, 3.0, 0.24, 0.0),
    ]
)
WIDTHS = [0.0] * REGULAR + [0.4, 0.4, 0.6, 0.6, 0.8, 0.8]
# Rule transfer locked before computing these four groups.
DESIGNS.extend(
    [
        (-10.0, 80.0, 3.0, 0.24, 0.0),
        (-10.0, 80.0, 3.0, 0.24, 0.0),
        (-10.0, 80.0, 4.0, 0.18, 0.05),
        (-10.0, 80.0, 2.0, 0.24, 0.10),
    ]
)
WIDTHS.extend([0.5, 0.7, 0.4, 0.4])
# Same inlet as d=6. Vary only crest length or only slope at fixed freeboard.
DESIGNS.extend(
    [
        (0.0, 80.0, 3.0, 0.06, 0.0),
        (0.0, 80.0, 3.0, 0.60, 0.0),
        (0.0, 80.0, 1.5, 0.24, 0.0),
        (0.0, 80.0, 6.0, 0.24, 0.0),
    ]
)
WIDTHS.extend([0.4] * 4)
DESIGNS.append((-20.0, 80.0, 6.0, 0.24, 0.0))
WIDTHS.append(0.4)
FBS = range(120, 241, 20)
LIMIT = 0.1


def heights(d, i):
    lo, hi, *_ = DESIGNS[d]
    return np.where(BITS[i], hi, lo)


def commands(d):
    width = WIDTHS[d]
    centers = [0.6 + (2.2 * (j // 2) + width * (j % 2) if width else 1.1 * j) for j in range(6)]
    return np.array(
        [
            [
                round(
                    sum(
                        1000 * level(t - centers[j], float(a), width or 1.0)
                        for j, a in enumerate(heights(d, i))
                    ),
                    3,
                )
                for t in TIMES
            ]
            for i in range(20)
        ]
    )


def one(job):
    d, f, i, n, scale, *tail = job
    downstream = tail[0] if tail else 12.0
    _, _, slope, crest, sill = DESIGNS[d]
    steps = 6 * n * scale
    _, v, t, cfl, err, net, rev, edge, trace = solve(
        0.0,
        1.0,
        0.0,
        1.0,
        1.0,
        f * 0.001,
        1 / n,
        steps,
        slope,
        12.0,
        True,
        0.0,
        14,
        crest,
        sill,
        False,
        0.0,
        0.0,
        None,
        heights(d, i),
        WIDTHS[d],
        float(downstream),
    )
    cut = round(6.7 * steps)
    if not (edge == 0 and cfl < 0.5 and err < 1e-10 and np.isfinite(trace).all()):
        raise ArithmeticError(job)
    return dict(
        d=d,
        F=f,
        i=i,
        n=n,
        scale=scale,
        pre=float(max(0, trace[:cut, 3].max())),
        peak=float(max(0, trace[cut:, 3].max())),
        volume=v,
        net=net,
        cfl=cfl,
        error=err,
    )


def load(name):
    with (OUT / (name + ".csv")).open(encoding="utf8") as fp:
        return list(csv.DictReader(fp))


def groups(rows):
    out = {}
    if not rows:
        raise ValueError("Empty experiment")
    for start in range(0, len(rows), 20):
        block = rows[start : start + 20]
        key = tuple(int(block[0][k]) for k in ("d", "F", "n", "scale"))
        if key in out or [tuple(int(r[k]) for k in ("d", "F", "n", "scale", "i")) for r in block] != [
            (*key, i) for i in range(20)
        ]:
            raise ValueError("Group incomplete or duplicated")
        net = np.array([float(r["net"]) for r in block])
        if not np.isfinite(net).all() or not all(
            np.isfinite(float(r["pre"])) and float(r["pre"]) >= 0 for r in block
        ):
            raise ValueError("Invalid flux")
        np.testing.assert_allclose(net, net[0], rtol=0, atol=1e-11)
        peaks = np.array([float(r["peak"]) for r in block])
        if not np.isfinite(peaks).all() or not all(
            0 < float(r["cfl"]) < 0.5 and 0 <= float(r["error"]) < 1e-10 for r in block
        ):
            raise ValueError("Invalid solver checks")
        out[key] = (peaks, max(float(r["pre"]) for r in block))
    return out


def bounds(y, weights=None):
    # Count the best label lookup after each partition. Each timestamp reveals at most one bit.
    w = np.ones(len(y)) if weights is None else weights

    def vote(sub):
        return max(w[sub & y].sum(), w[sub & ~y].sum())

    single = []
    fixed = []
    adaptive = []
    for j in range(6):
        masks = [BITS[:, j] == v for v in range(2)]
        single.append(sum(vote(s) for s in masks))
        counts = np.array(
            [
                [sum(vote(s & (BITS[:, k] == v)) for v in range(2)) for k in range(6) if k != j]
                for s in masks
            ]
        )
        fixed.append(max(counts.sum(axis=0)))
        adaptive.append(sum(counts.max(axis=1)))
    return max(single), max(fixed), max(adaptive)


def screen(data):
    rows = []
    for (d, f, n, scale), (q, pre) in data.items():
        y = q > LIMIT
        a, b, c = bounds(y)
        rows.append(
            dict(
                d=d,
                F=f,
                n=n,
                scale=scale,
                positive=int(y.sum()),
                pre=pre,
                one=int(a),
                two=int(b),
                adaptive=int(c),
                margin=float(min(abs(q - LIMIT))),
            )
        )
    return rows


def choose(rows):
    # Aim for balanced, hard groups. Log the fallback if none meet the preferred 6..14 range.
    chosen = []
    for d in range(len(DESIGNS)):
        options = [r for r in rows if r["d"] == d and r["pre"] == 0 and 0 < r["positive"] < 20]
        if options:
            r = min(
                options,
                key=lambda r: (
                    not 6 <= r["positive"] <= 14,
                    r["adaptive"],
                    r["two"],
                    abs(10 - r["positive"]),
                    -r["margin"],
                    r["F"],
                ),
            )
            chosen.append((d, r["F"]))
    return chosen


def batch(keys, n, scale, name, workers, downstream=12.0):
    with ThreadPoolExecutor(workers) as pool:
        rows = list(
            pool.map(one, [(d, f, i, n, scale, downstream) for d, f in keys for i in range(20)])
        )
    data = groups(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    write(OUT / (name + ".csv"), rows)
    stats = screen(data)
    write(OUT / (name + "_summary.csv"), stats)
    print(name, len(rows), flush=True)
    return stats


CENTRAL = [(6, 180), (7, 180)]
PAIRED = [(6, 140), (6, 160), (6, 180), (7, 140), (7, 160), (7, 180), (8, 160), (9, 160), (11, 180)]
CONTROLS = list(product([6, 7], [100, 260]))
TRANSFER = [(i, 180) for i in range(12, 16)]
GEOMETRY = [(i, 180) for i in range(16, 20)]


def edge_check():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for d in (6, 7):
        for distance in (12.0, 24.0):
            _, _, slope, crest, sill = DESIGNS[d]
            peak, v, t, cfl, err, net, rev, edge, trace = solve(
                0.0,
                1.0,
                0.0,
                1.0,
                1.0,
                0.1,
                1 / 800,
                4800,
                slope,
                12.0,
                True,
                0.0,
                14,
                crest,
                sill,
                False,
                0.0,
                0.0,
                None,
                heights(d, 0),
                WIDTHS[d],
                distance,
            )
            rows.append(
                dict(
                    d=d,
                    F=100,
                    i=0,
                    n=800,
                    downstream=distance,
                    edge_m=edge,
                    peak=peak,
                    cfl=cfl,
                    error=err,
                )
            )
    write(OUT / "boundary.csv", rows)


def spot(workers):
    # Finest-grid spot check of closest-to-threshold member in each class / family.
    jobs = []
    for (d, f, n, scale), (q, pre) in groups(load("pairs_extra")).items():
        for y in (False, True):
            candidates = np.flatnonzero((q > LIMIT) == y)
            i = min(candidates, key=lambda j: (abs(q[j] - LIMIT), j))
            jobs.append((d, f, i, 3200, 1))
    with ThreadPoolExecutor(workers) as pool:
        write(OUT / "spot.csv", list(pool.map(one, jobs)))


def followup(stage, workers):
    if stage == "control":
        edge_check()
    if stage == "spot":
        return spot(workers)
    if stage == "repeat":
        for n, s in [(200, 1), (400, 1), (800, 1), (400, 2), (1600, 1)]:
            batch([(20, 180)], n, s, f"repeat_{n}_{s}", workers)
        with ThreadPoolExecutor(workers) as pool:
            jobs = [(d, 180, i, 3200, 1) for d in [7, 20] for i in [10, 19]]
            write(OUT / "repeat_spot.csv", list(pool.map(one, jobs)))
        return
    if stage == "slope":
        batch([(19, 180)], 1600, 1, "slope_extra", workers)
        batch([(19, 180)], 400, 2, "slope_short", workers)
        with ThreadPoolExecutor(workers) as pool:
            jobs = [(d, 180, i, 3200, 1) for d in [6, 19] for i in [10, 19]]
            write(OUT / "slope_spot.csv", list(pool.map(one, jobs)))
        return
    jobs = {
        "pairs": [
            (list(product(range(6, 12), range(80, 221, 20))), 200, 1, "pairs"),
            (PAIRED, 400, 1, "pairs_medium"),
            (CENTRAL, 800, 1, "pairs_fine"),
            (CENTRAL, 400, 2, "pairs_short"),
            (CENTRAL, 1600, 1, "pairs_extra"),
        ],
        "control": [
            ([(6, 260), (7, 260)], 200, 1, "high"),
            (CONTROLS, 400, 1, "control_medium"),
            (CONTROLS, 200, 1, "long_coarse"),
            (CONTROLS, 400, 1, "long_medium"),
            (CONTROLS, 800, 1, "long_fine"),
        ],
        "transfer": [(TRANSFER, n, 1, "transfer_" + str(n)) for n in (200, 400, 800)],
        "geometry": [(GEOMETRY, n, 1, "geometry_" + str(n)) for n in (200, 400, 800)],
    }
    for keys, n, scale, name in jobs[stage]:
        batch(keys, n, scale, name, workers, 24.0 if name.startswith("long_") else 12.0)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument(
        "--stage",
        choices=[
            "all",
            "scan",
            "refine",
            "pairs",
            "control",
            "transfer",
            "spot",
            "geometry",
            "slope",
            "repeat",
        ],
        default="all",
    )
    a = parser.parse_args()
    if a.stage in ("pairs", "control", "transfer", "spot", "geometry", "slope", "repeat"):
        followup(a.stage, a.workers)
        raise SystemExit
    if a.stage != "refine":
        batch(product(range(REGULAR), FBS), 200, 1, "scan", a.workers)
    keys = choose(screen(groups(load("scan"))))
    print("Locked groups", keys, flush=True)
    if a.stage != "scan":
        for name, n, s in [("medium", 400, 1), ("fine", 800, 1), ("shortstep", 400, 2)]:
            batch(keys, n, s, name, a.workers)
    if a.stage == "all":
        for stage in ("pairs", "control", "transfer", "spot", "geometry", "slope", "repeat"):
            followup(stage, a.workers)
