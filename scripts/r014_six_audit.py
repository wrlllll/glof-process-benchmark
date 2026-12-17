"""Recompute development labels, shortcut ceilings and matched-image comparisons."""

from hashlib import sha256
from itertools import combinations
from collections import Counter
import numpy as np

from r014_six import (
    BITS,
    CENTRAL,
    CONTROLS,
    GEOMETRY,
    LIMIT,
    OUT,
    TRANSFER,
    bounds,
    choose,
    commands,
    groups,
    load,
    screen,
    write,
)
from r014_six_vlm import FBS, TASKS

PAIRED = (BITS[:, ::2] & BITS[:, 1::2]).any(axis=1)
STAGES = {
    "regular": ["scan", "medium", "fine", "shortstep"],
    "pairs": ["pairs", "pairs_medium", "pairs_fine", "pairs_extra", "pairs_short"],
    "control": ["long_coarse", "long_medium", "long_fine"],
    "transfer": ["transfer_200", "transfer_400", "transfer_800"],
    "geometry": ["geometry_200", "geometry_400", "geometry_800"],
    "repeat": ["repeat_200_1", "repeat_400_1", "repeat_800_1", "repeat_1600_1", "repeat_400_2"],
}


def balanced_indices(y):
    # Sample within class by a fixed ID hash, independent of model predictions.
    k = min(sum(y), sum(~y))
    order = sorted(range(len(y)), key=lambda i: sha256(f"r014-six-{i}".encode()).digest())
    return sorted(i for v in (False, True) for i in [j for j in order if y[j] == v][:k])


def balanced_sensitivity(y):
    if sum(y) != 12:
        raise ValueError("Expected 12 positives")
    counts = Counter()
    for subset in combinations(np.flatnonzero(y), 8):
        weights = (~y).astype(int)
        weights[list(subset)] = 1
        counts[tuple(map(int, bounds(y, weights)))] += 1
    return [dict(one=a, two=b, adaptive=c, subsets=n) for (a, b, c), n in sorted(counts.items())]


def collect():
    reports, labels = [], []
    for stage, names in STAGES.items():
        blocks = [groups(load(name)) for name in names]
        keys = {
            "pairs": CENTRAL,
            "control": CONTROLS,
            "transfer": TRANSFER,
            "geometry": GEOMETRY,
            "repeat": [(20, 180)],
            "regular": choose(screen(groups(load("scan")))),
        }[stage]
        for d, f in keys:
            data = []
            extra = [groups(load(name)) for name in ("slope_extra", "slope_short")] if d == 19 else []
            for block in blocks + extra:
                ((q, pre),) = [v for k, v in block.items() if k[:2] == (d, f)]
                if pre != 0:
                    raise ValueError("Water before cutoff")
                data.append(q)
            q = np.array(data)
            outcomes = q > LIMIT
            stable = (outcomes == outcomes[0]).all(axis=0)
            margin = abs(q - LIMIT).min(axis=0)
            strict = stable & (margin >= 0.05)
            signal = commands(d)
            np.testing.assert_array_equal(np.sort(signal), np.tile(np.sort(signal[0]), (20, 1)))
            old = (signal[:, [6, 20]] > 35).any(axis=1)
            ref = outcomes[2]
            if stage == "pairs" and not strict.all():
                raise ValueError("Central panel requires re-evaluation")
            ids = balanced_indices(ref) if stage == "pairs" else []
            a, b, c = bounds(ref)
            reports.append(
                dict(
                    stage=stage,
                    d=d,
                    F=f,
                    checks=len(data),
                    coarse=int(sum(outcomes[0])),
                    medium=int(sum(outcomes[1])),
                    fine=int(sum(ref)),
                    stable=int(sum(stable)),
                    strict_pos=int(sum(strict & ref)),
                    strict_neg=int(sum(strict & ~ref)),
                    one=int(a),
                    two=int(b),
                    adaptive=int(c),
                    old=int(sum(ref == old)),
                    pair=int(sum(ref == PAIRED)),
                    pair_strict=int(sum((ref == PAIRED) & strict)),
                    min_margin=float(min(margin)),
                )
            )
            for i in range(20):
                labels.append(
                    dict(
                        stage=stage,
                        d=d,
                        F=f,
                        i=i,
                        bits="".join(map(str, BITS[i])),
                        pattern="".join(map(str, outcomes[:, i].astype(int))),
                        margin=float(margin[i]),
                        stable=int(stable[i]),
                        strict=int(strict[i]),
                        balanced=int(i in ids),
                        label=int(ref[i]) if strict[i] else "",
                        pair=int(PAIRED[i]),
                        old=int(old[i]),
                    )
                )
    return reports, labels


