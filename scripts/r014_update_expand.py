"""Post-design sensitivity to the set of admissible scenarios."""

from functools import lru_cache
from itertools import combinations
import numpy as np
from r014_update import BANK, read, write, library
from r014_crosscheck_sampling import forcing


def minimum_cover(masks, n):
    """Exact set cover. Every feasible schedule must cover the chosen unresolved pair."""
    candidates = {}
    for time, mask in masks.items():
        if mask:
            candidates.setdefault(mask, time)
    keep = [m for m in candidates if not any(m != x and m & x == m for x in candidates)]
    options = {1 << k: [m for m in keep if m & (1 << k)] for k in range(n)}
    if not all(options.values()):
        raise ValueError("Indistinguishable even on full grid")

    @lru_cache(None)
    def solve(todo):
        if not todo:
            return ()
        pivot = min((p for p in options if todo & p), key=lambda p: len(options[p]))
        branches = {todo & ~mask: mask for mask in options[pivot]}
        return min(
            (tuple(sorted((candidates[m],) + solve(left))) for left, m in branches.items()),
            key=lambda x: (len(x), x),
        )

    return solve((1 << n) - 1)


def expanded():
    rows = read("../lead/cases")
    if len(rows) != 64 or {int(r["id"]) for r in rows} != set(range(64)):
        raise ValueError("Incomplete design")
    _, labels = library()
    results = []
    witnesses = []
    for slope in (3, 6):
        valid = {
            int(r["gap"]): r["label"] for r in rows if int(r["slope"]) == slope and r["label"] != ""
        }
        if any(valid[g] != str(int(labels[slope, g] == "Yes")) for g in BANK):
            raise ValueError("Reference mismatch")
        waves = {g: forcing(3700 - g if g else -1000)[::10] for g in valid}
        proposed = [315] if slope == 3 else [180, 315]
        for error in (0, 5):
            pairs = [(a, b) for a, b in combinations(valid, 2) if valid[a] != valid[b]]
            d = np.stack([abs(waves[a] - waves[b]) for a, b in pairs])
            unresolved = d[:, ::100].max(axis=1) <= 2 * error + 1e-9
            sep = d[unresolved] > 2 * error + 1e-9
            masks = {
                10 * i: int.from_bytes(np.packbits(col, bitorder="little").tobytes(), "little")
                for i, col in enumerate(sep.T)
            }
            schedule = minimum_cover(masks, len(sep))
            if not sep[:, [t // 10 for t in schedule]].any(axis=1).all():
                raise ArithmeticError("Uncovered pair")
            failed = unresolved & (d[:, proposed].max(axis=1) <= 2 * error + 1e-9)
            for k in np.flatnonzero(failed):
                a, b = pairs[k]
                witnesses.append(
                    dict(
                        slope=slope,
                        error_mm=error,
                        gap_a=a,
                        gap_b=b,
                        label_a=valid[a],
                        label_b=valid[b],
                    )
                )
            results.append(
                dict(
                    slope=slope,
                    error_mm=error,
                    cases=len(valid),
                    opposite=len(pairs),
                    after_base=int(unresolved.sum()),
                    after_small_plan=int(failed.sum()),
                    minimum=len(schedule),
                    one_solution_ms="_".join(map(str, schedule)),
                )
            )
    return results, witnesses


if __name__ == "__main__":
    for name, rows in zip(("expanded", "collisions"), expanded()):
        write(name, rows)
