"""R014 round 5. Fixed two-swap screen, no selection using refined answers."""
import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np
from r014_order import solve, train
from r014_history import write

ROOT = Path(__file__).resolve().parents[1] / 'artifacts/benchmark/r014/margin'
# Outer two levels, centre, inner two levels (mm). Signed troughs are intentional.
WAVES = [(0., 75., 20., 0., 65.), (-40., 75., 25., -35., 65.),
         (-55., 60., 55., -30., 60.), (0., 85., 50., 0., 45.),
         (-45., 85., 40., 0., 50.), (5., 80., 15., 5., 80.),
         (-50., 65., 35., 10., 75.), (-20., 80., 65., -55., 40.)]
FBS = range(100, 261, 20)
ORDERS = list(product(range(2), repeat=2))
LIMIT = .1
BAND = .05


def pulses(w, a, b):
    lo, hi, center, low, high = WAVES[w]
    return hi if a else lo, high if b else low, center, low if b else high, lo if a else hi


def signals(w):
    return np.array([[round(1000*train(j/10, second, fourth, center, lead, tail), 3)
                      for j in range(68)] for lead,second,center,fourth,tail in
                     (pulses(w,a,b) for a,b in ORDERS)])


def run_one(job):
    w, f, a, b, n, scale = job
    lead, second, center, fourth, tail = pulses(w,a,b)
    steps = 6*n*scale
    peak, volume, first, cfl, err, net, rev, edge, log = solve(
        second,1.2,center,1.4,1.4,f*.001,1/n,steps,3.,12.,True,fourth,14,
        .24,0.,True,lead,tail)
    cut = round(6.7*steps)
    if not (np.isfinite(log).all() and cfl<.5 and err<1e-10 and edge==0):
        raise ArithmeticError(job)
    return dict(w=w,F_mm=f,a=a,b=b,n=n,scale=scale,
                pre=max(log[:cut,3]),future=max(log[cut:,3]),net=net,
                cfl=cfl,mass_error=err,volume=volume,first=first,reverse=rev)


def read(name):
    with (ROOT/(name+'.csv')).open(encoding='utf8') as fp:
        return list(csv.DictReader(fp))


def groups(rows):
    out = {}
    if len(rows)%4:
        raise ValueError('Incomplete group')
    for i in range(0,len(rows),4):
        chunk=rows[i:i+4]
        k=tuple(int(chunk[0][j]) for j in ('w','F_mm','n','scale'))
        if k in out or [tuple(int(r[x]) for x in ('w','F_mm','n','scale','a','b'))
                         for r in chunk] != [(*k,a,b) for a,b in ORDERS]:
            raise ValueError('Unmatched keys')
        if any(not (float(r['cfl'])<.5 and float(r['mass_error'])<1e-10) for r in chunk):
            raise ValueError('Numerical failure')
        net=np.array([float(r['net']) for r in chunk])
        np.testing.assert_allclose(net,net[0],atol=1e-12,rtol=0)
        q=np.array([float(r['future']) for r in chunk])
        if not np.isfinite(q).all():
            raise ValueError('Missing peak')
        out[k]=(q,max(float(r['pre']) for r in chunk))
    return out


def single_bound(y):
    # Every time depends on at most one of a,b. Both are separately readable.
    z=np.array(y,dtype=int).reshape(2,2)
    return max(int(np.maximum(s,2-s).sum()) for s in (z.sum(0),z.sum(1)))


def choose(coarse):
    if set(coarse) != set(product(range(len(WAVES)),FBS,[200],[1])):
        raise ValueError('Incomplete initial screen')
    picked=[]
    for w in range(len(WAVES)):
        eligible=[]
        for f in FBS:
            q,pre=coarse[w,f,200,1]
            if pre==0 and single_bound(q>LIMIT)<4:
                eligible.append((float(min(abs(q-LIMIT))), -f))
        if eligible:
            picked.append((w,-max(eligible)[1]))
    return picked


def run(name, pairs, n, scale, workers):
    jobs=[(w,f,a,b,n,scale) for w,f in pairs for a,b in ORDERS]
    with ThreadPoolExecutor(workers) as pool:
        rows=list(pool.map(run_one,jobs))
    ROOT.mkdir(exist_ok=True, parents=True)
    if not rows:
        raise ValueError('No groups to refine')
    data=groups(rows)
    write(ROOT/(name+'.csv'),rows)
    print(name,len(rows),flush=True)
    return data


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workers',type=int,default=4)
    p.add_argument('--resume',action='store_true',help='Reuse the 5 mm table')
    args=p.parse_args()
    coarse=groups(read('coarse')) if args.resume else run(
        'coarse',product(range(len(WAVES)),FBS),200,1,args.workers)
    selected=choose(coarse)
    print(selected,flush=True)
    if selected:
        for name,n,s in [('medium',400,1),('half_dt',400,2),('fine',800,1)]:
            run(name,selected,n,s,args.workers)
