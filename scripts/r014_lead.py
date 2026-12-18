"""Shift one precursor across a fixed late pair. No scenario filtering."""

from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
from itertools import product

import numpy as np
from r014_shape import OUT as SHAPE, load as shape_rows, run, write

OUT = SHAPE.parent / "lead"
REUSED = {1200, 1500, 1800, 1900, 2200, 2400, 2900, 3400}
EXTRA = {0, 600, 1000, 1400, 1900, 2000, 2600, 3200}
GRIDS = ((200, 1), (400, 1), (800, 1), (400, 2), (1600, 1))


def design():
    # Forecast proxies are fixed from independent single-wave runs, not the triple outcomes.
    time = {
        int(r["slope"]): int(r["ms"])
        for r in shape_rows("direction")
        if r["n"] == "800" and r["station"] == "shallow" and r["level_mm"] == "5"
    }
    pulse = {
        (int(r["slope"]), int(r["ms"])): float(r["q_shallow"])
        for r in shape_rows("probes")
        if r["mode"] == "single" and r["n"] == "800"
    }
    rows = []
    for s, gap in product((3, 6), [0, *range(400, 3401, 100)]):
        ref = time[s] + gap - 1900
        q = pulse[s, ref] if gap else ""
        pool = "anchor" if not gap else "reused" if gap in REUSED else "new"
        rows.append(
            dict(
                id=len(rows),
                slope=s,
                height=80,
                width=400,
                mode="late" if gap else "pair_late",
                gap=gap,
                pool=pool,
                t1=3700 - gap if gap else "",
                t2=3700,
                t3=4100,
                reference_ms=ref if gap else "",
                single_q=q,
                sign=int(q >= 0) if gap else "",
                weak=int(q >= -5) if gap else "",
                extra=int(gap in EXTRA),
            )
        )
    return rows


def read(name):
    with (OUT / (name + ".csv")).open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def verify():
    if read("design") != [{k: str(v) for k, v in r.items()} for r in design()]:
        raise ValueError("Timing or proxy changed")
    return sha256((OUT / "design.csv").read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def one(job):
    r = job[0]
    times = np.array([r[k] for k in ("t1", "t2", "t3") if r[k] != ""]) / 1000
    return run(job, pulse_times=times)


def inputs(n):
    return [r for r in design() if n != 1600 or r["extra"]]


def simulate(workers):
    print(verify(), flush=True)
    with ThreadPoolExecutor(workers) as pool:
        for n, s in GRIDS:
            rows = list(pool.map(one, [(r, n, s) for r in inputs(n)]))
            write(OUT / f"grid_{n}_{s}.csv", rows)
            print(n, s, len(rows), flush=True)


def near_boundary(workers):
    # Exploratory follow-up motivated by the first two grids. 600 ms already has n=1600.
    verify()
    with ThreadPoolExecutor(workers) as pool:
        for n, bins in [(1600, [400, 500]), (3200, [400, 500, 600])]:
            data = [r for r in design() if r["gap"] in bins]
            write(OUT / f"short_{n}.csv", list(pool.map(one, [(r, n, 1) for r in data])))


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--design", action="store_true")
    parser.add_argument("--short", action="store_true")
    args = parser.parse_args()
    if args.design:
        OUT.mkdir(exist_ok=True, parents=True)
        write(OUT / "design.csv", design())
        print(verify())
    elif args.short:
        near_boundary(args.workers)
    else:
        simulate(args.workers)
