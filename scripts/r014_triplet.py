"""Three prescribed pulses, central main peak locked; swap equal-width shoulders."""
import numpy as np
from r014_order import solve, dump, level, OUT


def triple(first,last,freeboard,dx,steps):
    return solve(float(first),1.2,65.,1.4,1.4,freeboard/1000,dx,steps,3.,10.,True,float(last),12)


def visible(first,last):
    return [round(1000*(level((i-9)/10,first,1.2)+level((i-23)/10,65.,1.4)
                        +level((i-37)/10,last,1.2)),3) for i in range(46)]


def run():
    rows=[]
    inputs=[]
    for a,b in [(35,5),(5,35)]:
        for i,eta in enumerate(visible(a,b)):
            inputs.append(dict(first_mm=a,last_mm=b,time_s=i/10,incident_mm=eta))
    dump('triplet_inputs.csv',inputs)
    for dx,steps in [(.01,600),(.005,1200),(.0025,2400),(.00125,4800),(.000625,9600)]:
        for fb in ([200,210,215,220] if dx>=.0025 else [210]):
            for a,b in [(35,5),(5,35)]:
                p,v,t,c,err,net,rev,bd,trace=triple(a,b,fb,dx,steps)
                rows.append(dict(first_mm=a,last_mm=b,freeboard_mm=fb,dx=dx,steps=steps,
                                 peak_Lsm=p,volume_Lm=v,first_s=t,cfl=c,mass_error=err,
                                 net_input=net,reverse=rev,boundary_h=bd))
                if dx==.0025 and fb==210:
                    np.savetxt(OUT/f'triplet_{a}.csv',trace,delimiter=',',fmt='%.12g',
                               header='end_s,incident_midpoint_mm,station_mm,crest_flux_Lsm',comments='')
            print(dx,fb,[round(r['peak_Lsm'],4) for r in rows[-2:]],flush=True)
            dump('triplet.csv',rows)


if __name__=='__main__':
    run()
