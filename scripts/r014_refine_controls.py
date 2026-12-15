"""Complete the 2.5 mm factorial by simulating both sides of the 266 controls."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import csv

import numpy as np

from r014_prefixes import DEST, FIELDS, records
from r014_transfer import OUT, case


def rerun(job):
    return case((*map(int, job), .0025))


def check(rows, expected):
    np.testing.assert_array_equal([[int(r[k]) for k in FIELDS] for r in rows], expected)
    for r in rows:
        if not (float(r['dx']) == .0025 and float(r['mass_error']) < 1e-10
                and float(r['cfl']) < .5 and float(r['pre_peak']) == 0.
                and float(r['boundary_h']) == 0. and np.isfinite(float(r['peak_Lsm']))):
            raise ValueError('Invalid numerical reference')


def same_mask(y):
    return np.repeat(y[::2] == y[1::2], 2)


def build(workers):
    ids, peak = records()
    controls = ids[same_mask(peak > .1)]
    rows = []
    with ThreadPoolExecutor(workers) as pool:
        for row in pool.map(rerun, controls):
            rows.append(row)
            if len(rows) % 50 == 0:
                print(len(rows), flush=True)
    check(rows, controls)
    DEST.mkdir(parents=True, exist_ok=True)
    with (DEST/'controls_400.csv').open('w', encoding='utf8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def refined():
    ids, peak = records()
    mask = same_mask(peak > .1)
    result = np.empty(len(ids))
    for path, subset in [(OUT/'refine_400.csv', ~mask), (DEST/'controls_400.csv', mask)]:
        with path.open(encoding='utf8') as f:
            rows = list(csv.DictReader(f))
        check(rows, ids[subset])
        result[subset] = [float(r['peak_Lsm']) for r in rows]
    return result


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    build(args.workers)
    print('Verified', len(refined()))
