"""Exploratory flow direction diagnostics, aligned on isolated late-pair arrival."""

import csv
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from itertools import product
import numpy as np
from r014_shape import OUT, centers, design, load, solve, write

STATIONS = ("toe_upstream", "mid", "shallow")
MODES = ("single", "pair_late", "late")
GRIDS = (400, 800, 1600)


def positions(slope):
    # x=0 at crest start. 30 cm before toe, then still depths 15 and 5 cm.
    return np.array([-0.48 * slope - 0.30, -0.33 * slope, -0.23 * slope])


def one(job):
    slope, n, mode = job
    row = next(
        r
        for r in design()
        if r["mode"] == mode
        and r["slope"] == slope
        and r["height"] == 80
        and r["width"] == r["gap"] == 400
    )
    steps = 6 * n
    edges = (12 + positions(slope)[:, None] + np.array([-0.01, 0.01])) * n
    windows = np.rint(edges).astype(np.int64)
    np.testing.assert_allclose(windows, edges, atol=1e-8, rtol=0)
    state = np.empty((14 * steps, len(STATIONS), 2))
    _, _, _, cfl, err, net, _, edge, trace = solve(
        80.0,
        0.4,
        0.0,
        1.0,
        1.0,
        0.18,
        1 / n,
        steps,
        float(slope),
        12.0,
        True,
        0.0,
        14,
        0.24,
        0.0,
        False,
        0.0,
        0.0,
        None,
        None,
        0.0,
        12.0,
        centers(row),
        windows,
        state,
    )
    if not (edge == 0 and cfl < 0.5 and err < 1e-10 and np.isfinite(state).all()):
        raise ValueError(job)
    delta = state[:, :, 0] - np.array([0.30, 0.15, 0.05])
    output = []
    # 20 ms samples, h offset in mm and signed unit discharge in L/s/m.
    for k in range(steps // 50 - 1, len(trace), steps // 50):
        r = dict(id=row["id"], slope=slope, n=n, mode=mode, ms=round(1000 * (k + 1) / steps))
        for j, name in enumerate(STATIONS):
            r["dh_" + name] = round(delta[k, j] * 1000, 6)
            r["q_" + name] = round(state[k, j, 1] * 1000, 6)
        output.append(r)
    return (
        dict(
            id=row["id"],
            slope=slope,
            n=n,
            mode=mode,
            peak=max(0.0, trace[round(6.7 * steps) :, 3].max()),
            net=net,
        ),
        output,
    )


def simulate(workers):
    with ThreadPoolExecutor(workers) as pool:
        result = list(pool.map(one, product((3, 6), GRIDS, MODES)))
    write(OUT / "probe_replay.csv", [r for r, _ in result])
    write(OUT / "probes.csv", [r for _, series in result for r in series])


def score():
    by_grid = {n: load(f"grid_{n}_1") for n in GRIDS}
    jobs = list(product((3, 6), GRIDS, MODES))
    replay = load("probe_replay")
    rows = load("probes")
    if len(rows) != len(jobs) * 700 or len(replay) != len(jobs):
        raise ValueError("Incomplete diagnostic")
    tables = {}
    for k, job in enumerate(jobs):
        s, n, m = job
        r = replay[k]
        base = next(a for a in by_grid[n] if a["id"] == r["id"])
        if (
            (int(base["slope"]), n, base["mode"]) != job
            or base["width"] != base["gap"]
            or base["height"] != "80"
        ):
            raise ValueError("Wrong replay")
        for key in ("peak", "net"):
            np.testing.assert_allclose(float(r[key]), float(base[key]), rtol=1e-9, atol=1e-10)
        data = rows[700 * k : 700 * (k + 1)]
        if any(
            int(a["ms"]) != (j + 1) * 20
            or any(a[field] != r[field] for field in ("id", "n", "slope", "mode"))
            for j, a in enumerate(data)
        ):
            raise ValueError("Wrong time or condition")
        tables[job] = {
            field: np.array([float(a[field]) for a in data])
            for field in data[0]
            if field.startswith(("dh_", "q_"))
        }
        if not all(np.isfinite(x).all() for x in tables[job].values()):
            raise ValueError("Nonfinite diagnostic")
    result = []
    for s, n, station, level in product((3, 6), GRIDS, STATIONS, (2, 5, 10)):
        a, b, c = (tables[s, n, m] for m in MODES)
        t = int(np.flatnonzero(b["dh_" + station] >= level)[0])
        # Secondary alignment: first sampled height difference against the single-pulse run.
        i = int(np.flatnonzero(c["dh_" + station] - a["dh_" + station] >= level)[0])
        field = "q_" + station
        result.append(
            dict(
                slope=s,
                n=n,
                station=station,
                level_mm=level,
                ms=(t + 1) * 20,
                single=a[field][t],
                pair=b[field][t],
                combined=c[field][t],
                residual_ms=(i + 1) * 20,
                single_residual=a[field][i],
                combined_residual=c[field][i],
                mean_single=round(a[field][t : t + 20].mean(), 6),
                mean_pair=round(b[field][t : t + 20].mean(), 6),
                mean_combined=round(c[field][t : t + 20].mean(), 6),
            )
        )
    return result


def gap_check(directions):
    # Post-outcome mechanism check. Never pass these post-cutoff variables to a predictor.
    with (OUT.parent / "gaps" / "checks.csv").open(encoding="utf8") as f:
        cases = [r for r in csv.DictReader(f) if r["short"] == "4" and r["rev"] == "1"]
    solo = {
        (int(r["slope"]), int(r["n"]), int(r["ms"])): float(r["q_shallow"])
        for r in load("probes")
        if r["mode"] == "single"
    }
    results = []
    for case in cases:
        s = int(case["slope"])
        for r in directions:
            if r["slope"] != s or r["station"] != "shallow" or r["level_mm"] != 5:
                continue
            # In the isolated pair experiment, delaying the source just shifts the reference clock.
            t = r["ms"] + (int(case["long"]) - 19) * 100
            results.append(
                dict(
                    slope=s,
                    n=r["n"],
                    long_ms=int(case["long"]) * 100,
                    reference_ms=t,
                    single=solo[s, r["n"], t],
                    q800=case["q800"],
                    label=case["label"],
                )
            )
    return results


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--simulate", action="store_true")
    args = parser.parse_args()
    if args.simulate:
        simulate(args.workers)
    directions = score()
    write(OUT / "direction.csv", directions)
    write(OUT / "gap_check.csv", gap_check(directions))
