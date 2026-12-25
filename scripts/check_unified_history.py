"""Development-only shortcut checks. The reference catalog is evaluator-only."""
from collections import defaultdict
import json
import numpy as np
from build_unified import load, dump, require


def check_history():
    archive = {r["event"]: r for r in load("events.jsonl") if r["domain"] == "R014"}
    packets = {r["request"]: r for r in load("history_requests.jsonl")}
    groups = defaultdict(dict)
    for r in load("history_key.jsonl"):
        groups[r["a"], r["b"]][r["role"]] = packets[r["request"]]
    require(len(groups) == 86 and len(packets) == 258, "sample count")
    results = []
    for (a, b), pack in groups.items():
        ea, eb = archive[a], archive[b]
        require(ea["condition"] == eb["condition"] and ea["label"] != eb["label"], "pair")
        require(pack["a"]["series"][-1:] == pack["b"]["series"][-1:] == pack["last"]["series"], "last")
        query = np.array([pack[k]["series"] for k in ("a", "b")])
        times = query[0, :, 0]
        require(np.array_equal(times, np.arange(1,25)/4) and np.array_equal(times, query[1,:,0]), "clock")
        query = query[:,:,1:]
        same = [e for e in archive.values() if e["condition"] == ea["condition"]]
        candidates = np.array([e["obs"]["series"] for e in same])[:,:,1:]
        target = np.array([ea["label"], eb["label"]])
        opposite = target[:,None] != np.array([e["label"] for e in same])
        # Every query includes its own source within tolerance. A label is unique
        # iff every opposite-label candidate fails at least one visible reading.
        dist = abs(query[:,None,:,:] - candidates[None,:,:,:])
        fail = dist > 5 + 1e-9
        require(np.all((~fail.any(axis=(2,3)) & ~opposite).any(axis=1)), "missing source")
        ruled = fail | ~opposite[:,:,None,None]
        frames = ruled.any(axis=3)
        single = ruled.all(axis=(0,1))
        one = frames.all(axis=(0,1))
        with_last = (frames | frames[:,:,-1:]).all(axis=(0,1))
        require(not one[-1] and frames.any(axis=2).all(), "invalid full or last")
        def reduced(fn):
            d = abs(fn(query)[:,None,:] - fn(candidates)[None,:,:])
            return bool(((d>5+1e-9).any(axis=2) | ~opposite).all())
        # A scalar summary may be close without the full records being compatible.
        # Only separation, not the converse, is used as evidence.
        def chan_sort(x):
            return np.sort(x,axis=1).reshape(len(x),-1)
        # Transfer baseline trained on unmodified same-slope series. Exclude BOTH
        # source schedules, including analogues of each in the other geometry.
        keep = np.array([e["forcing"] not in (ea["forcing"], eb["forcing"]) for e in same])
        def neighbor(fn):
            d = abs(fn(query)[:,None,:] - fn(candidates)[None,:,:])/5
            d = (d*d).sum(axis=2)
            d[:,~keep] = np.inf
            # Ties are correct only when every minimizing row has the right label.
            ties = np.isclose(d, d.min(axis=1)[:,None], rtol=1e-10, atol=1e-10)
            return bool(not (ties & opposite).any())
        transforms = dict(last=lambda x:x[:,-1,:], two_frames=lambda x:x[:,[21,23],:].reshape(len(x),-1),
                          peak=lambda x:x.max(axis=1),
                          mean=lambda x:x.mean(axis=1), sorted_channels=chan_sort,
                          ordered=lambda x:x.reshape(len(x),-1))
        results.append(dict(a=a,b=b,slope=ea["condition"],
            scalar_indices=np.argwhere(single).tolist(),
            single_frames_s=times[one].tolist(),
            plus_last_s=times[with_last].tolist(),
            separated={k:reduced(f) for k,f in transforms.items()},
            both_nn={k:neighbor(f) for k,f in transforms.items()}))
    return results


def summarize(rows):
    def best(key):
        counts=[sum(t in row[key] for row in rows) for t in np.arange(1,25)/4]
        return {"pairs":max(counts), "seconds":[(i+1)/4 for i,n in enumerate(counts) if n==max(counts)]}
    return dict(pairs=len(rows),unique_events=len({r[k] for r in rows for k in ("a","b")}),
                any_scalar=sum(bool(r["scalar_indices"]) for r in rows),
                any_frame=sum(bool(r["single_frames_s"]) for r in rows),
                best_frame=best("single_frames_s"),best_frame_plus_last=best("plus_last_s"),
                **{metric:{k:sum(r[metric][k] for r in rows) for k in rows[0][metric]}
                   for metric in ("separated","both_nn")})


if __name__ == "__main__":
    rows=check_history()
    report={key:summarize([r for r in rows if key=="all" or r["slope"]==int(key)]) for key in ("all","3","6")}
    dump("shortcut_pairs.jsonl",rows)
    dump("shortcut_summary.json",[report])
    print(json.dumps(report,indent=2))
