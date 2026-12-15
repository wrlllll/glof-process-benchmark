"""Approximate UKCRF solitary-wave comparison. No gauge-driven tuning or clock shift."""
from concurrent.futures import ThreadPoolExecutor
from math import sqrt, cosh
import numpy as np
from numba import njit
from r014_transfer import OUT,save
from r014_uk_fig import SITES

G=9.81


@njit(cache=True,nogil=True)
def simulate(dx,cf,filtered,amp=.1,duration=40):
    # The elevation break at x=16.455+2.18*(.617-.40625)=16.914435.
    # Downstream catchment represented by a flat dry extension after a 0.215 m backslope.
    n=round(23/dx)
    x=(np.arange(n)+.5)*dx
    start=16.455+2.18*(.617-.40625)
    stop=start+.215
    face=round(stop/dx)
    z=np.maximum(0.,(x-8.33)/20)
    z=np.where(x>16.455,np.minimum(.617,.40625+(x-16.455)/2.18),z)
    z=np.where(x>stop,.617-np.minimum(x-stop,.215)/2.18,z)
    h=np.maximum(0.,.5-z)
    q=np.zeros(n)
    initial=dx*np.sum(h)
    # Same Peregrine increment operator as r014_dispersion, switch from .10 to .30 m.
    d=h.copy()
    diag=np.ones(n)
    low=np.zeros(n)
    up=np.zeros(n)
    if filtered:
        for i in range(1,n-1):
            w=min(1.,max(0.,(d[i]-.1)/.2))*min(1.,max(0.,(x[i]-1.)/2.))
            low[i]=w*d[i]*(d[i]/6-d[i-1]/2)/dx**2
            diag[i]+=w*2/3*(d[i]/dx)**2-low[i]*up[i-1]
            up[i]=w*d[i]*(d[i]/6-d[i+1]/2)/dx**2/diag[i]
    inc=np.zeros(n)
    vel=np.zeros(n)
    rate=round(8/dx)
    dt=1./rate
    ts=np.zeros((duration*rate,8))
    gauges=np.array([8.33,10.33,12.33,14.83,16.92])
    bal=cfl=vol=back=added=out=0.
    kappa=sqrt(3*amp/(4*.5**3))
    C=sqrt(G*(.5+amp))
    for k in range(duration*rate):
        time=(k+.5)*dt
        eta=amp/cosh(kappa*C*(time-4.))**2 if time<8 else 0.
        inlet=C*eta
        # Prescribed mass, momentum from inflow ghost, reflecting after generation.
        lz=0.
        lh=.5+eta if time<8 else h[0]
        lu=inlet/lh if time<8 else (-q[0]/h[0])
        prev=mom=0.
        for j in range(n+1):
            rh=h[j] if j<n else lh
            rz=z[j] if j<n else lz
            ru=(q[j]/rh if rh>1e-10 else 0.) if j<n else lu
            step=max(lz,rz)
            a=max(0.,lh+(lz-step))
            b=max(0.,rh+(rz-step))
            speed=max(abs(lu)+sqrt(G*a),abs(ru)+sqrt(G*b))
            cfl=max(cfl,speed*dt/dx)
            f=.5*(lu*a+ru*b-speed*(b-a))
            m=.5*(lu**2*a+ru**2*b+.5*G*(a*a+b*b)-speed*(ru*b-lu*a))
            if j==0:
                f=inlet
                added+=dt*f
            else:
                hn=lh-dt/dx*(f-prev)
                if hn < -1e-12 or not np.isfinite(hn):
                    raise ArithmeticError('invalid depth')
                h[j-1]=max(0.,hn)
                tmp=q[j-1]-dt/dx*(m-.5*G*a*a-mom)
                q[j-1]=tmp/(1.+dt*cf*abs(tmp)/hn**2) if hn>1e-10 else 0.
                vel[j-1]=lu
            if j==face:
                vol+=max(0.,f)*dt
                back+=max(0.,-f)*dt
                ts[k,6]=f*1000
            if j==n: out+=dt*f
            prev=f
            mom=m-.5*G*b*b
            lh,lz,lu=rh,rz,ru
        if filtered:
            for j in range(n):
                if d[j]>.1 and h[j]<1e-5: raise ArithmeticError('dry filter')
                delta=(q[j]/h[j] if h[j]>1e-10 else 0.)-vel[j]
                inc[j]=(delta-low[j]*inc[j-1])/diag[j]
            for j in range(n-2,0,-1):
                inc[j]-=up[j]*inc[j+1]
                if d[j]>.1: q[j]=h[j]*(vel[j]+inc[j])
        bal=max(bal,abs(dx*np.sum(h)-initial-added+out))
        if cfl>.5:
            print('CFL failure',dx,cf,filtered,time,cfl,np.argmax(np.abs(vel)),np.max(np.abs(vel)))
            raise ArithmeticError('CFL')
        ts[k,0]=(k+1)*dt
        for j,station in enumerate(gauges):
            a=station/dx-.5
            i=int(a)
            l=h[i]+(z[i]-.5 if j<4 else 0.)
            r=h[i+1]+(z[i+1]-.5 if j<4 else 0.)
            ts[k,j+1]=1000*(l+(a-i)*(r-l))
        ts[k,7]=1000*(vol-back)
    return ts,bal,cfl,added,back,out


