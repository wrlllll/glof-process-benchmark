"""D02 development only: equal unordered incident samples by construction."""
from pathlib import Path
from math import cos, pi, sqrt
import csv
import numpy as np
from numba import njit

OUT = Path(__file__).resolve().parents[1]/'artifacts/benchmark/r014/order'
G = 9.81
H = .30


@njit(cache=True)
def level(t, a, width):
    if abs(t)>=width/2:
        return 0.
    return .0005*a*(1+cos(2*pi*t/width))


@njit(cache=True)
def train(t,a,tail,main,lead,finish):
    return (level(t-.6,lead,.8)+level(t-2.,a,1.2)+level(t-3.4,main,1.4)
            +level(t-4.8,tail,1.2)+level(t-6.2,finish,.8))


@njit(cache=True, nogil=True)
def solve(a,wa,b,wb,sep,fb,dx,steps, slope=3., length=10., prescribed=True, tail=0., end_s=9, crest=.24, shoal=0., five=False, lead=10., finish=10., snapshots=None, six_levels=None, pair_width=0., downstream=12., centers=None, probe_windows=None, probe_values=None):
    # Boundary at -length, dry platform starts at 0; face at +crest.
    n = int(round((length+downstream)/dx))
    if probe_windows is not None and probe_values is not None:
        if probe_values.shape != (end_s*steps, len(probe_windows), 2):
            raise ValueError("Probe storage shape mismatch")
        for left, right in probe_windows:
            if not 0 <= left < right <= n:
                raise ValueError("Invalid probe bounds")
    elif probe_windows is not None or probe_values is not None:
        raise ValueError("Both probe windows and storage are required")
    face = int(round((length+crest)/dx))
    assert abs(face*dx-length-crest)<1e-8
    z = np.minimum(H+fb,np.maximum(0.,H+fb+((np.arange(n)+.5)*dx-length)/slope))
    if shoal:
        # Smooth submerged sill, zero at -9 and -5 m.
        for i in range(n):
            x=(i+.5)*dx-length
            if abs(x+7.)<2.:
                z[i]=shoal*(1.+cos(pi*(x+7.)/2.))/2.
    h = np.maximum(0.,H-z)
    q = h*0
    dt = 1./steps
    tfirst = -1.
    volume = peak = net = cfl = budget = rev = vmax = 0.
    m0 = np.sum(h)*dx
    log = np.empty((end_s*steps,4))
    for k in range(end_s*steps):
        t=(k+.5)*dt
        if centers is not None:
            eta=0.
            for center in centers:
                eta+=level(t-center, a, wa)
        elif six_levels is not None and pair_width>0.:
            pair=min(2,int(t/2.2))
            local=t-(.6+pair*2.2)
            second=int(local>pair_width/2)
            eta=level(local-second*pair_width, six_levels[2*pair+second], pair_width)
        elif six_levels is not None:
            # Six equal, non-overlapping 1 s cosine pulses. Original branches unchanged.
            j6 = min(5, int(t/1.1))
            eta=level(t-(.6+1.1*j6), six_levels[j6], 1.)
        elif five:
            eta=train(t,a,tail,b,lead,finish)
        else:
            eta=level(t-.9,a,wa)+level(t-.9-sep,b,wb)
            if tail!=0.:
                eta+=level(t-.9-2*sep,tail,wa)
        # Prescribe incident depth and right-going simple-wave discharge as the left exterior state.
        old_h=H+eta
        old_z=0.
        old_u=2*(sqrt(G*old_h)-sqrt(G*H))
        prev=0.
        mom=0.
        flux=0.
        for j in range(n+1):
            hj=h[j] if j<n else old_h
            uj=(q[j]/hj if hj>1e-10 else 0.) if j<n else -old_u
            zj=z[j] if j<n else old_z
            dz=max(old_z,zj)
            l=max(0.,old_h+(old_z-dz))
            r=max(0.,hj+(zj-dz))
            speed=max(abs(old_u)+sqrt(G*l),abs(uj)+sqrt(G*r))
            cfl=max(cfl,speed*dt/dx)
            f=.5*(old_u*l+uj*r-speed*(r-l))
            m=.5*(old_u**2*l+uj**2*r+.5*G*(l*l+r*r)-speed*(uj*r-old_u*l))
            if j==0:
                if prescribed:
                    f=old_h*old_u  # impose the mass flux itself, not the LLF approximation
                net+=dt*f
            else:
                hn=old_h-dt/dx*(f-prev)
                if hn < -1e-12 or not np.isfinite(hn):
                    raise ArithmeticError('invalid depth')
                h[j-1]=max(0.,hn)
                q[j-1]=q[j-1]-dt/dx*(m-.5*G*l*l-mom) if hn>1e-10 else 0.
            if j==face:
                flux=f
                if f>1.e-4 and tfirst<0:
                    tfirst=k*dt
                peak=max(f,peak)
                volume+=max(f,0.)*dt
                rev+=max(-f,0.)*dt
            prev=f
            mom=m-.5*G*r*r
            old_h,old_z,old_u=hj,zj,uj
        if cfl>.5:
            raise ArithmeticError('CFL violation')
        if snapshots is not None:
            for ix,stamp in enumerate((24,40,56,67)):
                if 10*(k+1)==stamp*steps:
                    # Only store prefix depth fields, no future extrema.
                    snapshots[ix,:]=h
        if probe_windows is not None and probe_values is not None:
            # Optional cell means after the update. Never used by the flux calculation.
            for probe in range(len(probe_windows)):
                left,right=probe_windows[probe]
                probe_values[k,probe,0]=np.mean(h[left:right])
                probe_values[k,probe,1]=np.mean(q[left:right])
        vmax=max(vmax,h[n-1])
        budget=max(budget,abs(dx*np.sum(h)-m0-net))
        log[k,:]=((k+1)*dt, eta*1000, (h[int(round(2./dx))]-H)*1000, flux*1000)
    return 1000*peak,1000*volume,tfirst,cfl,budget,net,rev,vmax,log


