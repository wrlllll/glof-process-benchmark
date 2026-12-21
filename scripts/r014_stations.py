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


def simulate(job, history=False):
    row, n, order = job
    slope, gap = int(row["slope"]), int(row["gap"])
    # Both archives use "late" with different timing. Prefer the explicit schedule.
    if "t3" in row:
        times = np.array([float(row[k]) for k in ("t1", "t2", "t3") if row[k]]) / 1000
    elif row.get("mode") in ("early", "late"):
        times = np.array([600, 600 + gap if row["mode"] == "early" else 2500, 2500 + gap]) / 1000
    else:
        raise ValueError("Unrecognized pulse schedule")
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
        float(row["height"]) / 1000,
        float(row["width"]) / 1000,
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
    if history:
        return log[np.arange(1, 121) * (rate // 20) - 1, 1:]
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
    p.add_argument("--history", action="store_true")
    args = p.parse_args()
    with ThreadPoolExecutor(args.workers) as pool:
        for n, o in LEVELS:
            if args.history:
                runs = list(pool.map(lambda r: simulate((r, n, o), True), cases()))
                rows = [
                    dict(
                        id=r["id"],
                        ms=50 * (j + 1),
                        **dict(zip([f"{c}{x}" for x in SITES for c in "hq"], values)),
                    )
                    for r, log in zip(cases(), runs)
                    for j, values in enumerate(log)
                ]
                save(f"history_{n}_{o}", rows)
                print(n, o, len(rows), flush=True)
                continue
            rows = list(pool.map(simulate, [(r, n, o) for r in cases()]))
            save(f"fields_{n}_{o}", rows)
            print(n, o, len(rows), flush=True)
