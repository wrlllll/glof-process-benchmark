"""Audit paired R014 simulations. Verification is independent of the target scenarios."""

import numpy as np
from r014_hll import integrate, G
from r014_crosscheck import IDS, EXCLUDED, LEVELS, read, save, scenario


def verify(n, order):
    # Still water with a partly inundated bank, then the Ritter solution at t=0.5 s.
    x = (np.arange(4 * n) + 0.5) / n
    z = np.maximum(0.0, (x - 2.0) / 3)
    h0 = np.maximum(0.0, 0.3 - z)
    _, cs, es, _, _, _, hs, qs = integrate(
        h0,
        np.zeros_like(x),
        z,
        1 / n,
        10 * n,
        5 * n,
        2 * n,
        np.empty(0),
        order,
        np.empty(0),
        False,
        True,
    )
    x = (np.arange(6 * n) + 0.5) / n - 3
    h0 = np.where(x < 0, 0.3, 0.0)
    _, cfl, err, _, _, _, h, q = integrate(
        h0,
        np.zeros_like(x),
        np.zeros_like(x),
        1 / n,
        10 * n,
        5 * n,
        3 * n,
        np.empty(0),
        order,
        np.empty(0),
        False,
        True,
    )
    c = np.sqrt(0.3 * G)
    xi = np.clip(x / 0.5, -c, 2 * c)
    depth = (2 * c - xi) ** 2 / (9 * G)
    flux = depth * 2 * (c + xi) / 3
    return dict(
        n=n,
        order=order,
        still_h_max=np.max(abs(hs - np.maximum(0.3 - z, 0.0))),
        still_q_max=np.max(abs(qs)),
        ritter_h_mae=np.mean(abs(h - depth)),
        ritter_q_mae=np.mean(abs(q - flux)),
        min_depth=h.min(),
        max_cfl=max(cs, cfl),
        mass_error=max(es, err),
    )


def validate(r, i, n, scale, order):
    spec = scenario(i)
    rate = 6 * n * scale
    for k, v in dict(**spec, n=n, scale=scale).items():
        if int(r[k]) != v:
            raise ValueError((i, k))
    if order:
        if int(r["order"]) != order or int(r["rate"]) != rate:
            raise ValueError("method")
    else:
        if [r[k] for k in ["height", "width", "t1", "t2", "t3"]] != [
            "80",
            "400",
            str(3700 - spec["gap"]) if spec["gap"] else "",
            "3700",
            "4100",
        ]:
            raise ValueError("forcing")
    q, v, net = map(float, (r["peak"], r["volume"], r["net"]))
    t = r["first" if order else "first_end_s"]
    valid = (
        float(r["pre"]) == float(r["edge"]) == 0
        and 0 <= float(r["error"]) < 1e-10
        and 0 < float(r["cfl"]) <= 0.5
        and 0 <= q < np.inf
        and 0 <= v <= 7.3 * q + 1e-10
        and 0 < net < np.inf
        and bool(t) == (q > 0.1)
    )
    if t:
        valid = (
            valid and 6.7 < float(t) <= 14 and abs(round(float(t) * rate) - float(t) * rate) < 1e-7
        )
    if not valid:
        raise ValueError((i, n, scale, order))
    return q, v, float(t) if t else "", net


def indexed(rows, ids):
    data = {int(r["id"]): r for r in rows}
    if set(data) != set(ids) or len(data) != len(rows):
        raise ValueError("Missing or duplicate case")
    return data


def compare(excluded=False):
    ids = EXCLUDED if excluded else IDS
    methods = {0: "LLF", 2: "HLL2"} if excluded else {0: "LLF", 1: "HLL1", 2: "HLL2"}
    results = {i: [] for i in ids}
    details = []
    # Keep bit positions compatible with the previous round, half-step last.
    for n, s in sorted(LEVELS, key=lambda p: (p[1], p[0])):
        baseline = indexed(read(f"../lead/grid_{n}_{s}"), range(64))
        for order, name in methods.items():
            data = baseline
            if order:
                tag = "excluded" if excluded else name.lower()
                data = indexed(read(f"{tag}_{n}_{s}"), ids)
            for i in ids:
                q, v, t, net = validate(data[i], i, n, s, order)
                a, b, u, ref = validate(baseline[i], i, n, s, 0)
                if (
                    abs(net - ref) > 1e-12
                    or abs(net - (3 if i % 32 else 2) * float(baseline[0]["net"]) / 2) > 1e-12
                ):
                    raise ValueError("Input mismatch")
                row = dict(
                    **scenario(i),
                    method=name,
                    n=n,
                    scale=s,
                    peak=q,
                    first=t,
                    volume=v,
                    label=int(q > 0.1),
                    margin=abs(q - 0.1),
                    dq=q - a,
                    dv=v - b,
                    dt=t - u if t and u else "",
                )
                results[i].append(row)
                details.append(row)
    table = []
    for i, rows in results.items():
        labels = {r["label"] for r in rows}
        margin = min(r["margin"] for r in rows)
        fine = [r for r in rows if r["n"] == 800]
        stats = dict(
            **scenario(i),
            label=next(iter(labels)) if not excluded and len(labels) == 1 and margin >= 0.05 else "",
            margin=margin,
        )
        for name in methods.values():
            stats[name + "_pattern"] = "".join(str(x["label"]) for x in rows if x["method"] == name)
        for r in fine:
            for k in ("peak", "volume", "first"):
                stats[r["method"] + "_" + k] = r[k]
        table.append(stats)
    return table, details


def cutoff_check():
    ref = indexed(read("hll2_400_1"), IDS)
    rows = read("cutoffs")
    if len(rows) != 2 * len(IDS):
        raise ValueError("Wrong cutoff count")
    result = []
    for dry in (1e-8, 1e-12):
        data = indexed([r for r in rows if float(r["dry"]) == dry], IDS)
        for i in IDS:
            q, v, t, net = validate(data[i], i, 400, 1, 2)
            a, b, u, refnet = validate(ref[i], i, 400, 1, 2)
            if abs(net - refnet) > 1e-12:
                raise ValueError("Input mismatch")
            result.append(
                dict(
                    id=i,
                    dry=dry,
                    same=int((q > 0.1) == (a > 0.1)),
                    dq=q - a,
                    dv=v - b,
                    dt=t - u if t and u else "",
                )
            )
    return result


if __name__ == "__main__":
    save("verification", [verify(n, o) for o in (1, 2) for n in (100, 200, 400, 800)])
    for excluded in (False, True):
        cases, rows = compare(excluded)
        save("uncertain" if excluded else "cases", cases)
        save("uncertain_details" if excluded else "comparisons", rows)
    save("sensitivity", cutoff_check())
