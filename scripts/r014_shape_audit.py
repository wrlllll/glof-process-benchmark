"""Score the locked four-case patterns and pulse removal controls separately."""

from collections import defaultdict
from itertools import product
import numpy as np

from r014_shape import OUT, HEIGHTS, TIMING, check_design, design, load, write

LOCK = "bff497cd5a7773ae06295d168c580063908c8196cebca9bbd5c703c78d87ef11"
MAIN = (("early", 3), ("late", 3), ("early", 6), ("late", 6))
PAIRS = {"order3": (0, 1), "order6": (2, 3), "slope_early": (0, 2), "slope_late": (1, 3)}
REMOVE = {
    "time_shift": ("pair_early", "pair_late"),
    "add_last": ("pair_early", "early"),
    "add_first": ("pair_late", "late"),
    "add_second": ("single", "pair_early"),
}


def validated(rows, n, scale, expected=None):
    if expected is None:
        expected = [r for r in design() if n != 1600 or r["width"] == r["gap"] == 400]
    if len(rows) != len(expected):
        raise ValueError("Incomplete grid")
    groups = defaultdict(list)
    mapping = {}
    for r, base in zip(rows, expected):
        if any(str(v) != r[k] for k, v in dict(**base, n=n, scale=scale).items()):
            raise ValueError("Mismatched inputs or duplicate rows")
        values = {k: float(r[k]) for k in ("net", "peak", "pre", "cfl", "error", "edge", "volume")}
        if not all(np.isfinite(v) and v >= 0 for v in values.values()) or not (
            0 < values["cfl"] < 0.5 and values["error"] < 1.0e-10 and values["net"] > 0
        ):
            raise ValueError("Invalid numerical record")
        first = r["first_end_s"]
        if (first != "") != (max(values["pre"], values["peak"]) > 0.1):
            raise ValueError("Onset and threshold disagree")
        if first != "" and not (
            0 < float(first) <= 14 and (float(first) <= 6.7) == (values["pre"] > 0.1)
        ):
            raise ValueError("Invalid onset")
        values["first_end_s"] = first
        count = 3 if r["mode"] in ("early", "late") else (1 if r["mode"] == "single" else 2)
        groups[(base["height"], base["width"])].append(values["net"] / count)
        mapping[base["id"]] = values
    if any(np.ptp(g) > 1e-11 for g in groups.values()):
        raise ValueError("Inconsistent volume per incident pulse")
    return mapping


def classify(records):
    flags = [int(r["peak"] > 0.1) for r in records]
    reasons = []
    if any(r["edge"] > 0 for r in records):
        reasons.append("edge")
    if any(r["pre"] > 0 for r in records):
        reasons.append("pre")
    if len(set(flags)) > 1:
        reasons.append("flip")
    margin = min(abs(r["peak"] - 0.1) for r in records)
    if margin < 0.05:
        reasons.append("margin")
    return dict(
        pattern="".join(map(str, flags)),
        margin=margin,
        reason="+".join(reasons),
        label="" if reasons else flags[0],
    )


def make_cases(extra):
    if check_design() != LOCK:
        raise ValueError("Input list differs from original manifest")
    grids = [
        validated(load(f"grid_{n}_{s}"), n, s) for n, s in ((200, 1), (400, 1), (800, 1), (400, 2))
    ]
    refined = validated(load("grid_1600_1"), 1600, 1) if extra else {}
    cases = {}
    for row in design():
        i = row["id"]
        data = [grid[i] for grid in grids]
        fine = data[2]
        status = classify(data)
        more = refined.get(i)
        full = classify(data + [more]) if more else None
        lead = "" if not fine["first_end_s"] else round(float(fine["first_end_s"]) - 6.7, 8)
        record = dict(
            **row,
            **status,
            q200=data[0]["peak"],
            q400=data[1]["peak"],
            q800=fine["peak"],
            half=data[-1]["peak"],
            vol800=fine["volume"],
            lead800=lead,
            q1600=more["peak"] if more else "",
            reason_extra=full["reason"] if full else "untested",
            label_extra=full["label"] if full else "",
        )
        cases[tuple(row[k] for k in ("height", "width", "gap", "mode", "slope"))] = record
    return cases


def code(rows, field):
    return "".join(str(r[field]) if r[field] != "" else "?" for r in rows)