def evaluate(args):
    dx,cf,filt=args
    t,bal,cfl,net,back,out=simulate(dx,cf,filt)
    name=('filtered' if filt else 'SWE')+('_drag' if cf else '')
    obs=np.genfromtxt(OUT/'uk_fig17.csv',delimiter=',',names=True)
    def reference(j):
        data=obs[obs['x_m']==SITES[j]]
        return np.interp(grid,data['t_s'],data['mm'])
    grid=np.arange(1,4001)/100.
    ref=np.stack([reference(j) for j in range(5)],axis=1)
    sampled=np.stack([np.interp(grid,t[:,0],v) for v in t[:,1:].T],axis=1)
    rows=[]
    for tag,lo,hi in [('main',0,14),('late',20,40),('all',0,40)]:
        sel=(grid>lo)&(grid<=hi)
        for j,site in enumerate(SITES):
            actual,pred=ref[sel,j],sampled[sel,j]
            rows.append(dict(model=name,dx=dx,window=tag,site_m=site,ref_peak_mm=actual.max(),
                        pred_peak_mm=pred.max(),ref_t=grid[sel][np.argmax(actual)],
                        pred_t=grid[sel][np.argmax(pred)],rmse_mm=np.mean((actual-pred)**2)**.5))
    if dx in [.005,.0025]:
        np.savetxt(OUT/('uk_'+name+('_fine' if dx==.0025 else '')+'.csv'),np.column_stack([grid,sampled]),delimiter=',',
                   header='t_s,g1_mm,g2_mm,g3_mm,g4_mm,crest_mm,q_Lsm,net_Lm',comments='',fmt='%.8g')
    stats=dict(model=name,dx=dx,cf=cf,main_Lm=sampled[1399,-1],net_Lm=t[-1,-1],
               ref_Lm=30.6,relative=t[-1,-1]/30.6-1,mass_error=bal,cfl=cfl,net_input=net,
               reverse=back,outflow=out,lag_s=rows[4]['pred_t']-rows[0]['pred_t'],
               ref_lag_s=rows[4]['ref_t']-rows[0]['ref_t'])
    print(name,dx,round(stats['net_Lm'],3),round(stats['lag_s'],3),flush=True)
    return stats,rows


if __name__=='__main__':
    with ThreadPoolExecutor(4) as pool:
        results=list(pool.map(evaluate,[(dx,c,f) for dx in [.01,.005,.0025] for c in [0.,.008] for f in [False,True]]))
    save('uk_metrics.csv',[s for s,r in results])
    save('uk_gauges.csv',[v for s,r in results for v in r])
