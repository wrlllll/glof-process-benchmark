"""Exploratory two independent swaps. Every family is retained, including null effects."""
from concurrent.futures import ThreadPoolExecutor
from itertools import product
import argparse
import numpy as np

from r014_transfer import GEOM, FBS
from r014_order import solve, train
from r014_history import write
from r014_prefixes import DEST

# Same duration inside each swapped pair. The two pairs have disjoint support.
LEVELS = [(5.,35.,65.,5.,35.), (10.,55.,70.,15.,45.)]
GROUPS = (0, 5)


def pulses(w,a,b):
    low,high,main,left,right = LEVELS[w]
    return (high if a else low, right if b else left, main,
            left if b else right, low if a else high)


def job(key):
    g,w,f,a,b,dx = key
    lead,second,peak,fourth,end = pulses(w,a,b)
    slope,crest,sill = GEOM[g]
    steps=round(6/dx)
    p,v,t,c,e,m,r,h,log = solve(second,1.2,peak,1.4,1.4,f*.001,dx,steps,
        slope,12.,True,fourth,14,crest,sill,True,lead,end)
    if not (c<.5 and e<1e-10 and h==0 and max(log[:round(6.7*steps),3])==0):
        raise ArithmeticError(key)
    return dict(g=g,w=w,F_mm=f,a=a,b=b,dx=dx,peak_Lsm=p,net_input=m,
                cfl=c,mass_error=e,pre_peak=0)


def describe(rows):
    summary=[]
    for i in range(0,len(rows),4):
        group=rows[i:i+4]
        g,w,f = (int(group[0][k]) for k in ['g','w','F_mm'])
        assert [(int(r['g']),int(r['w']),int(r['F_mm']),int(r['a']),int(r['b']))
                for r in group] == [(g,w,f,a,b) for a,b in product(range(2),repeat=2)]
        np.testing.assert_allclose([float(r['net_input']) for r in group],
                                   float(group[0]['net_input']),rtol=0,atol=1e-12)
        signal=np.array([[round(1000*train(j/10,u,tail,main,lead,end),3) for j in range(68)]
            for lead,u,main,tail,end in (pulses(w,a,b) for a,b in product(range(2),repeat=2))])
        assert np.all(np.sort(signal)==np.sort(signal[0]))
        labels=np.array([float(r['peak_Lsm'])>.1 for r in group])
        # Optimistic upper bound: even the time and the mapping can depend on the group and labels.
        def best(x):
            return sum(max(np.bincount(labels[x==v].astype(int))) for v in np.unique(x))
        possible = max(best(x) for x in signal.T)
        summary.append(dict(g=g,w=w,F_mm=f,dx=float(group[0]['dx']),
            pattern=''.join(str(int(v)) for v in labels), best_single=int(possible)))
    return summary


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--cells-per-metre',type=int,choices=[200,400,800],required=True)
    n=parser.parse_args()
    dx=1/n.cells_per_metre
    keys=list(product(GROUPS,range(2),FBS,range(2),range(2),[dx]))
    with ThreadPoolExecutor(n.workers) as pool:
        rows=list(pool.map(job,keys))
    stats=describe(rows)
    DEST.mkdir(parents=True,exist_ok=True)
    write(DEST/f'swaps_{n.cells_per_metre}.csv',rows)
    write(DEST/f'patterns_{n.cells_per_metre}.csv',stats)
    print('Groups ambiguous at every single time:',sum(r['best_single']<4 for r in stats))
