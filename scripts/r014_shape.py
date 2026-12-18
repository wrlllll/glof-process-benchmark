"""R014 amplitude, duration and pulse removal controls with locked input rows."""

from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import product
from pathlib import Path
import csv
import numpy as np
from r014_order import solve
from r014_history import write

OUT = Path(__file__).resolve().parents[1] / "artifacts/benchmark/r014/shape"
LEVELS = ((200, 1), (400, 1), (400, 2), (800, 1))
HEIGHTS = (75, 80, 85)
TIMING = (
    (300, 400),
    (350, 400),
    (400, 400),
    (300, 500),
    (350, 500),
    (400, 500),
    (450, 500),
    (500, 500),
)
MODES = ("early", "late", "pair_early", "pair_late", "single")


def design():
    rows = []
    for a, (width, gap), slope in product(HEIGHTS, TIMING, (3, 6)):
        for mode in MODES if (width, gap) == (400, 400) else MODES[:2]:
            rows.append(dict(id=len(rows), height=a, width=width, gap=gap, slope=slope, mode=mode))
    return rows


def centers(r):
    t = {
        "early": [600, 600 + r["gap"], 2500 + r["gap"]],
        "late": [600, 2500, 2500 + r["gap"]],
        "pair_early": [600, 600 + r["gap"]],
        "pair_late": [2500, 2500 + r["gap"]],
        "single": [600],
    }
    return np.array(t[r["mode"]]) / 1000.0


def load(name):
    with (OUT / (name + ".csv")).open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def check_design():
    given = load("design")
    if given != [{k: str(v) for k, v in r.items()} for r in design()]:
        raise ValueError("Design mismatch")
    return sha256((OUT / "design.csv").read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def run(job, pulse_times=None):
    row, n, scale = job
    steps = n * 6 * scale
    _, _, _, cfl, err, net, _, edge, trace = solve(
        float(row["height"]),
        row["width"] / 1000.0,
        0.0,
        1.0,
        1.0,
        0.18,
        1 / n,
        steps,
        float(row["slope"]),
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
        centers(row) if pulse_times is None else pulse_times,
    )
    if not (cfl < 0.5 and err < 1e-10 and np.isfinite(trace).all()):
        raise ArithmeticError(job)
    cut = round(6.7 * steps)
    flux = trace[:, 3]
    indices = np.flatnonzero(flux > 0.1)
    return dict(
        **row,
        n=n,
        scale=scale,
        pre=max(0.0, flux[:cut].max()),
        peak=max(0.0, flux[cut:].max()),
        volume=np.maximum(flux[cut:], 0.0).sum() / steps,
        first_end_s=(int(indices[0]) + 1) / steps if len(indices) else "",
        net=net,
        cfl=cfl,
        error=err,
        edge=edge,
    )


def batch(workers, rows, levels):
    check_design()
    with ThreadPoolExecutor(workers) as pool:
        for n, s in levels:
            results = list(pool.map(run, [(row, n, s) for row in rows]))
            write(OUT / f"grid_{n}_{s}.csv", results)
            print(n, s, len(results), flush=True)


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--design", action="store_true")
    parser.add_argument("--refine", action="store_true")
    args = parser.parse_args()
    if args.design:
        OUT.mkdir(parents=True, exist_ok=True)
        write(OUT / "design.csv", design())
        print(check_design())
    elif args.refine:
        batch(args.workers, [r for r in design() if r["width"] == r["gap"] == 400], [(1600, 1)])
    else:
        batch(args.workers, design(), LEVELS)