def pilot(labels, predictions):
    lookup = {
        (r["task"], int(r["F"]), int(r["d"]), int(r["i"])): float(r["yes_minus_no"])
        for r in predictions
    }
    expected = {
        (task, f, d, i)
        for task in TASKS
        for f in (FBS if task not in ("first", "pair") else [180])
        for d in ([6] if task == "blank" else [6, 7])
        for i in range(1 if task == "blank" else 20)
    }
    if (
        set(lookup) != expected
        or len(lookup) != len(predictions)
        or not np.isfinite(list(lookup.values())).all()
    ):
        raise ValueError("Missing, duplicate or invalid pilot output")
    target = {
        (r["F"], r["d"], r["i"]): r["label"] for r in labels if r["stage"] in ("pairs", "control")
    }
    if len(target) != 120 or "" in target.values():
        raise ValueError("Unresolved targets")
    balanced = {(r["d"], r["i"]) for r in labels if r["balanced"]}
    scores = []
    for task in (*TASKS, "mismatch", "two_peaks", "old_rule"):
        for f in [180] if task in ("first", "pair") else FBS:
            for panel in ["full", "balanced"] if f == 180 else ["full"]:
                ids = [
                    (d, i) for d in (6, 7) for i in range(20) if panel == "full" or (d, i) in balanced
                ]
                y = np.array(
                    [
                        (
                            BITS[i, 0]
                            if task == "first"
                            else PAIRED[i] if task == "pair" else target[f, d, i]
                        )
                        for d, i in ids
                    ],
                    dtype=bool,
                )

                def score(d, i):
                    if task == "blank":
                        return lookup[task, f, 6, 0]
                    if task == "mismatch":
                        pool = [j for g, j in ids if d == g]
                        return lookup["forecast", f, d, pool[(pool.index(i) + 1) % len(pool)]]
                    if task == "two_peaks":
                        return 1 if PAIRED[i] else -1
                    if task == "old_rule":
                        return 1 if BITS[i, 0] else -1  # 2 s lies in the gap
                    return lookup[task, f, d, i]

                gap = np.array([score(d, i) for d, i in ids])
                pred = gap > 0
                tp = int(sum(y & pred))
                tn = int(sum(~y & ~pred))
                # Rank metric for the two forced-choice logits, 0.5 credit for ties.
                auc = ""
                if y.any() and not y.all():
                    diff = gap[y, None] - gap[~y]
                    auc = round(float(np.mean((diff > 0) + 0.5 * (diff == 0))), 5)
                scores.append(
                    dict(
                        task=task,
                        F=f,
                        panel=panel,
                        n=len(y),
                        positive=int(sum(y)),
                        yes=int(sum(pred)),
                        correct=tp + tn,
                        tp=tp,
                        tn=tn,
                        auc=auc,
                        min_gap=round(float(gap.min()), 6),
                        max_gap=round(float(gap.max()), 6),
                    )
                )
    changes = []
    for task in ("forecast", "reverse", "blank"):
        for a, b in combinations(FBS, 2):
            rows = []
            for d in (6, 7):
                for i in range(20):
                    p, q = (
                        lookup[task, f, 6, 0] > 0 if task == "blank" else lookup[task, f, d, i] > 0
                        for f in (a, b)
                    )
                    y, z = (target[f, d, i] for f in (a, b))
                    rows.append((y != z, p != q, p == y and q == z))
            u, v, w = np.asarray(rows).T
            changes.append(
                dict(
                    task=task,
                    low=a,
                    high=b,
                    n=len(u),
                    need_change=int(sum(u)),
                    changed=int(sum(v)),
                    both_right=int(sum(w)),
                    correct_change=int(sum(w & u)),
                    correct_keep=int(sum(w & ~u)),
                )
            )
    return scores, changes


def complexity(y, ids):
    """Exact in-sample oracle, separately for each reading budget."""
    from functools import lru_cache

    def vote(rows):
        pos = int(sum(y[list(rows)]))
        return max(pos, len(rows) - pos)

    def split(rows, k):
        return [tuple(i for i in rows if BITS[i, k] == v) for v in (0, 1)]

    @lru_cache(None)
    def adaptive(rows, budget):
        if not budget or vote(rows) == len(rows):
            return vote(rows)
        return max(sum(adaptive(sub, budget - 1) for sub in split(rows, k)) for k in range(6))

    def fixed(rows, cols):
        if not cols:
            return vote(rows)
        return sum(fixed(sub, cols[1:]) for sub in split(rows, cols[0]))

    return [
        dict(
            n=len(ids),
            k=k,
            fixed=max(fixed(ids, cols) for cols in combinations(range(6), k)),
            adaptive=adaptive(tuple(ids), k),
        )
        for k in range(7)
    ]


