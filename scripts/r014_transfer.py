"""Five-pulse diagnostic. All cases and both orders saved, no training."""
from concurrent.futures import ThreadPoolExecutor
import csv
import numpy as np
from r014_order import solve, train, OUT as OLD

OUT=OLD.parent/'transfer'
GEOM=[(3.,.24,0.),(2.,.24,0.),(5.,.24,0.),(3.,.12,0.),(3.,.48,0.),(3.,.24,.10),(5.,.48,.10),(2.,.12,.10)]
WAVES=[(10.,35.,65.,5.,10.),(20.,40.,60.,15.,20.),(15.,45.,70.,10.,30.)]
FBS=range(100,241,10)


def incident(w,order):
    lead,a,b,c,finish=WAVES[w]
    if order: a,c=c,a
    return [round(1000*train(t/10,a,c,b,lead,finish),3) for t in range(68)]


def case(args,trace=False):
    g,w,F,order,dx=args
    lead,a,b,c,finish=WAVES[w]
    if order: a,c=c,a
    slope,crest,sill=GEOM[g]
    steps=round(6/dx)
    p,v,t,cfl,e,m,r,h,log=solve(a,1.2,b,1.4,1.4,F*.001,dx,steps,slope,12.,True,c,14,crest,sill,True,lead,finish)
    if trace: return log
    return dict(g=g,w=w,F_mm=F,order=order,dx=dx,slope=slope,crest=crest,sill=sill,
               lead=lead,second=a,main=b,fourth=c,finish=finish,peak_Lsm=p,volume_Lm=v,
               first_s=t,cfl=cfl,mass_error=e,net_input=m,reverse=r,boundary_h=h,
               pre_peak=max(log[:round(6.7*steps),3]),last_flux=log[-1,3],peak_s=log[np.argmax(log[:,3]),0])


def save(name,rows):
    OUT.mkdir(exist_ok=True,parents=True)
    with (OUT/name).open('w',encoding='utf8',newline='') as f:
        rows=iter(rows)
        first=next(rows)
        writer=csv.DictWriter(f,fieldnames=list(first))
        writer.writeheader()
        writer.writerow(first)
        writer.writerows(rows)


def run():
    with ThreadPoolExecutor(6) as pool:
        jobs=[(g,w,F,o,.005) for g in range(len(GEOM)) for w in range(len(WAVES)) for F in FBS for o in [0,1]]
        rows=list(pool.map(case,jobs))
        save('all.csv',rows)
        print('grid',len(rows),flush=True)
        idx=[i for i in range(0,len(rows),2) if (rows[i]['peak_Lsm']>.1)!=(rows[i+1]['peak_Lsm']>.1)]
        for dx in [.0025,.00125]:
            ref=list(pool.map(case,[(*jobs[i+o][:4],dx) for i in idx for o in [0,1]]))
            print(dx,len(ref),flush=True)
            if ref: save('refine_'+str(round(1/dx))+'.csv',ref)
    save('signals.csv',(dict(w=w,order=o,t=i/10,mm=x) for w in range(len(WAVES))
                         for o in [0,1] for i,x in enumerate(incident(w,o))))


if __name__=='__main__':
    run()
