"""Post-hoc challenge to the fourth-pulse shortcut. Keep separate from the main factorial."""
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from r014_order import solve
from r014_transfer import save

WAVES=[(lead,35.,65.,5.,tail) for lead,tail in product([5.,60.,-35.],[60.,-35.,10.])]
WAVES+=[(10.,a,65.,b,tail) for a,b in [(40.,-30.),(-5.,-45.),(60.,25.),(60.,5.)] for tail in [10.,60.]]


def run_job(job):
    w,F,o,dx=job
    lead,a,b,c,finish=WAVES[w]
    if o: a,c=c,a
    p,v,t,cfl,e,m,r,h,log=solve(a,1.2,b,1.4,1.4,F*.001,dx,round(6/dx),3.,12.,True,c,14,.24,0.,True,lead,finish)
    return dict(w=w,F_mm=F,order=o,dx=dx,lead=lead,second=a,main=b,fourth=c,finish=finish,
               peak_Lsm=p,volume_Lm=v,first_s=t,cfl=cfl,mass_error=e,net_input=m,reverse=r,boundary_h=h,
               pre_peak=max(log[:round(6.7*round(6/dx)),3]),last_flux=log[-1,3],peak_s=log[log[:,3].argmax(),0])


WAVES+=[(10.,a,65.,b,10.) for a,b in [(-5.,-75.),(-20.,-70.),(5.,-75.)]]


if __name__=='__main__':
    with ThreadPoolExecutor(4) as pool:
        jobs=list(product(range(17),range(110,231,20),[0,1],[.01]))
        rows=list(pool.map(run_job,jobs))
        save('challenge.csv',rows)
        idx=[i for i in range(0,len(rows),2) if rows[i]['peak_Lsm']>.1>=rows[i+1]['peak_Lsm']]
        print('reversed',idx,flush=True)
        if idx:
            ref=list(pool.map(run_job,[(*jobs[i+o][:3],dx) for dx in [.005,.0025,.00125] for i in idx for o in [0,1]]))
            save('challenge_refined.csv',ref)

        jobs=list(product([11,17,18,19],range(200,246,5),[0,1],[.0025]))
        rows=list(pool.map(run_job,jobs))
        save('local.csv',rows)
        idx=[i for i in range(0,len(rows),2) if rows[i]['peak_Lsm']>.1>=rows[i+1]['peak_Lsm']]
        print('local',idx,flush=True)
        if idx:
            ref=list(pool.map(run_job,[(*jobs[i+o][:3],dx) for dx in [.005,.00125] for i in idx for o in [0,1]]))
            save('local_refined.csv',ref)