def geometry_scores(labels, raw):
    gaps = {(int(r["d"]), int(r["F"]), int(r["i"])): float(r["yes_minus_no"]) for r in raw}
    scenarios = [(6, 100), (6, 260), *GEOMETRY]
    expected = {(d, f, i) for d, f in [(6, 180), *scenarios] for i in range(20)}
    if len(raw) != 140 or set(gaps) != expected or not np.isfinite(list(gaps.values())).all():
        raise ValueError("Invalid geometry model outputs")
    target = {(r["d"], r["F"], r["i"]): r["label"] for r in labels}
    base = np.array([target[6, 180, i] for i in range(20)])
    pred = np.array([gaps[6, 180, i] > 0 for i in range(20)])
    scores = []
    for d, f in scenarios:
        y = np.array([target[d, f, i] if target[d, f, i] != "" else -1 for i in range(20)])
        out = np.array([gaps[d, f, i] > 0 for i in range(20)])
        mask = y >= 0
        change = mask & (base != y)
        joint = mask & (pred == base) & (out == y)
        scores.append(
            dict(
                d=d,
                F=f,
                eligible=int(sum(mask)),
                need_change=int(sum(change)),
                changed=int(sum((pred != out) & mask)),
                correct_change=int(sum(joint & change)),
                correct_keep=int(sum(joint & ~change)),
                both_correct=int(sum(joint)),
                before_correct=int(sum(mask & (pred == base))),
                after_correct=int(sum(mask & (out == y))),
            )
        )
    return scores


def repeats(labels):
    raw = load("vlm_repeat")
    lookup = {(int(r["d"]), int(r["i"])): float(r["yes_minus_no"]) for r in raw}
    if len(lookup) != 40 or len(raw) != 40 or not np.isfinite(list(lookup.values())).all():
        raise ValueError("Incomplete repeat")
    targets = {(r["d"], r["i"]): r for r in labels if r["F"] == 180 and r["d"] in (7, 20)}
    rows = []
    for i in range(20):
        a, b = targets[7, i], targets[20, i]
        p, q = (int(lookup[d, i] > 0) for d in (7, 20))
        valid = a["strict"] and b["strict"]
        rows.append(
            dict(
                i=i,
                bits=a["bits"],
                before=a["label"],
                after=b["label"],
                pattern=b["pattern"],
                margin=b["margin"],
                eligible=valid,
                need_change=int(a["label"] != b["label"]) if valid else "",
                pred_before=p,
                pred_after=q,
                both_correct=int(p == a["label"] and q == b["label"]) if valid else "",
            )
        )
    return rows


def slope_detail():
    lookup = {}
    for name in (
        "pairs",
        "pairs_medium",
        "pairs_fine",
        "pairs_extra",
        "pairs_short",
        "geometry_200",
        "geometry_400",
        "geometry_800",
        "slope_extra",
        "slope_short",
        "slope_spot",
    ):
        for row in load(name):
            d, f, i, n, s = (int(row[k]) for k in ("d", "F", "i", "n", "scale"))
            if d in (6, 19) and f == 180:
                if (d, i, n, s) in lookup or float(row["pre"]) != 0:
                    raise ValueError("Invalid slope replay")
                lookup[d, i, n, s] = float(row["peak"])
    pred = {
        (int(r["d"]), int(r["i"])): int(float(r["yes_minus_no"]) > 0)
        for r in load("vlm_geometry")
        if int(r["F"]) == 180
    }
    rows = []
    for d, i in ((d, i) for i in range(20) for d in (6, 19)):
        values = [lookup[d, i, n, s] for n, s in [(200, 1), (400, 1), (800, 1), (1600, 1), (400, 2)]]
        extra = lookup.get((d, i, 3200, 1), "")
        if extra != "":
            values.append(extra)
        stable = len({v > LIMIT for v in values}) == 1
        strict = stable and min(abs(v - LIMIT) for v in values) >= 0.05
        rows.append(
            dict(
                i=i,
                d=d,
                bits="".join(map(str, BITS[i])),
                q200=values[0],
                q400=values[1],
                q800=values[2],
                q1600=values[3],
                short=values[4],
                q3200=extra,
                label=int(values[0] > LIMIT) if strict else "",
                prediction=pred[d, i],
            )
        )
    return rows


def main():
    reports, labels = collect()
    scores, changes = pilot(labels, load("vlm"))
    central = [r for r in labels if r["stage"] == "pairs"]
    y = np.array([r["label"] for r in central[:20]], dtype=bool)
    np.testing.assert_array_equal(y, [r["label"] for r in central[20:]])
    outputs = {
        "geometry_scores": geometry_scores(labels, load("vlm_geometry")),
        "slope_detail": slope_detail(),
        "repeat_results": repeats(labels),
        "audit": reports,
        "labels": labels,
        "scores": scores,
        "changes": changes,
        "subsets": balanced_sensitivity(y),
        "complexity": complexity(y, list(range(20))) + complexity(y, balanced_indices(y)),
    }
    for name, rows in outputs.items():
        write(OUT / (name + ".csv"), rows)
    return outputs


if __name__ == "__main__":
    main()
