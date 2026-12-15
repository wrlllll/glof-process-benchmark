"""Reconstruct 4 × 240 visible heights for each of the 720 coarse-grid runs."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import csv

import numpy as np

from r014_order import H, solve
from r014_transfer import OUT, GEOM, WAVES, FBS

DEST = OUT.parent / 'history'
FIELDS = ('g', 'w', 'F_mm', 'order')
TIMES = (2.4, 4., 5.6, 6.7)


def records():
    with (OUT / 'all.csv').open(encoding='utf8') as fh:
        rows = list(csv.DictReader(fh))
    ids = np.array([[int(row[k]) for k in FIELDS] for row in rows])
    expected = [(g, w, f, o) for g in range(8) for w in range(3) for f in FBS for o in (0, 1)]
    np.testing.assert_array_equal(ids, expected)
    if any(float(r['dx']) != .005 or float(r['pre_peak']) != 0 for r in rows):
        raise ValueError('Invalid reference or event before cutoff')
    return ids, np.array([float(row['peak_Lsm']) for row in rows])


def reconstruct(job):
    (g, w, freeboard, order), expected = job
    slope, crest, sill = GEOM[g]
    lead, a, b, c, finish = WAVES[w]
    if order:
        a, c = c, a
    dx, steps = .005, 1200
    fb = float(freeboard) * .001
    h = np.full((4, 4800), np.nan)
    peak, _, _, cfl, mass, _, _, boundary, log = solve(
        a, 1.2, b, 1.4, 1.4, fb, dx, steps, slope, 12., True, c, 14,
        crest, sill, True, lead, finish, h)
    if (abs(peak-expected) > 1e-8 or not np.isfinite(h).all() or cfl >= .5
            or mass > 1e-10 or boundary != 0 or max(log[:8040, 3]) != 0
            or abs(max(log[8040:, 3])-expected) > 1e-8):
        raise ValueError(f'Reference mismatch {job}')
    x = (np.arange(2400) + .5) * dx - 12.
    bed = np.clip(H + fb + x / slope, 0, H + fb)
    if sill:
        mask = abs(x + 7.) < 2.
        bed[mask] = sill * (1 + np.cos(np.pi*(x[mask]+7.)/2)) / 2
    depth = h[:, :2400]
    eta = np.where(depth > 1e-6, depth + bed - H, np.nan)
    return np.round((1000*eta).reshape(4, 240, 10).mean(axis=2), 1)


def build(workers, path):
    ids, peaks = records()
    with ThreadPoolExecutor(workers) as pool:
        frames = []
        for values in pool.map(reconstruct, zip(ids, peaks)):
            frames.append(values)
            if len(frames) % 60 == 0:
                print('Verified', len(frames), flush=True)
    path.parent.mkdir(exist_ok=True, parents=True)
    np.savez_compressed(path, ids=ids, times=TIMES, height_mm=np.asarray(frames, dtype='float32'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--output', type=Path, default=DEST/'prefixes.npz')
    args = parser.parse_args()
    build(args.workers, args.output)