def comparisons(cases, extra):
    quartets, pairs = [], []
    for a, (w, g) in product(HEIGHTS, TIMING):
        four = [cases[a, w, g, m, s] for m, s in MAIN]
        pattern = code(four, "label")
        base = dict(height=a, width=w, gap=g, anchor=int((a, w, g) == (80, 400, 400)))
        quartets.append(
            dict(
                **base,
                pattern=pattern,
                eligible=int("?" not in pattern),
                repeats=int(pattern == "1110") if "?" not in pattern else "",
                pattern_extra=code(four, "label_extra") if extra and w == g == 400 else "",
            )
        )
        for kind, (i, j) in PAIRS.items():
            p = code([four[i], four[j]], "label")
            pairs.append(
                dict(
                    **base,
                    kind=kind,
                    pattern=p,
                    eligible=int("?" not in p),
                    change=int(p[0] != p[1]) if "?" not in p else "",
                )
            )
    removals = []
    for a, slope in product(HEIGHTS, (3, 6)):
        for kind, modes in REMOVE.items():
            rows = [cases[a, 400, 400, m, slope] for m in modes]
            x, y = rows
            removals.append(
                dict(
                    height=a,
                    slope=slope,
                    kind=kind,
                    pattern=code(rows, "label"),
                    pattern_extra=code(rows, "label_extra") if extra else "",
                    before800=x["q800"],
                    after800=y["q800"],
                    before1600=x["q1600"],
                    after1600=y["q1600"],
                    delta_volume800=y["vol800"] - x["vol800"],
                )
            )
    return quartets, pairs, removals


def audit(extra=True):
    cases = make_cases(extra)
    quartets, pairs, removals = comparisons(cases, extra)
    stats = []
    for kind in PAIRS:
        for pool in ("all", "new"):
            subset = [p for p in pairs if p["kind"] == kind and (pool == "all" or not p["anchor"])]
            counts = {p: sum(r["pattern"] == p for r in subset) for p in ("00", "01", "10", "11")}
            valid = sum(counts.values())
            stats.append(
                dict(
                    kind=kind,
                    pool=pool,
                    total=len(subset),
                    eligible=valid,
                    excluded=len(subset) - valid,
                    keep=counts["00"] + counts["11"],
                    fall=counts["10"],
                    rise=counts["01"],
                )
            )
    return dict(
        cases=list(cases.values()), quartets=quartets, pairs=pairs, removals=removals, summary=stats
    )


def followup_rows(quartets):
    selected = {(r["height"], r["width"], r["gap"]) for r in quartets if r["pattern"] == "0010"}
    return [r for r in design() if (r["height"], r["width"], r["gap"]) in selected]


def explore(data):
    selected = followup_rows(data["quartets"])
    extra = validated(load("explore_1600"), 1600, 1, selected)
    output = []
    for r in selected:
        base = data["cases"][r["id"]]
        check = classify([extra[r["id"]]])
        output.append(
            dict(
                **r,
                main=base["label"],
                q800=base["q800"],
                q1600=extra[r["id"]]["peak"],
                label=check["label"],
                retained=int(base["label"] == check["label"]),
            )
        )
    return output


# Chosen after the 0.625 mm check: two surviving 0010 groups, plus the
# 80 mm comparison used for the direction diagnostic at slope 6.
SPOT_IDS = (34, 35, 36, 37, 68, 69, 70, 71, 52, 54)


def spot_rows():
    return [r for r in design() if r["id"] in SPOT_IDS]


def spot_scores(data):
    fine = validated(load("spot_3200"), 3200, 1, spot_rows())
    prior = {r["id"]: r for r in data["explore"]}
    output = []
    for row in spot_rows():
        i = row["id"]
        base = data["cases"][i]
        q1600 = prior[i]["q1600"] if i in prior else base["q1600"]
        status = classify([fine[i]])
        output.append(
            dict(
                **row,
                main=base["label"],
                q1600=q1600,
                q3200=fine[i]["peak"],
                fine_label=status["label"],
                reason=status["reason"],
                retained=int(base["label"] == status["label"] and base["label"] != ""),
            )
        )
    return output


if __name__ == "__main__":
    from argparse import ArgumentParser

    parser = ArgumentParser()
    parser.add_argument("--explore", action="store_true")
    parser.add_argument("--spot", action="store_true")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    data = audit()
    if args.explore:
        from concurrent.futures import ThreadPoolExecutor
        from r014_shape import run

        with ThreadPoolExecutor(args.workers) as pool:
            write(
                OUT / "explore_1600.csv",
                list(pool.map(run, [(r, 1600, 1) for r in followup_rows(data["quartets"])])),
            )
    if (OUT / "explore_1600.csv").exists():
        data["explore"] = explore(data)
    if args.spot:
        from concurrent.futures import ThreadPoolExecutor
        from r014_shape import run

        with ThreadPoolExecutor(args.workers) as pool:
            write(OUT / "spot_3200.csv", list(pool.map(run, [(r, 3200, 1) for r in spot_rows()])))
    if (OUT / "spot_3200.csv").exists():
        data["spot"] = spot_scores(data)
    for name, rows in data.items():
        write(OUT / (name + ".csv"), rows)
