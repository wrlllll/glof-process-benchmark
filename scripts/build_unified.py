"""Build development packets, scoring keys and event-level controls. No model calls."""
import csv
import hashlib
import itertools
import json
import random
from pathlib import Path
import numpy as np
from unified_replay import ROOT, OUT, index


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def dump(file, rows):
    with (OUT/file).open("w", encoding="utf8", newline="") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, allow_nan=False, separators=(",", ":"))+"\n")


def load(file):
    return [json.loads(s) for s in (OUT/file).read_text(encoding="utf8").splitlines()]


def sample(t, values, times):
    require(t[0] <= times[0] and t[-1] >= times[-1] and np.all(np.diff(t)>0), "coverage")
    return np.column_stack([times]+[np.interp(times,t,v) for v in values]).round(6).tolist()


def extract_lake():
    # Original S5 local numerical archives. A compact derivative ships separately.
    rows=[]
    with (ROOT/"artifacts/s5/scenario_catalog_v0.1.csv").open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            path=ROOT/r["run_uri"]
            def stage(k):
                return json.loads((path/f"stages/P{k}.json").read_text(encoding="utf8"))["outputs"]
            a,b=stage(2),stage(3)
            h=a["dam_front_water_level_ts"]
            u=a["dam_front_velocity_ts"]
            q=b["overtopping_discharge_ts"]
            t=np.array([v["time_s"] for v in h])
            require(np.array_equal(t,[x["time_s"] for x in u]) and
                    np.array_equal(t,[x["time_s"] for x in q]),"S5 clock mismatch")
            flux=np.array([x["discharge_m3_s"] for x in q])
            require(not np.any(flux[t<=30]>0) and not np.any(flux[t>75]>0)
                    and np.isclose(flux.max(),float(r["p3_peak_discharge_m3_s"])),r["design_id"])
            wave=np.array([[x["level_increment_m"],y["velocity_m_s"]] for x,y in zip(h,u)])
            level=float(r["lake_surface_elevation_m"])
            require(np.allclose([x["water_level_elevation_m"] for x in h],wave[:,0]+level,
                                atol=2e-6,rtol=0),"datum")
            early=t<=30
            trace=sample(t[early],wave[early].T,np.arange(0,30,1))
            future=sample(t,wave.T,np.arange(30.25,75.01,.25))
            rows.append(dict(source=r["design_id"],run=r["run_id"],volume=float(r["effective_entry_volume_m3"]),
                             level=level,freeboard=float(r["dam_freeboard_m"]),early=trace,state=future,
                             peak=float(flux.max()),positive_samples=int((flux>0).sum()),
                             margin=b["maximum_energy_head_above_crest_m"],
                             start=b["overtopping_start_time_s"],end=b["overtopping_end_time_s"]))
    require(len(rows)==18,"S5 coverage")
    dump("s5_numeric.jsonl",rows)


def lake():
    for r in load("s5_numeric.jsonl"):
        g=dict(crest_m=4570,level_m=r["level"],freeboard_m=r["freeboard"],distance_m=1000,
               crest_width_m=25,impact_depth_m=50)
        require(abs(g["level_m"]+g["freeboard_m"]-4570)<1e-8,"freeboard")
        info=dict(domain="idealized_ice_entry",geometry=g,cut_s=30,window="(30,75] s",
                  rule="peak discharge > 0 m3/s in archived reduced model",
                  state_columns=["s","rise_m","velocity_m_s"],section="dam_front")
        yield dict(domain="S5",source=r["source"],run=r["run"],family="S5_TOY",
                   forcing=r["volume"],condition=r["freeboard"],info=info,
                   obs=dict(effective_entry_m3=r["volume"],series=r["early"]),
                   state=r["state"],peak=r["peak"],label=int(r["peak"]>0),
                   qc=dict(positive_samples=r["positive_samples"],first_s=r["start"],end_s=r["end"],
                           energy_margin_m=r["margin"],single_sample=r["positive_samples"]==1))


