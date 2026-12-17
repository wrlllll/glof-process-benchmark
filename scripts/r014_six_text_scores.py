"""Score matched high/low amplitude representations on identical eligible items."""

from r014_six import BITS, OUT, load, write
from r014_six_text import prompts
from math import isfinite


def score(raw):
    rows = {
        (int(r["d"]), int(r["i"]), r["mode"], r["task"], r["order"]): float(r["yes_minus_no"])
        for r in raw
    }
    expected = {tuple(key) for *key, _ in prompts()}
    if set(rows) != expected or len(rows) != len(raw) or not all(map(isfinite, rows.values())):
        raise ValueError("Invalid text predictions")
    target = {(int(r["d"]), int(r["i"])): r for r in load("labels") if r["F"] == "180"}
    images = {
        (int(r["d"]), int(r["i"])): float(r["yes_minus_no"]) > 0
        for r in load("vlm_geometry") + load("vlm_repeat")
        if r["F"] == "180"
    }
    read = {
        (int(r["d"]), int(r["i"]), r["task"]): float(r["yes_minus_no"]) > 0
        for r in load("vlm")
        if r["task"] in ("first", "pair")
    }
    results = []
    for d in (6, 7):
        keep = [
            i for i in range(20) if target[d, i]["label"] != "" and target[d + 13, i]["label"] != ""
        ]
        for mode, order in [
            ("chart", "YN"),
            ("values", "YN"),
            ("values", "NY"),
            ("peaks", "YN"),
            ("peaks", "NY"),
        ]:

            def answer(i, t):
                if mode == "chart":
                    if t in ("first", "pair"):
                        return read[d, i, t]
                    return images[d if t == "before" else d + 13, i]
                return rows[d, i, mode, t, order] > 0

            count = dict(
                first=0,
                pair=0,
                yes_first=0,
                yes_pair=0,
                need_change=0,
                changed=0,
                before=0,
                after=0,
                yes_before=0,
                yes_after=0,
                correct_change=0,
                correct_keep=0,
                both=0,
            )
            for i in range(20):
                a, b = answer(i, "first"), answer(i, "pair")
                count["first"] += int(a == bool(BITS[i, 0]))
                count["pair"] += int(b == int(target[d, i]["pair"]))
                count["yes_first"] += int(a)
                count["yes_pair"] += int(b)
                if i not in keep:
                    continue
                p, q = answer(i, "before"), answer(i, "after")
                y, z = int(target[d, i]["label"]), int(target[d + 13, i]["label"])
                right = p == y and q == z
                count["need_change"] += int(y != z)
                count["changed"] += int(p != q)
                count["yes_before"] += int(p)
                count["yes_after"] += int(q)
                count["before"] += int(p == y)
                count["after"] += int(q == z)
                count["correct_change"] += int(right and y != z)
                count["correct_keep"] += int(right and y == z)
                count["both"] += int(right)
            results.append(dict(d=d, mode=mode, order=order, read_n=20, matched_n=len(keep), **count))
    return results


if __name__ == "__main__":
    write(OUT / "text_scores.csv", score(load("text")))
