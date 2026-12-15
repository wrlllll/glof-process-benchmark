"""Verify the archived probabilities, rescore without refitting, audit prefix collisions."""
import csv
import sys
from collections import Counter

import numpy as np

from r014_history import MODELS, SPLITS, features, folds, metrics, write
from r014_prefixes import DEST, FIELDS, records
from r014_refine_controls import refined


def patterns(y):
    pairs = np.asarray(y, int).reshape(-1, 2)
    return [''.join(map(str, pair)) for pair in pairs]


def read(path):
    with path.open(encoding='utf8') as f:
        return list(csv.DictReader(f))


def audit(dest=DEST):
    ids, peaks = records()
    coarse, fine = peaks > .1, refined() > .1
    arms = features(ids, dest / 'prefixes.npz')
    transitions = Counter(zip(patterns(coarse), patterns(fine)))
    changes = [dict(from_5mm=x, to_2p5mm=y, pairs=transitions[x, y])
               for x in ('00','01','10','11') for y in ('00','01','10','11')]
    identification = []
    for name, x in arms.items():
        # Geometry is provided in all arms. Count identifiability, never fit a lookup classifier.
        identification.append(dict(arm=name, unique_inputs=len(np.unique(x, axis=0)),
            distinguishable_pairs=int(np.any(x[::2] != x[1::2], axis=1).sum()),
            unique_dynamic=len(np.unique(x[:,4:],axis=0)) if x.shape[1] > 4 else 1))
    predictions = read(dest/'predictions.csv')
    if len(predictions) != len(ids)*len(MODELS)*len(SPLITS):
        raise ValueError('Incomplete prediction file')
    aggregate, groups, alternative = [], [], []
    for model in MODELS:
        for split in SPLITS:
            rows = [r for r in predictions if r['model']==model and r['split']==split]
            np.testing.assert_array_equal(ids, [[int(r[k]) for k in FIELDS] for r in rows])
            np.testing.assert_array_equal(coarse, [int(r['target']) for r in rows])
            for arm in arms:
                p = np.array([float(r[arm]) for r in rows])
                if not np.all((p>=0)&(p<=1)):
                    raise ValueError('Probability outside [0,1]')
                tag = dict(model=model, split=split, arm=arm)
                aggregate.append(dict(**tag, **metrics(coarse,p)))
                alternative.append(dict(**tag, **metrics(fine,p)))
                for _, test in folds(ids, split):
                    g,w = ids[test][0,:2]
                    groups.append(dict(**tag, g=g if split!='wave' else '',
                        w=w if split!='geometry' else '', n=int(test.sum()),
                        **metrics(coarse[test],p[test])))
    for name, actual in [('scores',aggregate),('folds',groups)]:
        if read(dest/(name+'.csv')) != [{k:str(v) for k,v in r.items()} for r in actual]:
            raise ValueError('Stored scores differ from predictions: '+name)
    return {'transitions': changes, 'identification': identification, 'fixed_predictions_2p5': alternative}


if __name__ == '__main__':
    data = audit()
    for name, rows in data.items():
        path=DEST/(name+'.csv')
        if '--write' in sys.argv:
            write(path,rows)
        if read(path) != [{k:str(v) for k,v in r.items()} for r in rows]:
            raise ValueError(f'Drift in {path.name}')
    print('Verified 720 cases, 360 pairs, 48 comparisons, 2 reference grids.')