def channel():
    c=index("lead/cases.csv")
    q=index("stations/quality.csv")
    runs=[np.load(OUT/f"replay_{n}.npz") for n in (200,400)]
    require(all(list(d["ids"])==sorted(q) for d in runs),"run IDs")
    runs=[{k:d[k] for k in ("gauges","crest")} for d in runs]
    for j,k in enumerate(sorted(q)):
        if q[k]["keep"]!="1":
            continue
        r=c[k]
        require(all(r[f]==q[k][f] for f in ("id","slope","gap","label")),"source mismatch")
        y=int(r["label"])
        peaks=[max(0.,float(d["crest"][j].max())) for d in runs]
        require(all((v>.1)==y for v in peaks) and all(d["crest"][j,:int(9.5*len(d["crest"][j])/14)].max()<=0 for d in runs),"premature flux")
        # The section is upstream of both slope toes. State includes reflections.
        states=[]
        for d in runs:
            eta,unit=d["gauges"][j,120:190,-2:].T
            states.append(np.column_stack((np.arange(121,191)/20,eta/1000,unit/(300+eta))))
        early=runs[1]["gauges"][j,4:120:5,:8]
        obs=np.column_stack([np.arange(1,25)/4,early]).round(4).tolist()
        slope=int(r["slope"])
        info=dict(domain="rigid_channel",geometry=dict(flat_depth_m=.30,crest_height_m=.48,
                  horizontal_per_vertical=slope,crest_start_m=12,control_face_m=12.24),
                  cut_s=6,window="[6.7,14] s",rule="peak positive unit discharge > 0.1 L/s/m",
                  state_columns=["s","rise_m","velocity_m_s"],section="x=9 m, mixed local signal")
        yield dict(domain="R014",source=k,family="R014_LEAD",forcing=int(r["gap"]),condition=slope,
                   info=info,obs=dict(series=obs,columns="s, then [rise mm, signed L/s/m] at x=2,4,6,8 m"),
                   state=states[1].round(6).tolist(),peak=peaks[1],label=y,
                   qc=dict(peaks=peaks,margin=peaks[1]-.1,
                           grid_mae=np.abs(states[1]-states[0]).mean(axis=0)[1:].tolist()))