def dump(name, rows):
    OUT.mkdir(exist_ok=True,parents=True)
    with (OUT/name).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def one(params,dx=.02,steps=300,slope=3.,length=10.,prescribed=True):
    a,wa,b,wb,sep,fb=params
    results=[]
    for order,(x,u,y,v) in enumerate([(a,wa,b,wb),(b,wb,a,wa)]):
        peak,vol,first,cfl,err,net,back,end,trace=solve(x,u,y,v,sep,fb*.001,dx,steps,slope,length,prescribed)
        results.append(dict(a=a,wa=wa,b=b,wb=wb,sep=sep,fb_mm=fb,order=order,dx=dx,steps=steps,
                            slope=slope,length=length,peak_Lsm=peak,volume_Lm=vol,first_s=first,
                            max_cfl=cfl,mass_error=err,net_input=net,reverse=back,boundary_h=end))
    return results


TRIAL=[(20,1.,55,1.),(40,1.,55,1.),(25,.6,60,.6),(15,1.,60,.6),
       (30,1.2,50,.8),(30,1.4,50,1.4),(40,.8,60,1.2),(25,1.4,50,.8)]
WAVES=[(-30,1.4,50,1.4),(-35,1.,45,1.),(-20,1.6,45,1.),(-30,1.2,55,.8),
       (-15,1.4,45,1.4),(30,1.4,50,1.4),(25,1.,60,1.4),(35,1.2,65,1.4),
       (40,1.4,70,1.4),(30,1.4,60,1.4),(50,.6,60,1.4),(35,1.4,55,.6)]
FOCUS=(35,1.2,65,1.4,1.4,200)


def sweep():
    rows=[]
    for wave in WAVES:
        for sep in [1.4,1.8]:
            for fb in [50,70,90,110,130,150,170,190,200,215]:
                rows.extend(one((*wave,sep,fb),.01,600))
    dump('sweep.csv',rows)


def focus():
    rows=[]
    for dx,steps in [(.02,300),(.01,600),(.005,1200),(.005,1800),(.0025,2400),(.00125,4800),(.000625,9600)]:
        pair=one(FOCUS,dx,steps)
        rows+=pair
        print(dx,[r['peak_Lsm'] for r in pair],flush=True)
        dump('focus.csv',rows)
    for i,(a,w,b,v) in enumerate([FOCUS[:4],(*FOCUS[2:4],*FOCUS[:2])]):
        trace=solve(a,w,b,v,1.4,.20,.005,1200)[-1]
        np.savetxt(OUT/f'focus_trace_{i}.csv',trace,delimiter=',',fmt='%.12g',
                   header='end_s,incident_midpoint_mm,station_mm,crest_flux_Lsm',comments='')


def original():
    dump('trial.csv',[r for wave in TRIAL for s in [1.4,1.8] for f in [50,70,90,110,130]
                      for r in one((*wave,s,f),prescribed=False)])
    pars=[(30,1.4,50,1.4,1.4,110),(40,.8,60,1.2,1.4,130),(40,1.,55,1.,1.4,110),(30,1.4,50,1.4,1.4,120)]
    dump('trial_refine.csv',[r for p in pars for d,k in [(.02,300),(.01,600),(.005,1200),(.0025,2400)]
                            for r in one(p,d,k,prescribed=False)])


def screen():
    with (OUT/'sweep.csv').open() as fp:
        records=list(csv.DictReader(fp))
    details=[]
    for i in range(0,len(records),2):
        first,second=records[i:i+2]
        flag=lambda row: float(row['peak_Lsm'])>.1
        if flag(first)==flag(second):
            continue
        params=tuple(float(first[k]) for k in ['a','wa','b','wb','sep','fb_mm'])
        for dx,steps in [(.005,1200),(.0025,2400)]:
            pair=one(params,dx,steps)
            keep=flag(first)==flag(pair[0]) and flag(second)==flag(pair[1])
            details.extend(dict(pair_id=i//2,kept=int(keep),**r) for r in pair)
            dump('screen.csv',details)
            if not keep:
                break


if __name__=='__main__':
    sweep()
    screen()
    focus()
    original()
