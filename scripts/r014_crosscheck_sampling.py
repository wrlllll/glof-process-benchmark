"""Exploratory observation-only check. No solver output is interpolated."""

import numpy as np
from r014_crosscheck import save, read

PERIODS = (20, 50, 100, 200, 250, 300, 400, 500, 600, 800, 1000)


def forcing(first):
    # Milliseconds and millimetres. All samples include the two common later peaks.
    t = np.arange(6701)
    eta = np.zeros_like(t, dtype=float)
    for center in (first, 3700, 4100):
        d = t - center
        eta += np.where(abs(d) < 200, 40 * (1 + np.cos(2 * np.pi * d / 400)), 0.0)
    return eta


def diagnostic():
    cases = read("cases")
    for slope in ("3", "6"):
        selected = {r["gap"]: r["label"] for r in cases if r["slope"] == slope}
        if (selected["400"], selected["500"]) != ("1", "0"):
            raise ValueError("No opposing labels")
    a, b = forcing(3300), forcing(3200)
    rows = []
    for period in PERIODS:
        # r is a common clock offset, with all phase positions on a 1 ms lattice.
        # At each sample the two height errors may vary independently within +/- e.
        # Overlap for the full record iff the maximum separation is at most 2e.
        delta = abs(a - b)
        sep = np.zeros(period)
        np.maximum.at(sep, np.arange(len(delta)) % period, delta)
        rows.append(
            dict(
                period_ms=period,
                phases=period,
                min_separation_mm=sep.min(),
                max_separation_mm=sep.max(),
                **{
                    f"overlap_{e}mm": int(np.count_nonzero(sep <= 2 * e + 1e-10))
                    for e in (0, 1, 5, 10)
                },
            )
        )
    return rows


if __name__ == "__main__":
    save("sampling", diagnostic())
