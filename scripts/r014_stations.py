"""Sample only pre-outcome fields, keeping outcome checks in separate columns."""

import csv
from concurrent.futures import ThreadPoolExecutor
from argparse import ArgumentParser
from pathlib import Path
import numpy as np
from r014_hll import integrate

OUT = Path(__file__).resolve().parents[1] / "artifacts/benchmark/r014/stations"
LEVELS = ((200, 2), (400, 1), (400, 2))
SITES = (2, 4, 6, 8)
FIELDS = [f"{channel}{x}_{t}" for t in range(1, 7) for x in SITES for channel in "hq"]


def read(name):
    with (OUT / (name + ".csv")).open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def save(name, rows):
    OUT.mkdir(exist_ok=True, parents=True)
    with (OUT / (name + ".csv")).open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def cases():
    rows = read("../lead/cases")
    valid = [r for r in rows if r["label"] in ("0", "1") and not r["reason"]]
    if len(rows) != 64 or len(valid) != 55 or len(set(r["id"] for r in rows)) != 64:
        raise ValueError("Panel changed")
    return valid


def simulate(job):
    row, n, order = job
    slope, gap = int(row["slope"]), int(row["gap"])
    times = np.array(([3700 - gap] if gap else []) + [3700, 4100], dtype=float) / 1000
    x = (np.arange(24 * n) + 0.5) / n - 12
    z = np.clip(0.48 + x / slope, 0.0, 0.48)
    h = np.maximum(0.30 - z, 0.0)
    rate = 6 * n
    log, cfl, err, net, _, edge, _, _ = integrate(
        h,
        np.zeros_like(h),
        z,
        1 / n,
        rate,
        14 * rate,
        12 * n + round(0.24 * n),
        times,
        order,
        np.array(SITES, dtype=float),
        False,
        False,
        1e-10,
        True,
    )
    cut = 67 * rate // 10
    peak = max(0.0, log[cut:, 0].max())
    if not (
        np.isfinite(log).all()
        and err < 1e-10
        and edge == 0
        and cfl <= 0.5
        and log[:cut, 0].max() <= 0
    ):
        raise ArithmeticError(job)
    samples = log[np.arange(1, 7) * rate - 1, 1:].ravel()
    return dict(
        id=row["id"],
        slope=slope,
        gap=gap,
        n=n,
        order=order,
        peak=peak,
        net=net,
        error=err,
        cfl=cfl,
        **dict(zip(FIELDS, samples)),
    )


if __name__ == "__main__":
    p = ArgumentParser()
    p.add_argument("--workers", type=int, default=5)
    with ThreadPoolExecutor(p.parse_args().workers) as pool:
        for n, o in LEVELS:
            rows = list(pool.map(simulate, [(r, n, o) for r in cases()]))
            save(f"fields_{n}_{o}", rows)
            print(n, o, len(rows), flush=True)