def controls(events):
    pairs, steps, reviews = [], [], []
    for e in events:
        group=[b for b in events if b["domain"]==e["domain"] and b["condition"]==e["condition"]]
        series=np.array(e["obs"]["series"])
        # Diagnostic variants omit trigger metadata. Test exact displayed values.
        for mode in ("first_half","last_only","full"):
            sl={"first_half":slice(0,len(series)//2),"last_only":slice(-1,None),"full":slice(None)}[mode]
            same=[b for b in group if np.array_equal(np.array(b["obs"]["series"])[sl],series[sl])]
            targets={b["label"] for b in same}
            steps.append(dict(event=e["event"],view=mode,compatible=[b["event"] for b in same],
                              target=next(iter(targets)) if len(targets)==1 else "ambiguous"))
        reviews.append(dict(event=e["event"],eligible=False,reason="same_solver_reference_only",
                            baseline="A_prediction",replace="B_reference",
                            controls=["identical_repeat","irrelevant_change"],
                            direct_separate="C",measured_effect=None))
    for a,b in itertools.combinations(events,2):
        if a["domain"]!=b["domain"]:
            continue
        fixed=a["forcing"]==b["forcing"]
        if not fixed and a["condition"]!=b["condition"]:
            continue
        if a["domain"]=="S5":
            axis="freeboard_local" if fixed else "entry_volume"
        else:
            axis="slope" if fixed else "pulse_schedule"
        pairs.append(dict(a=a["event"],b=b["event"],domain=a["domain"],axis=axis,
                          changed=a["label"]!=b["label"]))
    return pairs,steps,reviews


def site_controls():
    # Chisolm & McKinney (2018), Table 4. Binary projection only.
    data=[]
    for boundary,patterns in [("avalanche",["110","111","111"]),
                              ("mass_momentum",["100","110","111"])]:
        for size,pattern in zip(["small","medium","large"],patterns):
            for lowering,y in zip([0,15,30],pattern):
                data.append(dict(site="Lake Palcacocha",source="10.5194/nhess-18-1373-2018",
                                 table=4,kind="published_site_simulation",size=size,
                                 lowering_m=lowering,boundary=boundary,any_overtopping=int(y),
                                 synchronized_input=False,formal=False))
    return data


def stress(events):
    # Same geometry, opposite labels. A shared midpoint exists iff every
    # channel/time separation is <= twice its per-reading error bound.
    out=[]
    for a,b in itertools.combinations(events,2):
        if (a["domain"]!=b["domain"] or a["condition"]!=b["condition"]
                or a["label"]==b["label"]):
            continue
        x,y=[np.array(e["obs"]["series"]) for e in (a,b)]
        require(np.array_equal(x[:,0],y[:,0]),"misaligned clocks")
        d=abs(x[:,1:]-y[:,1:])/2
        for tag,z in [("last",d[-1:]),("full",d)]:
            h=float(z[:,::2].max())
            f=float(z[:,1::2].max())
            out.append(dict(a=a["event"],b=b["event"],domain=a["domain"],view=tag,
                            h_radius=h,flow_radius=f,
                            shared_5=bool(max(h,f)<=5+1e-9) if a["domain"]=="R014" else None))
    return out


def paired_history(events,witness):
    lookup={e["event"]:e for e in events}
    rng=random.Random(914)
    requests,keys=[],[]
    candidates={e["event"]:np.array(e["obs"]["series"])[:,1:] for e in events if e["domain"]=="R014"}
    for w in witness:
        if w["view"]!="last" or not w["shared_5"]:
            continue
        a,b=lookup[w["a"]],lookup[w["b"]]
        midpoint=((candidates[a["event"]][-1]+candidates[b["event"]][-1])/2).round(5)
        for role,e in [("last",a),("a",a),("b",b)]:
            x=candidates[e["event"]].copy()
            x[-1]=midpoint
            if role=="last":
                x=x[-1:]
            support=[k for k,v in candidates.items() if lookup[k]["condition"]==e["condition"]
                     and np.max(np.abs(v[-len(x):]-x))<=5+1e-9]
            labels={lookup[k]["label"] for k in support}
            require(e["event"] in support and labels==({0,1} if role=="last" else {e["label"]}),"bad witness")
            key=f"{rng.getrandbits(80):020x}"
            series=np.column_stack([np.array(e["obs"]["series"])[-len(x):,0],x]).tolist()
            requests.append(dict(request=key,context=e["info"],columns=e["obs"]["columns"],series=series,
                                 tolerance="pointwise +/-5 mm, +/-5 L/s/m",target="event decision or abstain"))
            keys.append(dict(request=key,a=w["a"],b=w["b"],role=role,support=support,
                             answer="ambiguous" if role=="last" else e["label"]))
    rng.shuffle(requests)
    return requests,keys


def build():
    events=list(lake())+list(channel())
    require(len(events)==72 and len(set((e["domain"],e["source"]) for e in events))==72,"inventory")
    prompts,keys=[],[]
    rng=random.Random(1412)
    for i,e in enumerate(events):
        e.update(event=f"U{i+1:03}",split="dev_only",independent_reference=False)
        state=e["state"]
        require(e["info"]["cut_s"]<state[0][0] and e["obs"]["series"][-1][0]<=e["info"]["cut_s"],"clock")
        for mode in "ABC":
            uid=f"{rng.getrandbits(80):020x}"
            a,b=state[0][0],state[-1][0]
            target=dict(kind="predict_state",start_s=a,end_s=b,step_s=round(state[1][0]-a,4)) if mode=="A" else dict(kind="predict_event",fields=["decision","probability"])
            packet=dict(request=uid,task=mode,context=e["info"],target=target)
            if mode=="B":
                packet["given_state"]=state
            else:
                packet["observation"]=e["obs"]
            prompts.append(packet)
            keys.append(dict(request=uid,event=e["event"],task=mode))
    require(len(set(t["request"] for t in keys))==216,"duplicate keys")
    rng.shuffle(prompts)
    pairs,views,plans=controls(events)
    witness=stress(events)
    dump("stress.jsonl",witness)
    prompts2,keys2=paired_history(events,witness)
    dump("history_requests.jsonl",prompts2)
    dump("history_key.jsonl",keys2)
    site=site_controls()
    summary=dict(history_triplets=len(keys2)//3,formal_events=0,independent_interventions=0,site_scenarios=len(site),
                 boundary_disagreements=sum(a["any_overtopping"]!=b["any_overtopping"] for a,b in zip(site[:9],site[9:])),
                 requests=len(prompts),domains={})
    for name in ("S5","R014"):
        es=[e for e in events if e["domain"]==name]
        ids={e["event"] for e in es}
        ps=[p for p in pairs if p["domain"]==name]
        ambiguous={m:sum(x["event"] in ids and x["view"]==m and x["target"]=="ambiguous" for x in views)
                   for m in ("first_half","last_only","full")}
        summary["domains"][name]=dict(events=len(es),positive=sum(e["label"] for e in es),
            pairs=len(ps),changed=sum(p["changed"] for p in ps),ambiguous=ambiguous,
            single_positive_sample=sum(e["qc"].get("single_sample",False) for e in es))
    for file,rows in [("requests",prompts),("key",keys),("events",events),("pairs",pairs),
                      ("views",views),("interventions",plans),("site_context",site)]:
        dump(file+".jsonl",rows)
    for m in ("last","full"):
        subset=[w for w in witness if w["domain"]=="R014" and w["view"]==m]
        summary["domains"]["R014"][m+"_overlap_at_5"]=[sum(x["shared_5"] for x in subset),len(subset)]
    dump("summary.json",[summary])
    print(json.dumps(summary,indent=2))


if __name__=="__main__":
    import sys
    if "--extract-local" in sys.argv:
        extract_lake()
    build()
