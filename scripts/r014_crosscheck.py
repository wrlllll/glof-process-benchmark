"""Separate HLL solution for the locked R014 numerical contrasts."""

import csv
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from argparse import ArgumentParser
import numpy as np
from r014_hll import integrate, DRY

OUT = Path(__file__).resolve().parents[1] / "artifacts/benchmark/r014/crosscheck"
IDS = (0, 1, 2, 16, 32, 33, 34, 48)
EXCLUDED = (9, 10, 11, 12, 13, 51, 52, 53, 54)
LEVELS = ((200, 1), (400, 1), (400, 2), (800, 1))


def read(name):
    with (OUT / (name + ".csv")).open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def save(name, rows):
    OUT.mkdir(exist_ok=True, parents=True)
    with (OUT / (name + ".csv")).open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def scenario(i):
    if i not in IDS + EXCLUDED:
        raise ValueError("Outside locked panel")
    gap = 300 + 100 * (i % 32) if i % 32 else 0
    return dict(id=i, slope=3 if i < 32 else 6, gap=gap)


def simulate(job, dry=DRY):
    i, n, scale, order = job
    case = scenario(i)
    gap = case["gap"]
    times = np.array(([3700 - gap] if gap else []) + [3700, 4100], dtype=float) / 1000
    x = (np.arange(24 * n) + 0.5) / n - 12
    bed = np.clip(0.48 + x / case["slope"], 0.0, 0.48)
    h = np.maximum(0.30 - bed, 0.0)
    rate = 6 * n * scale
    face = 12 * n + round(0.24 * n)
    log, cfl, err, net, _, edge, _, _ = integrate(
        h,
        np.zeros_like(h),
        bed,
        1 / n,
        rate,
        14 * rate,
        face,
        times,
        order,
        np.empty(0),
        False,
        False,
        dry,
    )
    cut = 67 * rate // 10
    flow = log[:, 0]
    future = flow[cut:]
    first = np.flatnonzero(flow > 0.1)
    if not (np.isfinite(flow).all() and err < 1e-10 and edge == 0 and cfl <= 0.5):
        raise ArithmeticError(job)
    return dict(
        **case,
        order=order,
        n=n,
        scale=scale,
        rate=rate,
        pre=max(0.0, flow[:cut].max()),
        peak=max(0.0, future.max()),
        first=(int(first[0]) + 1) / rate if len(first) else "",
        volume=np.maximum(future, 0.0).sum() / rate,
        net=net,
        error=err,
        cfl=cfl,
        edge=edge,
    )


def batch(workers, levels=LEVELS):
    with ThreadPoolExecutor(workers) as pool:
        for n, scale in levels:
            for order in (1, 2):
                rows = list(pool.map(simulate, [(i, n, scale, order) for i in IDS]))
                save(f"hll{order}_{n}_{scale}", rows)
                print(order, n, scale, len(rows), flush=True)


def explore(workers):
    with ThreadPoolExecutor(workers) as pool:
        for n, scale in LEVELS:
            rows = list(pool.map(simulate, [(i, n, scale, 2) for i in EXCLUDED]))
            save(f"excluded_{n}_{scale}", rows)
            print(n, scale, "excluded", len(rows), flush=True)
        rows = []
        for dry in (1e-8, 1e-12):
            jobs = [(i, 400, 1, 2) for i in IDS]
            for row in pool.map(simulate, jobs, [dry] * len(jobs)):
                rows.append(dict(dry=dry, **row))
            print("dry", dry, flush=True)
        save("cutoffs", rows)


if __name__ == "__main__":
    p = ArgumentParser()
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--explore", action="store_true")
    a = p.parse_args()
    (explore if a.explore else batch)(a.workers)
