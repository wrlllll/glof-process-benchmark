import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
from build_unified import load, controls, stress, site_controls, lake, channel, OUT


def test_aligned():
    events=load("events.jsonl")
    ids={e["event"]:e for e in events}
    assert len(ids)==len(events)==72
    assert len({(e["domain"],e["source"]) for e in events})==72
    for e, rebuilt in zip(events, list(lake())+list(channel()), strict=True):
        assert all(e[k]==v for k,v in rebuilt.items())
        assert not e["independent_reference"] and e["split"]=="dev_only"
        assert e["obs"]["series"][-1][0]<=e["info"]["cut_s"]<e["state"][0][0]
        assert e["label"]==int(e["peak"]>(0 if e["domain"]=="S5" else .1))
        assert np.isfinite(e["state"]).all()
    assert sum(e["label"] for e in events if e["domain"]=="S5")==9


def test_packet_isolation():
    key=load("key.jsonl")
    packets={r["request"]:r for r in load("requests.jsonl")}
    assert len(key)==len(packets)==len({r["request"] for r in key})==216
    for event in load("events.jsonl"):
        group={r["task"]:packets[r["request"]] for r in key if r["event"]==event["event"]}
        assert set(group)==set("ABC")
        assert group["A"]["observation"]==group["C"]["observation"]==event["obs"]
        assert group["B"]["given_state"]==event["state"]
        for mode,p in group.items():
            assert p["task"]==mode and p["context"]==event["info"]
            assert set(p)=={"request","task","context","target","given_state" if mode=="B" else "observation"}
            assert all('"'+k+'":' not in json.dumps(p) for k in ("source","label","peak","event","run","family","qc"))


def test_controls():
    events=load("events.jsonl")
    pairs,steps,review=controls(events)
    assert pairs==load("pairs.jsonl") and steps==load("views.jsonl")
    assert review==load("interventions.jsonl") and not any(e["eligible"] for e in review)
    assert len(pairs)==787 and len(steps)==216
    rows=stress(events)
    assert rows==load("stress.jsonl")
    for mode,n in [("last",86),("full",0)]:
        s=[r for r in rows if r["domain"]=="R014" and r["view"]==mode]
        assert len(s)==310 and sum(r["shared_5"] for r in s)==n
    site=site_controls()
    assert site==load("site_context.jsonl") and len(site)==18
    assert sum(a["any_overtopping"]!=b["any_overtopping"] for a,b in zip(site[:9],site[9:]))==2
    assert not any(r["formal"] for r in site)
    assert not json.loads((OUT/"status.json").read_text())["formal_test_frozen"]


def test_matched_last_frame():
    items={r["request"]:r for r in load("history_requests.jsonl")}
    groups={}
    for row in load("history_key.jsonl"):
        groups.setdefault((row["a"],row["b"]),{})[row["role"]]=row
    assert len(groups)==86 and len(items)==258
    for roles in groups.values():
        assert roles["last"]["answer"]=="ambiguous"
        assert {roles[k]["answer"] for k in ("a","b")}=={0,1}
        x,y,z=[items[roles[k]["request"]] for k in ("a","b","last")]
        assert x["context"]==y["context"]==z["context"]
        assert x["series"][-1:]==y["series"][-1:]==z["series"]
        assert len(x["series"])==len(y["series"])==24
        assert x["series"][:-1]!=y["series"][:-1]


def test_information_is_not_classification():
    from check_unified_history import check_history, summarize
    rows = check_history()
    assert rows == load("shortcut_pairs.jsonl")
    result = summarize(rows)
    assert result == load("shortcut_summary.json")[0]["all"]
    assert result["unique_events"] == 31
    assert result["any_frame"] == 78 and result["any_scalar"] == 4
    assert result["best_frame"]["pairs"] == 55
    assert result["separated"]["last"] == 0
    assert result["separated"]["two_frames"] == result["separated"]["sorted_channels"] == 86
    assert result["both_nn"]["two_frames"] == 58 and result["both_nn"]["ordered"] == 51
