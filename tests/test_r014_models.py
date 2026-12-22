"""Offline scores, safe resumable model interface, temporal network behavior."""

from pathlib import Path
import sys, json
import pytest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from r014_gpt import OUT, load, parse, validate, items, score
from r014_model_io import export, evaluate
from r014_sequence import dataset, folds, SPLITS, report, normalize, MODELS, fit
from r014_update_audit import compare_rows
from r014_update import design


def test_scores():
    rows = report(OUT)
    compare_rows(rows, load(OUT / "sequence_scores.csv"))
    assert len(rows) == 72
    for row in rows:
        assert row["correct"] == row["tp"] + row["tn"]
        assert row["mixed_pairs"] == (94 if row["grid"] == "5mm" else 97)
        assert row["mixed"] <= row["mixed_pairs"] and row["same"] <= 360 - row["mixed_pairs"]


def test_group_separation():
    ids, waves, geom, index, y = dataset()
    assert waves.shape == (6, 68)
    assert np.array_equal(ids[::2, :3], ids[1::2, :3])
    for split in SPLITS:
        seen = np.zeros(len(y))
        for train, test in folds(ids, split):
            assert not (train & test).any()
            seen += test
            if split != "wave":
                assert not set(ids[train, 0]) & set(ids[test, 0])
            if split != "geometry":
                assert not set(index[train]) & set(index[test])
            x, _, _ = normalize(geom, train)
            other = geom.copy()
            other[test] = 1e6
            np.testing.assert_array_equal(x[train], normalize(other, train)[0][train])
        np.testing.assert_array_equal(seen, np.ones(len(y)))


@pytest.mark.parametrize("model", MODELS)
def test_training_and_replay(tmp_path, model):
    torch = pytest.importorskip("torch")
    from r014_sequence_predict import restore, predict

    torch.set_num_threads(1)
    ids, waves, geom, index, y = dataset()
    train, test = next(folds(ids, "both"))
    path = tmp_path / "weights.pt"
    prob = fit(model, 1404, waves, geom, index, y, train, test, path)
    net, state = restore(path)
    assert state["test_indices"] == list(np.flatnonzero(test))
    actual = predict(net, state, waves[index[test]], geom[test])
    np.testing.assert_allclose(actual, prob, atol=2e-6, rtol=0)
    with pytest.raises(ValueError):
        predict(net, state, waves[index[test], :-1], geom[test])


def test_cli_protocol():
    def make(*ev):
        return "\n".join(json.dumps(r) for r in ev)

    ok = dict(type="item.completed", item=dict(type="agent_message", text='{"answer":"Unknown"}'))
    finish = dict(type="turn.completed")
    assert parse(make(dict(type="error"), ok, finish)) == (["Unknown"], 1)
    for bad in (
        make(ok),
        make(ok, ok, finish),
        make(dict(type="turn.failed"), ok, finish),
        make(dict(type="item.completed", item=dict(type="command_execution")), ok, finish),
    ):
        with pytest.raises(ValueError):
            parse(bad)
    with pytest.raises(ValueError):
        parse(make(ok, finish), ["q01"])


def test_offline_gpt():
    rows = load(OUT / "gpt.csv")
    compare_rows(score(rows), load(OUT / "gpt_scores.csv"))
    prev = {
        (r["key"], r["mode"]): r["sha256"]
        for r in load(OUT.parent / "update/pilot.csv")
        if r["task"] == "decide" and r["rev"] == r["rot"] == "0"
    }
    assert all(prev[r["key"], r["mode"]] == r["sha256"] for r in rows)
    with pytest.raises(ValueError):
        validate(rows[:-1])
    with pytest.raises(ValueError):
        validate([dict(rows[0], request="altered"), *rows[1:]])


def test_future_adapter(tmp_path):
    export(tmp_path)
    data = [json.loads(line) for line in (tmp_path / "requests.jsonl").read_text("utf8").splitlines()]
    assert len(data) == len({r["id"] for r in data}) == 56
    assert len(list(tmp_path.glob("*.png"))) == 28
    assert all(set(r) == {"id", "text", "image"} for r in data)
    labels = design()
    responses = [
        json.dumps(dict(id=meta["sha256"], answer=labels[int(meta["key"])]["target"]))
        for meta, _, _ in items()
    ]
    path = tmp_path / "out.jsonl"
    path.write_text("\n".join(reversed(responses)), "utf8")
    assert all(r["correct"] == 28 and r["change_ok"] == 11 for r in evaluate(path, "oracle"))
    path.write_text("\n".join(responses + [responses[0]]), "utf8")
    with pytest.raises(ValueError):
        evaluate(path, "duplicate")


def test_isolated_chart_spot():
    from r014_gpt_spot import correct, validate

    rows = load(OUT / "gpt_spot.csv")
    assert [r["key"] for r in rows] == ["2", "7", "8"]
    assert 0 <= correct(rows) <= 3
    with pytest.raises(ValueError):
        validate(rows[:2])


def test_no_external_model_in_offline_mode(tmp_path, monkeypatch):
    import r014_gpt as g

    monkeypatch.setattr(g.shutil, "which", lambda x: "test")
    monkeypatch.setattr(g.subprocess, "check_output", lambda *a, **k: "cli-test")
    calls = []

    def fake(exe, model, text, images, keys):
        calls.append(len(images))
        return ["Unknown" for _ in keys], 0

    monkeypatch.setattr(g, "call", fake)
    p = tmp_path / "run.csv"
    first = g.run(p, "fixture", 1, True)
    assert len(first) == 28
    with pytest.raises(ValueError):
        g.score(first)
    with pytest.raises(ValueError):
        g.run(p, "fixture", 1, False)
    result = g.run(p, "fixture", 1, True)
    assert calls == [0, 28] and g.score(result)[0]["correct"] == 12
    assert g.run(p, "fixture", 1, True) == g.load(p)
    assert calls == [0, 28]
