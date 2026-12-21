"""Exploratory timing and equal-budget comparisons after the whole-second analysis."""

from itertools import combinations
import numpy as np
from r014_stations import SITES, LEVELS, read, save
from r014_stations_audit import assemble
from r014_crosscheck_sampling import forcing


def histories(base, original):
    arrays = []
    for k, (n, o) in enumerate(LEVELS):
        rows = read(f"history_{n}_{o}")
        if len(rows) != 120 * len(base):
            raise ValueError("Length mismatch")
        for j, r in enumerate(rows):
            if r["id"] != base[j // 120]["id"] or int(r["ms"]) != (j % 120 + 1) * 50:
                raise ValueError("Timestamp mismatch")
        fields = [f"{c}{x}" for x in SITES for c in "hq"]
        data = np.array([[float(r[f]) for f in fields] for r in rows]).reshape(len(base), 120, 4, 2)
        if not np.isfinite(data).all():
            raise ValueError("Invalid history")
        np.testing.assert_allclose(data[:, 19::20], original[:, k], atol=1e-8, rtol=0)
        arrays.append(data)
    return np.stack(arrays, axis=1)


def phases():
    base, original = assemble()
    data = histories(base, original)
    inlet = np.stack(
        [forcing(3700 - int(r["gap"]) if int(r["gap"]) else -1000)[50:6001:50] for r in base]
    )
    results = []
    for slope in (3, 6):
        valid = [i for i, r in enumerate(base) if r["keep"] and int(r["slope"]) == slope]
        a, b = np.array(
            [(i, j) for i, j in combinations(valid, 2) if base[i]["label"] != base[j]["label"]]
        ).T
        dx = abs(inlet[a] - inlet[b])
        for shift in range(20):
            # Equivalent offsets repeat every 200 ms on the dense inlet series.
            pick = np.arange(19 - shift, 120, 20)
            fast = np.arange(3 - shift % 4, 120, 4)
            assert len(pick) == 6 and len(fast) == 30 and set(pick) <= set(fast)
            basic = dx[:, pick].max(axis=1)
            dense = dx[:, fast].max(axis=1)
            candidates = data[:, :, pick]
            dif = abs(candidates[a, :, None] - candidates[b, None, :])
            water = dif[..., 0].max(axis=(3, 4))
            flow = dif[..., 1].max(axis=(3, 4))

            def count(x):
                return int(np.count_nonzero(x <= 10 + 1e-9))

            def unresolved(x):
                return count(np.maximum(basic, x.min(axis=(1, 2))))

            wmask = (basic <= 10 + 1e-9) & (water.min(axis=(1, 2)) <= 10 + 1e-9)
            imask = dense <= 10 + 1e-9
            results.append(
                dict(
                    slope=slope,
                    advance_ms=shift * 50,
                    first_ms=1000 - shift * 50,
                    fast_first_ms=200 - shift % 4 * 50,
                    pairs=len(a),
                    base=count(basic),
                    inlet30=count(dense),
                    water30=unresolved(water),
                    flow30=unresolved(flow),
                    both54=unresolved(np.maximum(water, flow)),
                    both54_q10=unresolved(np.maximum(water, flow / 2)),
                    both54_q20=unresolved(np.maximum(water, flow / 4)),
                    common=int((wmask & imask).sum()),
                    water_last=unresolved(dif[:, :, :, -1, :, 0].max(axis=-1)),
                )
            )
    return results


if __name__ == "__main__":
    save("phase", phases())
