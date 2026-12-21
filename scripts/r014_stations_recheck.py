"""Post-hoc numerical recheck of the complete set of dense inlet overlaps."""

from concurrent.futures import ThreadPoolExecutor
from argparse import ArgumentParser
import numpy as np
from r014_stations import simulate, read, save, LEVELS, FIELDS


def panel():
    ids = {p[c] for p in read("witnesses") for c in ("id_a", "id_b")}
    return [r for r in read("../shape/cases") if r["id"] in ids]


def rerun():
    with ThreadPoolExecutor(7) as pool:
        rows = list(pool.map(simulate, [(r, n, o) for n, o in LEVELS for r in panel()]))
    save("recheck", rows)


def summarize():
    runs = read("recheck")
    sub = panel()
    source = {r["id"]: r for r in sub}
    records = {(r["id"], int(r["n"]), int(r["order"])): r for r in runs}
    if len(runs) != len(sub) * len(LEVELS) or len(records) != len(runs):
        raise ValueError("Unexpected recheck")
    for n, o in LEVELS:
        ref = {r["id"]: r for r in read(f"../shape/grid_{n}_1")}
        for i in source:
            r = records[i, n, o]
            if not (
                abs(float(ref[i]["net"]) - float(r["net"])) < 1e-10
                and 0 <= float(r["error"]) < 1e-10
                and 0 < float(r["cfl"]) <= 0.5
            ):
                raise ValueError(i)
    summary = []
    for p in read("witnesses"):
        qa, qb = [], []
        for col, v in [("id_a", qa), ("id_b", qb)]:
            v.extend(float(records[p[col], n, o]["peak"]) for n, o in LEVELS)
        peak = np.array([qa, qb])
        ok = np.all(abs(peak - 0.1) >= 0.05) and np.all(
            (peak > 0.1) == np.array([int(p["label_a"]), int(p["label_b"])])[:, None]
        )
        x, y = [
            np.array([[float(records[p[col], n, o][f]) for f in FIELDS] for n, o in LEVELS])
            for col in ("id_a", "id_b")
        ]
        delta = abs(x[:, None, :] - y[None, :, :])
        summary.append(
            dict(
                **p,
                keep=int(ok),
                a_min=min(qa),
                a_max=max(qa),
                b_min=min(qb),
                b_max=max(qb),
                water=delta[:, :, ::2].max(axis=2).min(),
                flow=delta[:, :, 1::2].max(axis=2).min(),
                both=delta.max(axis=2).min(),
            )
        )
    return summary


def midpoint():
    # Fixed example, same HLL2 2.5 mm grid on both sides. Construct a common record.
    rows = [r for r in read("recheck") if r["n"] == "400" and r["order"] == "2"]
    pair = {r["id"]: r for r in rows}
    result = []
    for f in FIELDS:
        x, y = [float(pair[i][f]) for i in ("32", "70")]
        result.append(dict(field=f, a=x, b=y, common=(x + y) / 2, error=abs(x - y) / 2))
    return result


if __name__ == "__main__":
    p = ArgumentParser()
    p.add_argument("--simulate", action="store_true")
    if p.parse_args().simulate:
        rerun()
    save("overlaps", summarize())
    save("midpoint", midpoint())
