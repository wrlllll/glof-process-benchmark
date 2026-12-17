"""Check all 96 inputs and score both planned interventions."""

import csv
from itertools import product
import numpy as np
from r014_gaps import OUT, LEVELS, SHORT, LONG, design, level, write


def read(name):
    with (OUT / (name + ".csv")).open(encoding="utf8") as fp:
        return list(csv.DictReader(fp))


def audit():
    expected = design()
    if [{k: int(v) for k, v in row.items()} for row in read("design")] != expected:
        raise ValueError("Unexpected inputs")
    samples = np.round(
        [
            [sum(level(t / 10 - r[k] / 10, 80.0, 0.4) for k in ("t1", "t2", "t3")) for t in range(68)]
            for r in expected
        ],
        9,
    )
    np.testing.assert_array_equal(np.sort(samples), np.tile(np.sort(samples[0]), (96, 1)))
    blocks = []
    for n, s in LEVELS:
        rows = read(f"grid_{n}_{s}")
        if len(rows) != len(expected):
            raise ValueError("Incomplete grid")
        for r, e in zip(rows, expected):
            if {key: int(r[key]) for key in e} != e or int(r["n"]) != n or int(r["scale"]) != s:
                raise ValueError("Mismatched input")
            if not (
                0 < float(r["cfl"]) < 0.5
                and 0 <= float(r["error"]) < 1e-10
                and 0 <= float(r["peak"]) < np.inf
                and 0 <= float(r["pre"]) < np.inf
            ):
                raise ValueError("Invalid solution")
        net = np.array([float(r["net"]) for r in rows])
        if not np.isfinite(net).all() or np.ptp(net) > 1e-11:
            raise ValueError("Different cumulative input")
        blocks.append(rows)
    checks = {}
    for i, row in enumerate(expected):
        key = tuple(row[k] for k in ("short", "long", "rev", "slope"))
        q = np.array([float(block[i]["peak"]) for block in blocks])
        y = q > 0.1
        margin = float(abs(q - 0.1).min())
        pre = max(float(block[i]["pre"]) for block in blocks)
        ok = pre == 0 and (y == y[0]).all() and margin >= 0.05
        checks[key] = dict(
            **row,
            pre=pre,
            q200=q[0],
            q400=q[1],
            q800=q[2],
            half=q[3],
            pattern="".join(map(str, y.astype(int))),
            margin=margin,
            label=int(y[0]) if ok else "",
        )
    pairs = []
    for s, l in product(SHORT, LONG):
        for kind, options in [("slope", (0, 1)), ("order", (3, 6))]:
            for v in options:
                a, b = (
                    [checks[s, l, v, w] for w in (3, 6)]
                    if kind == "slope"
                    else [checks[s, l, w, v] for w in (0, 1)]
                )
                x, y = a["label"], b["label"]
                valid = "" not in (x, y)
                pairs.append(
                    dict(
                        short=s,
                        long=l,
                        kind=kind,
                        fixed=v,
                        a=x,
                        b=y,
                        valid=int(valid),
                        change=int(x != y) if valid else "",
                        near=a["near"],
                    )
                )
    summary = []
    for kind in ("slope", "order"):
        for v in ["all", *sorted({r["fixed"] for r in pairs if r["kind"] == kind})]:
            rows = [r for r in pairs if r["kind"] == kind and (v == "all" or r["fixed"] == v)]
            good = [r for r in rows if r["valid"]]
            flipped = [r for r in good if r["change"]]
            families = lambda rr: len({(r["short"], r["long"]) for r in rr})
            summary.append(
                dict(
                    kind=kind,
                    fixed=v,
                    n=len(rows),
                    eligible=len(good),
                    excluded=len(rows) - len(good),
                    keep=len(good) - len(flipped),
                    change=len(flipped),
                    rise=sum(r["b"] for r in flipped),
                    fall=sum(r["a"] for r in flipped),
                    eligible_groups=families(good),
                    changed_groups=families(flipped),
                    near_both=sum(r["a"] == r["b"] == r["near"] for r in good),
                )
            )
    return dict(checks=list(checks.values()), pairs=pairs, summary=summary)


def verify_extra(primary):
    def key(r):
        return tuple(int(r[k]) for k in ("short", "long", "rev", "slope"))

    needed = set()
    for r in primary["pairs"]:
        if r["change"] != 1:
            continue
        for rev, slope in (
            [(r["fixed"], v) for v in (3, 6)]
            if r["kind"] == "slope"
            else [(v, r["fixed"]) for v in (0, 1)]
        ):
            needed.add((r["short"], r["long"], rev, slope))
    reference = {key(r): r for r in primary["checks"] if r["short"] == 4}
    outputs = []
    for file, n, expected in [("extra", 1600, set(reference)), ("spot", 3200, needed)]:
        rows = read(file)
        if len(rows) != len(expected) or set(map(key, rows)) != expected:
            raise ValueError("Missing or duplicated follow-up")
        for r in rows:
            case = key(r)
            if any(int(r[c]) != reference[case][c] for c in ("t1", "t2", "t3", "near")):
                raise ValueError("Timing mismatch")
            q = float(r["peak"])
            if not (
                int(r["n"]) == n
                and int(r["scale"]) == 1
                and float(r["pre"]) == 0
                and 0 <= q < np.inf
                and 0 < float(r["cfl"]) < 0.5
                and 0 <= float(r["error"]) < 1e-10
            ):
                raise ValueError("Invalid follow-up")
            reference[case]["q" + str(n)] = q
    for case, r in reference.items():
        q = [r[k] for k in ("q1600", "q3200") if k in r]
        retained = r["label"] != "" and all(
            int(v > 0.1) == r["label"] and abs(v - 0.1) >= 0.05 for v in q
        )
        outputs.append(
            dict(
                short=case[0],
                long=case[1],
                rev=case[2],
                slope=case[3],
                initial=r["label"],
                q800=r["q800"],
                q1600=q[0],
                q3200=r.get("q3200", ""),
                changed_endpoint=int(case in needed),
                retained=int(retained),
            )
        )
    return outputs


if __name__ == "__main__":
    data = audit()
    for name, rows in data.items():
        write(OUT / (name + ".csv"), rows)
    if (OUT / "extra.csv").exists() and (OUT / "spot.csv").exists():
        write(OUT / "followup.csv", verify_extra(data))
