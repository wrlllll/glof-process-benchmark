"""Check paired input construction without loading the model."""

import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from r014_six import load
from r014_six_text import prompts
from r014_six_text_scores import score


def test_text_pairs():
    question = {tuple(k): q for *k, q in prompts()}
    assert len(question) == 640
    for (d, i, mode, task, order), q in question.items():
        assert "blue curve" not in q and "graph" not in q
        if task == "before":
            assert q.replace("3:1", "6:1") == question[d, i, mode, "after", order]
        if order == "YN":
            assert q.replace("Yes or No", "No or Yes") == question[d, i, mode, task, "NY"]
    assert "0.6, 1.0, 2.8 seconds" in question[6, 0, "peaks", "first", "YN"]


def test_text_scores():
    raw = load("text")
    rows = score(raw)
    assert len(rows) == 10
    assert load("text_scores") == [{k: str(v) for k, v in r.items()} for r in rows]
    for r in rows:
        assert r["matched_n"] == 18 and r["need_change"] == 2
        assert r["both"] == r["correct_change"] + r["correct_keep"]
        if r["mode"] != "chart":
            assert r["yes_before"] == r["yes_after"] == 18 and r["correct_change"] == 0
    for bad in [raw[:-1], raw + raw[:1], [dict(raw[0], yes_minus_no="nan")] + raw[1:]]:
        with pytest.raises(ValueError):
            score(bad)
