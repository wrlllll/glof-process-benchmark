"""CPU inference and full out-of-fold replay. Checkpoints are always loaded weights-only."""

import argparse, json
from pathlib import Path
import numpy as np
import torch
from r014_sequence_net import Classifier
from r014_sequence import dataset, MODELS, SPLITS, SEEDS, folds, load, OUT

GEOMETRY = ("freeboard_mm", "horizontal_per_vertical", "crest_m", "sill_m")


def restore(path):
    state = torch.load(path, map_location="cpu", weights_only=True)
    net = Classifier(state["name"])
    net.load_state_dict(state["state"], strict=True)
    return net.eval(), state


def predict(net, state, waves, geom):
    if (
        waves.ndim != 2
        or waves.shape[1] != 68
        or geom.shape != (len(waves), 4)
        or not np.isfinite(waves).all()
        or not np.isfinite(geom).all()
    ):
        raise ValueError("Expected 68 finite samples and four geometry values per case")
    unique, index = np.unique(np.asarray(waves, dtype=np.float32), axis=0, return_inverse=True)
    x = (unique - state["center"]) / state["scale"]
    z = (geom - np.array(state["mean"])) / np.array(state["std"])
    with torch.inference_mode():
        return (
            net(
                torch.tensor(x, dtype=torch.float32),
                torch.tensor(index.reshape(-1), dtype=torch.long),
                torch.tensor(z, dtype=torch.float32),
            )
            .sigmoid()
            .numpy()
        )


def replay(folder, dest=OUT):
    ids, waves, geom, index, _ = dataset()
    count = 0
    for name in MODELS:
        rows = load(dest / (name + ".csv"))
        for split in SPLITS:
            part = [r for r in rows if r["split"] == split]
            for k, (_, test) in enumerate(folds(ids, split)):
                for seed in SEEDS:
                    net, state = restore(folder / f"{name}_{split}_{k}_{seed}.pt")
                    assert (state["name"], state["seed"]) == (name, seed)
                    np.testing.assert_array_equal(state["test_indices"], np.flatnonzero(test))
                    y = predict(net, state, waves[index[test]], geom[test])
                    expected = np.array([float(r[f"p{seed}"]) for r in part])[test]
                    np.testing.assert_allclose(y, expected, atol=2e-6, rtol=0)
                    count += len(y)
    return count


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("weights", type=Path)
    p.add_argument("--input", type=Path, help="JSON list of new simulated records")
    p.add_argument("--dest", type=Path, default=OUT)
    a = p.parse_args()
    torch.set_num_threads(1)
    if a.input:
        items = json.loads(a.input.read_text("utf8"))
        net, state = restore(a.weights)
        values = predict(
            net,
            state,
            np.asarray([r["inlet_mm"] for r in items], dtype=np.float32),
            np.asarray([[r[k] for k in GEOMETRY] for r in items], dtype=np.float32),
        )
        print(json.dumps([dict(p=float(v), above=bool(v >= 0.5)) for v in values]))
    else:
        print("Verified", replay(a.weights, a.dest), "held-out scores")
