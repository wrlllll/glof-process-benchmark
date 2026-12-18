"""Audit the pulse-timing sweep. Preserve every missing label and primary comparison."""

from itertools import product
from math import isclose

from r014_lead import GRIDS, OUT, design, inputs, read, shape_rows, verify, write
from r014_shape_audit import classify, validated

LOCK = "7b3c30903fc10493da565d05cfea7ae52b030216334ea137956949c793a19b05"


def cases(extra=True):
    if verify() != LOCK:
        raise ValueError("Unexpected timing manifest")
    blocks = {}
    for n, s in GRIDS:
        if extra or n != 1600:
            blocks[n, s] = validated(read(f"grid_{n}_{s}"), n, s, inputs(n))
    results = []
    for r in design():
        i = r["id"]
        primary = [blocks[key][i] for key in GRIDS[:4]]
        fine = primary[2]
        x = blocks.get((1600, 1), {}).get(i)
        full = classify(primary + [x]) if x else None
        results.append(
            dict(
                **r,
                **classify(primary),
                q200=primary[0]["peak"],
                q400=primary[1]["peak"],
                q800=fine["peak"],
                half=primary[3]["peak"],
                vol800=fine["volume"],
                first800=fine["first_end_s"],
                q1600=x["peak"] if x else "",
                extra_label=full["label"] if x else "",
                extra_reason=full["reason"] if x else "untested",
            )
        )
    return results


def performance(subset, rule):
    counts = [0, 0, 0, 0]
    for r in subset:
        if r["label"] == "":
            continue
        value = {"always_yes": 1, "always_no": 0}.get(rule, r.get(rule))
        if value not in (0, 1):
            raise ValueError("Unknown rule")
        counts[2 * r["label"] + int(value)] += 1
    tn, fp, fn, tp = counts
    pos = tp + fn
    neg = tn + fp
    return dict(
        rule=rule,
        total=len(subset),
        eligible=pos + neg,
        excluded=len(subset) - pos - neg,
        positive=pos,
        negative=neg,
        correct=tp + tn,
        tp=tp,
        tn=tn,
        fp=fp,
        fn=fn,
        balanced=round((tp / pos + tn / neg) / 2, 6) if pos and neg else "",
    )


def pair_rows(rows):
    index = {(r["slope"], r["gap"]): r for r in rows}
    out = []
    for gap in range(400, 3401, 100):
        a, b = (index[s, gap] for s in (3, 6))
        x, y = a["label"], b["label"]
        out.append(
            dict(
                gap=gap,
                pool=a["pool"],
                slope3=x,
                slope6=y,
                change=int(x != y) if "" not in (x, y) else "",
                extra3=a["extra_label"],
                extra6=b["extra_label"],
            )
        )
    return out


def time_shift(rows):
    results = []
    for r in rows:
        if r["gap"] not in (0, 1900):
            continue
        old = next(
            a
            for a in shape_rows("cases")
            if a["height"] == "80"
            and a["width"] == a["gap"] == "400"
            and int(a["slope"]) == r["slope"]
            and a["mode"] == r["mode"]
        )
        for metric in ("q200", "q400", "q800", "half", "q1600"):
            if r[metric] == "":
                continue
            before, after = float(old[metric]), r[metric]
            results.append(
                dict(
                    id=r["id"],
                    slope=r["slope"],
                    mode=r["mode"],
                    metric=metric,
                    original=before,
                    shifted=after,
                    equal_peak=int(isclose(before, after, abs_tol=1e-8, rel_tol=1e-7)),
                    equal_class=int((before > 0.1) == (after > 0.1)),
                )
            )
    return results


def near_table(rows):
    refined = {}
    for n, bins in [(1600, [400, 500]), (3200, [400, 500, 600])]:
        expected = [r for r in design() if r["gap"] in bins]
        refined[n] = validated(read(f"short_{n}"), n, 1, expected)
    output = []
    for r in rows:
        if r["gap"] not in (400, 500, 600):
            continue
        i = r["id"]
        high = refined[3200][i]
        q = r["q1600"] if r["gap"] == 600 else refined[1600][i]["peak"]
        coarse = r["extra_label"] if r["gap"] == 600 else classify([refined[1600][i]])["label"]
        finest = classify([high])["label"]
        output.append(
            dict(
                id=i,
                slope=r["slope"],
                gap=r["gap"],
                main=r["label"],
                q800=r["q800"],
                q1600=q,
                q3200=high["peak"],
                fine=finest,
                retained=int(r["label"] != "" and r["label"] == coarse == finest),
            )
        )
    return output


def audit(extra=True):
    rows = cases(extra)
    scores = []
    for slope, pool in product((3, 6, "both"), ("new", "reused", "all")):
        subset = [
            r
            for r in rows
            if r["gap"]
            and (slope == "both" or r["slope"] == slope)
            and (pool == "all" or r["pool"] == pool)
        ]
        for rule in ("always_yes", "always_no", "sign", "weak"):
            scores.append(dict(slope=slope, pool=pool, **performance(subset, rule)))
    return dict(cases=rows, pairs=pair_rows(rows), scores=scores, shift=time_shift(rows))


if __name__ == "__main__":
    output = audit()
    if (OUT / "short_3200.csv").exists():
        output["short_check"] = near_table(output["cases"])
    for name, rows in output.items():
        write(OUT / (name + ".csv"), rows)
