"""Out-of-pattern diagnostic. Input manifest precedes calculations. No case selection."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import combinations,product
from pathlib import Path
import csv
import numpy as np
from r014_order import solve,level
from r014_history import write

OUT=Path(__file__).resolve().parents[1]/'artifacts/benchmark/r014/gaps'
LEVELS=[(200,1),(400,1),(800,1),(400,2)]
SHORT=(4,6,8,10)
LONG=(12,15,19,24,29,34)

def previous():
    old=set()
    for w in (4,5,6,7,8,11):
        times=[6+22*(i//2)+w*(i%2) for i in range(6)]
        for a,b,c in combinations(times,3):
            old.add(tuple(sorted([b-a,c-b])))
    return old


def design():
    rows=[]
    for (s,l),rev,slope in product(product(SHORT,LONG),(0,1),(3,6)):
        if (s,l) in previous():
            raise ValueError('Reused gap pattern')
        a,b=(l,s) if rev else (s,l)
        rows.append(dict(short=s,long=l,rev=rev,slope=slope,t1=6,t2=6+a,t3=6+a+b,
                         near=int(s<10)))
    return rows


def manifest():
    OUT.mkdir(exist_ok=True,parents=True)
    write(OUT/'design.csv',design())
    print(sha256((OUT/'design.csv').read_bytes()).hexdigest(),flush=True)


def run(job):
    row,n,scale=job
    centers=np.array([row[k]/10 for k in ('t1','t2','t3')])
    steps=n*6*scale
    _,_,_,cfl,err,net,_,edge,trace=solve(80.,.4,0.,1.,1.,.18,1/n,steps,float(row['slope']),
        12.,True,0.,14,.24,0.,False,0.,0.,None,None,0.,12.,centers)
    cut=round(6.7*steps)
    if not (cfl<.5 and err<1e-10 and edge==0 and np.isfinite(trace).all()):
        raise ArithmeticError(job)
    return dict(**row,n=n,scale=scale,peak=max(0.,trace[cut:,3].max()),
                pre=max(0.,trace[:cut,3].max()),cfl=cfl,error=err,net=net)


def simulate(workers):
    with (OUT/'design.csv').open(encoding='utf8') as fp:
        if [{k:int(v) for k,v in r.items()} for r in csv.DictReader(fp)]!=design():
            raise ValueError('Design mismatch')
    with ThreadPoolExecutor(workers) as pool:
        for n,s in LEVELS:
            rows=list(pool.map(run,[(row,n,s) for row in design()]))
            write(OUT/f'grid_{n}_{s}.csv',rows)
            print(n,s,len(rows),flush=True)


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--design',action='store_true')
    args=parser.parse_args()
    if args.design:
        manifest()
    else:
        simulate(args.workers)
