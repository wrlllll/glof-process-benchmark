"""Replay the R014 rigid-channel proxy; save paired traces without editing the old runs."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import csv
import numpy as np
from r014_hll import integrate

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "artifacts/benchmark/r014"
OUT = SRC.parent / "unified_v01"


def table(path):
    with (SRC / path).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def index(path):
    rows = table(path)
    data = {int(r["id"]): r for r in rows}
    if len(data) != len(rows):
        raise ValueError(path)
    return data


def replay(row, archived, n):
    rate = 6*n
    slope = int(row["slope"])
    t = np.array([int(row[k]) for k in ("t1","t2","t3") if row[k]]) / 1000
    x = (np.arange(24*n) + 0.5) / n - 12
    z = np.clip(0.48 + x / slope, 0., 0.48)
    h = np.maximum(0.30 - z, 0.)
    log, cfl, err, _, _, edge, _, _ = integrate(
        h, np.zeros_like(h), z, 1/n, rate, 14*rate, 12*n+round(.24*n), t, 2,
        np.array([2.,4.,6.,8.,9.]), False, False, 1e-10, True,
        float(row["height"])/1000, float(row["width"])/1000)
    peak = max(0., log[:,0].max())
    expected = [float(archived[f"{c}{pos}_{s}"]) for s in range(1,7)
                for pos in (2,4,6,8) for c in "hq"]
    if not (np.isfinite(log).all() and cfl <= .5 and err < 1e-10 and edge == 0
            and log[:67*rate//10,0].max() <= 0 and abs(float(archived["peak"])-peak)<1e-8
            and np.allclose(log[rate-1:6*rate:rate,1:9].ravel(),expected,rtol=0,atol=1e-8)):
        raise ValueError(row["id"])
    # Keep the full crest time series; never give it to any model.
    return log[rate//20-1::rate//20,1:], log[:,0], [cfl,err]


def main(n):
    cases = index("lead/cases.csv")
    fields = index(f"stations/fields_{n}_2.csv")
    ids = sorted(fields)
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda k: replay(cases[k],fields[k],n),ids))
    a,b,c = zip(*results)
    OUT.mkdir(exist_ok=True, parents=True)
    np.savez_compressed(OUT/f"replay_{n}.npz", ids=ids, gauges=a, crest=b, qc=c)
    print(len(ids), "verified replays")


if __name__ == "__main__":
    for n in (200,400):
        main(n)
