"""Development-only ablations. No model or cutoff selected on these scores."""
import csv
from argparse import ArgumentParser
from pathlib import Path

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from r014_prefixes import DEST, TIMES, records
from r014_transfer import GEOM, incident

SPLITS = ('geometry', 'wave', 'both')
MODELS = ('logistic', 'forest')


def features(ids, path):
    with np.load(path, allow_pickle=False) as data:
        np.testing.assert_array_equal(ids, data['ids'])
        np.testing.assert_array_equal(TIMES, data['times'])
        h = data['height_mm'].astype(float)
    if h.shape != (len(ids), 4, 240) or np.isinf(h).any():
        raise ValueError('Malformed prefix')
    geometry = np.array([[f, *GEOM[g]] for g, w, f, o in ids])
    signal = np.array([incident(w, o) for g, w, f, o in ids])
    # Provide dry masks explicitly; zero elevation does not mean dry.
    z = np.concatenate([np.nan_to_num(h), np.isnan(h)], axis=2)
    last = z[:, -1]
    history = z.reshape(len(ids), -1)
    arms = dict(static=geometry, single=signal[:, 20:21], unordered=np.sort(signal),
                ordered=signal, last=last, repeated=np.tile(last, (1, 4)),
                history=history, full=np.column_stack([history, signal]))
    return {k: np.column_stack([geometry, x]) if k != 'static' else geometry
            for k, x in arms.items()}


def folds(ids, split):
    if split not in SPLITS:
        raise ValueError(split)
    g, w = ids[:, 0], ids[:, 1]
    for i in (range(8) if split != 'wave' else [None]):
        for j in (range(3) if split != 'geometry' else [None]):
            train = ((g != i) if i is not None else np.ones(len(g), bool))
            test = ~train if i is not None else np.ones(len(g), bool)
            if j is not None:
                train = train & (w != j)
                test = test & (w == j)
            yield train, test


def predict(x, ids, y, split, model):
    result = np.full(len(y), np.nan)
    for train, test in folds(ids, split):
        assert not np.any(train & test) and np.isnan(result[test]).all()
        if model == 'forest':
            clf = RandomForestClassifier(n_estimators=96, min_samples_leaf=2,
                                         random_state=1404, n_jobs=1, max_features='sqrt')
        elif model == 'logistic':
            clf = make_pipeline(StandardScaler(), LogisticRegression(
                C=.1, solver='liblinear', random_state=1404, max_iter=2000))
        else:
            raise ValueError(model)
        clf.fit(x[train], y[train])
        result[test] = clf.predict_proba(x[test])[:, 1]
    if not np.isfinite(result).all():
        raise ValueError('Missing predictions')
    return result


def metrics(y, p):
    correct = (p >= .5) == y
    mixed = y[::2] != y[1::2]
    both = correct.reshape(-1, 2).all(axis=1)
    return dict(correct=int(correct.sum()), mixed=int(both[mixed].sum()),
                same=int(both[~mixed].sum()), brier=round(float(np.mean((p-y)**2)), 7))


def write(path, rows):
    with path.open('w', newline='', encoding='utf8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def evaluate(dest):
    ids, peak = records()
    y = peak > .1
    arms = features(ids, dest/'prefixes.npz')
    summary, predictions, per_group = [], [], []
    for model in MODELS:
        for split in SPLITS:
            pred = {}
            for name, x in arms.items():
                p = predict(x, ids, y, split, model)
                pred[name] = p
                tag = dict(model=model, split=split, arm=name)
                summary.append(dict(**tag, **metrics(y, p)))
                for _, test in folds(ids, split):
                    g, w = ids[test][0, :2]
                    per_group.append(dict(**tag, g=g if split!='wave' else '',
                        w=w if split!='geometry' else '', n=int(test.sum()),
                        **metrics(y[test], p[test])))
            for i, (g,w,f,o) in enumerate(ids):
                predictions.append(dict(model=model, split=split, g=g, w=w,
                    F_mm=f, order=o, target=int(y[i]), **{k:v[i] for k,v in pred.items()}))
            print(model, split, flush=True)
    write(dest/'predictions.csv', predictions)
    write(dest/'scores.csv', summary)
    write(dest/'folds.csv', per_group)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--dir', type=Path, default=DEST)
    args = parser.parse_args()
    with threadpool_limits(limits=1):
        evaluate(args.dir)
