"""Exploratory inlet-only transfer, reusing the earlier nominal labels and pulse definitions."""

import numpy as np
from itertools import combinations
from r014_stations import read, save
from r014_crosscheck_sampling import forcing


def wave(row):
    gap = int(row["gap"])
    if row.get("mode") in ("early", "late"):
        centers = [600, 600 + gap if row["mode"] == "early" else 2500, 2500 + gap]
        t = np.arange(1, 6001)
        h, w = float(row["height"]), int(row["width"])
        return sum(
            np.where(abs(t - c) < w / 2, h / 2 * (1 + np.cos(2 * np.pi * (t - c) / w)), 0.0)
            for c in centers
        )
    return forcing(3700 - gap if gap else -1000)[1:6001]


def transfer():
    results = []
    witnesses = []
    for panel in ("fixed", "varied"):
        valid = (
            [r for r in read("quality") if r["keep"] == "1"]
            if panel == "fixed"
            else [
                r
                for r in read("../shape/cases")
                if r["mode"] in ("early", "late") and r["label"] in ("0", "1")
            ]
        )
        for slope in ("3", "6"):
            rows = [r for r in valid if r["slope"] == slope]
            data = np.stack([wave(r) for r in rows])
            a, b = np.array(
                [
                    (i, j)
                    for i, j in combinations(range(len(rows)), 2)
                    if rows[i]["label"] != rows[j]["label"]
                ]
            ).T
            diff = abs(data[a] - data[b])
            full = diff.max(axis=1)
            for i in np.flatnonzero(full <= 10 + 1e-9):
                witnesses.append(
                    dict(
                        panel=panel,
                        slope=slope,
                        id_a=rows[a[i]]["id"],
                        id_b=rows[b[i]]["id"],
                        label_a=rows[a[i]]["label"],
                        label_b=rows[b[i]]["label"],
                        max_mm=full[i],
                    )
                )
            for step in (250, 200, 125, 100):
                sep = diff.reshape(len(a), -1, step).max(axis=1)
                for e in (5, 6, 10):
                    fail = sep <= 2 * e + 1e-9
                    results.append(
                        dict(
                            panel=panel,
                            slope=slope,
                            cases=len(rows),
                            pairs=len(a),
                            period=step,
                            error=e,
                            records=6000 // step,
                            worst_mm=sep.min(),
                            bad_phases=int(fail.any(axis=0).sum()),
                            min_missed=int(fail.sum(axis=0).min()),
                            max_missed=int(fail.sum(axis=0).max()),
                            every_phase=int(fail.all(axis=1).sum()),
                            dense_missed=int((full <= 2 * e + 1e-9).sum()),
                        )
                    )
    return results, witnesses


if __name__ == "__main__":
    for name, rows in zip(("transfer", "witnesses"), transfer()):
        save(name, rows)
