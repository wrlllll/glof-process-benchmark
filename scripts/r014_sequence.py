"""Grouped, paired overtopping classification on 68 inlet readings and four static features."""

import argparse
from pathlib import Path
import numpy as np
from r014_history import folds, metrics, SPLITS
from r014_prefixes import records
from r014_refine_controls import refined
from r014_transfer import GEOM, incident
from r014_gpt import OUT, save, load

MODELS = ("lstm", "transformer", "patchtst")
SEEDS = (1404, 1405, 1406)
EPOCHS = 60


def dataset():
    ids, peaks = records()
    waves = np.array([incident(w, o) for w in range(3) for o in range(2)], np.float32)
    geometry = np.array([[f, *GEOM[g]] for g, w, f, o in ids], np.float32)
    index = ids[:, 1] * 2 + ids[:, 3]
    if waves.shape != (6, 68) or not np.isfinite(waves).all():
        raise ValueError("Malformed inlet")
    return ids, waves, geometry, index, peaks > 0.1


def normalize(x, train):
    mu = x[train].mean(axis=0, dtype=np.float64)
    sd = x[train].std(axis=0, dtype=np.float64)
    sd = np.where(sd < 1e-8, 1.0, sd)
    return ((x - mu) / sd).astype(np.float32), mu, sd


def fit(name, seed, waves, geom, index, y, train, test, save_path=None):
    import torch
    from torch import nn
    from r014_sequence_net import Classifier

    if np.any(train & test) or not train.any() or not test.any():
        raise ValueError("Invalid split")
    torch.manual_seed(seed)
    x, mu, sd = normalize(geom, train)
    values = waves[index[train]]
    center = float(values.mean(dtype=np.float64))
    scale = float(values.std(dtype=np.float64))
    if scale <= 0:
        raise ValueError("Degenerate training inputs")
    signal = torch.tensor((waves - center) / scale, dtype=torch.float32)
    net = Classifier(name)
    optimizer = torch.optim.AdamW(net.parameters(), lr=0.003, weight_decay=0.01)
    loss_fn = nn.BCEWithLogitsLoss()

    # The same wave occurs at many geometries. Encode it once, accumulate every case gradient.
    def batch(mask):
        unique, inverse = np.unique(index[mask], return_inverse=True)
        return signal[unique], torch.as_tensor(inverse, dtype=torch.long), torch.tensor(x[mask])

    inputs = batch(train)
    target = torch.tensor(y[train], dtype=torch.float32)
    net.train()
    for _ in range(EPOCHS):
        optimizer.zero_grad(set_to_none=True)
        loss = loss_fn(net(*inputs), target)
        loss.backward()
        nn.utils.clip_grad_norm_(net.parameters(), 1.0, error_if_nonfinite=True)
        optimizer.step()
    net.eval()
    with torch.inference_mode():
        pred = net(*batch(test)).sigmoid().numpy()
    if save_path:
        save_path.parent.mkdir(exist_ok=True, parents=True)
        torch.save(
            dict(
                name=name,
                seed=seed,
                state=net.state_dict(),
                center=center,
                scale=scale,
                mean=mu.tolist(),
                std=sd.tolist(),
                test_indices=np.flatnonzero(test).tolist(),
            ),
            save_path,
        )
    return pred


def train_all(dest, weights):
    import torch

    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    ids, waves, geom, index, y = dataset()
    for name in MODELS:
        result = []
        for split in SPLITS:
            values = np.full((len(SEEDS), len(ids)), np.nan)
            held = np.full(len(ids), -1)
            for k, (train, test) in enumerate(folds(ids, split)):
                if (held[test] != -1).any():
                    raise ValueError("Repeated test row")
                held[test] = k
                for j, seed in enumerate(SEEDS):
                    path = weights / f"{name}_{split}_{k}_{seed}.pt" if weights else None
                    values[j, test] = fit(name, seed, waves, geom, index, y, train, test, path)
            if not np.isfinite(values).all():
                raise ValueError("Missing predictions")
            for i, (g, w, f, o) in enumerate(ids):
                result.append(
                    dict(
                        split=split,
                        fold=held[i],
                        g=g,
                        w=w,
                        F_mm=f,
                        order=o,
                        **{f"p{s}": format(values[j, i], ".9g") for j, s in enumerate(SEEDS)},
                    )
                )
            print(name, split, flush=True)
        save(dest / f"{name}.csv", result)


def report(dest):
    ids, _, _, _, y = dataset()
    fine = refined() > 0.1
    rows = []
    for name in MODELS:
        data = load(dest / f"{name}.csv")
        if len(data) != len(ids) * len(SPLITS):
            raise ValueError("Incomplete run")
        for split in SPLITS:
            block = [r for r in data if r["split"] == split]
            np.testing.assert_array_equal(
                ids, [[int(r[k]) for k in ("g", "w", "F_mm", "order")] for r in block]
            )
            for k, (train, test) in enumerate(folds(ids, split)):
                np.testing.assert_array_equal(test, [int(r["fold"]) == k for r in block])
            values = np.array([[float(r[f"p{s}"]) for r in block] for s in SEEDS])
            if not np.isfinite(values).all() or values.min() < 0 or values.max() > 1:
                raise ValueError("Invalid probability")
            for seed, p in zip((*SEEDS, "mean"), [*values, values.mean(axis=0)]):
                for grid, labels in [("5mm", y), ("2.5mm", fine)]:
                    positive = labels.astype(bool)
                    mixed = int(np.sum(labels[::2] != labels[1::2]))
                    rows.append(
                        dict(
                            model=name,
                            split=split,
                            seed=seed,
                            grid=grid,
                            n=len(p),
                            positive=int(positive.sum()),
                            mixed_pairs=mixed,
                            tp=int(np.sum(positive & (p >= 0.5))),
                            tn=int(np.sum(~positive & (p < 0.5))),
                            **metrics(labels, p),
                        )
                    )
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--train", action="store_true")
    p.add_argument("--weights", type=Path)
    p.add_argument("--dest", type=Path, default=OUT)
    a = p.parse_args()
    if a.train:
        train_all(a.dest, a.weights)
    save(a.dest / "sequence_scores.csv", report(a.dest))
