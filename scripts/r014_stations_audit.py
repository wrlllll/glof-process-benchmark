"""A finite-library separability check. No output variable is a station feature."""

import numpy as np
from itertools import combinations
from r014_stations import read, save, cases, LEVELS, SITES, FIELDS
from r014_crosscheck_sampling import forcing


def assemble():
    base = cases()
    checks = []
    arrays = []
    for n, o in LEVELS:
        fields = read(f"fields_{n}_{o}")
        for row, b in zip(fields, base, strict=True):
            if any(row[k] != b[k] for k in ("id", "slope", "gap")) or (
                int(row["n"]),
                int(row["order"]),
            ) != (n, o):
                raise ValueError("Wrong station record")
            if not (
                0 <= float(row["error"]) < 1e-10
                and 0 < float(row["cfl"]) <= 0.5
                and abs(float(row["net"]) - (3 if int(b["gap"]) else 2) * 0.0314249690159134) < 1e-10
            ):
                raise ValueError("Run quality")
        arrays.append([[float(row[k]) for k in FIELDS] for row in fields])
    data = np.array(arrays).transpose(1, 0, 2).reshape(len(base), len(LEVELS), 6, 4, 2)
    if not np.isfinite(data).all():
        raise ValueError("Invalid station")
    peaks = np.array([[float(r["peak"]) for r in read(f"fields_{n}_{o}")] for n, o in LEVELS]).T
    if not np.isfinite(peaks).all() or peaks.min() < 0:
        raise ValueError("Invalid peak")
    for b, values in zip(base, peaks):
        same = int(np.all((values > 0.1) == int(b["label"])))
        margin = min(abs(values - 0.1))
        checks.append(
            dict(
                id=b["id"],
                slope=b["slope"],
                gap=b["gap"],
                label=b["label"],
                same=same,
                margin=margin,
                keep=int(same and margin >= 0.05),
            )
        )
    return checks, data


def analyze():
    base, data = assemble()
    inlet = np.stack(
        [forcing(3700 - int(b["gap"]) if int(b["gap"]) else -1000)[250:6001:250] for b in base]
    )
    stats = []
    details = []
    for slope in (3, 6):
        ids = [i for i, b in enumerate(base) if int(b["slope"]) == slope]
        pairs = [(i, j) for i, j in combinations(ids, 2) if base[i]["label"] != base[j]["label"]]
        a, b = np.array(pairs).T
        retained = np.array([bool(base[i]["keep"] and base[j]["keep"]) for i, j in pairs])
        # pair, method on side A, method on side B, time, site, channel
        diff = abs(data[a, None, :, :, :, :] - data[b, :, None, :, :, :])
        dx = abs(inlet[a] - inlet[b])
        whole = dx[:, 3::4]

        def measure(view, end, sep, inc, readings):
            # Preserve a fixed method over the complete trajectory within each case.
            if sep is None:
                d = inc
                ref = inc
            else:
                grid = sep.max(axis=tuple(range(3, sep.ndim)))
                d = np.maximum(inc, grid.min(axis=(1, 2)))
                ref = np.maximum(inc, grid[:, -1, -1])
            for e in (0, 5):
                for panel, mask in [("all", np.ones(len(a), bool)), ("retained", retained)]:
                    stats.append(
                        dict(
                            slope=slope,
                            panel=panel,
                            error=e,
                            end=end,
                            view=view,
                            readings=readings,
                            pairs=int(mask.sum()),
                            unresolved=int(np.sum(mask & (d <= 2 * e + 1e-9))),
                            fine_only=int(np.sum(mask & (ref <= 2 * e + 1e-9))),
                        )
                    )
            if end == 6:
                for k, (i, j) in enumerate(pairs):
                    details.append(
                        dict(
                            slope=slope,
                            view=view,
                            a=base[i]["id"],
                            b=base[j]["id"],
                            retained=int(retained[k]),
                            distance=d[k],
                            fine=ref[k],
                            ambiguous5=int(d[k] <= 10 + 1e-9),
                        )
                    )

        for end in range(1, 7):
            inc = whole[:, :end].max(axis=1)
            measure("inlet", end, None, inc, end)
            measure("quarter", end, None, dx[:, : 4 * end].max(axis=1), 4 * end)
            for ch, k in [("h", slice(0, 1)), ("q", slice(1, 2)), ("hq", slice(None))]:
                part = diff[:, :, :, :end, :, k]
                size = part.shape[-1]
                measure(ch, end, part, inc, end + 4 * size * end)
                measure(ch + "_last", end, part[:, :, :, -1:], inc, end + 4 * size)
                for idx, x in enumerate(SITES):
                    measure(ch + str(x), end, part[:, :, :, :, idx : idx + 1], inc, end + size * end)
    return base, stats, details


if __name__ == "__main__":
    for name, rows in zip(("quality", "summary", "pairs"), analyze()):
        save(name, rows)
