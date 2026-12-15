"""Exploratory follow-up. All eight new quartets retained, independent of their answers.
Criterion fixed before this batch: pre==0, same unique top and gap >=0.05 on all
three grids. Compare always selecting order 01 (development mode, 11/14).
"""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from r014_margin import ROOT, ORDERS, groups, read, write, single_bound
from r014_order import solve
import numpy as np

# Distinct amplitude combinations. Use slope 4, crest .18 m and sill .05 m throughout.
NEW = [(0.,70.,30.,10.,60.), (-30.,70.,45.,-25.,55.),
       (-40.,65.,50.,-20.,65.), (5.,80.,45.,0.,55.),
       (-35.,75.,35.,5.,60.), (0.,70.,20.,0.,75.),
       (-45.,60.,40.,5.,70.), (-15.,75.,60.,-45.,45.)]
GRIDS = (200,400,800)


def simulate(job):
    w,a,b,n,*option=job
    scale=option[0] if option else 1
    lead,end,c,x,y=NEW[w]
    if a: lead,end=end,lead
    if b: x,y=y,x
    p,v,t,cfl,err,net,rev,edge,log=solve(x,1.2,c,1.4,1.4,.16,1/n,6*n*scale,
                                     4.,12.,True,y,14,.18,.05,True,lead,end)
    if not (edge==0 and cfl<.5 and err<1e-10 and np.isfinite(log).all()):
        raise ValueError(job)
    cut=round(6.7*6*n*scale)
    return dict(w=w,F_mm=160,a=a,b=b,n=n,scale=scale,pre=max(log[:cut,3]),
                future=max(log[cut:,3]),net=net,cfl=cfl,mass_error=err)


def result(w,qs,pre):
    y=np.asarray(qs)
    top=np.argmax(y,axis=1)
    gap=float(np.diff(np.sort(y,axis=1)[:,-2:],axis=1).min())
    same=bool(len(set(top))==1 and gap>0)
    labels=y>.1
    binary=bool(np.all(labels==labels[0]) and single_bound(labels[0])<4)
    tops=['+'.join(format(i,'02b') for i in np.flatnonzero(row==row.max())) for row in y]
    return dict(w=w,top_by_grid='|'.join(tops),min_gap=gap,
                pre=pre,same_unique=int(same),qualified=int(same and gap>=.05 and pre==0),
                always_01=int(same and top[0]==1 and pre==0),same_binary_and_ambiguous=int(binary and pre==0))


def score():
    data=[groups(read('rank_'+str(n))) for n in GRIDS]
    for grid,n in zip(data,GRIDS):
        assert set(grid)==set(product(range(8),[160],[n],[1]))
    rows=[]
    for w in range(8):
        qs,pre=zip(*(g[w,160,n,1] for g,n in zip(data,GRIDS)))
        rows.append(result(w,qs,max(pre)))
    return rows


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--simulate',action='store_true')
    parser.add_argument('--workers',type=int,default=4)
    args=parser.parse_args()
    if args.simulate:
        for n in GRIDS:
            with ThreadPoolExecutor(args.workers) as pool:
                records=list(pool.map(simulate,[(w,a,b,n) for w in range(8) for a,b in ORDERS]))
            write(ROOT/f'rank_{n}.csv',records)
            print(n,flush=True)
        write(ROOT/'rank_summary.csv',score())
    if read('rank_summary')!=[{k:str(v) for k,v in r.items()} for r in score()]:
        raise ValueError('Unexpected rank results')
    print('Verified',len(score()),'quartets')
