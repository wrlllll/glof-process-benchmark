"""Anonymous development stimuli, with targets kept outside the input folder."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import numpy as np
from r014_transfer import OUT,save
from r014_order import solve,train

# Intentionally selected after screening. Use no part for a held-out test.
DESIGN=[(200,5.,35.),(130,35.,5.),(215,-75.,-5.),(240,5.,35.),
        (200,35.,5.),(215,-5.,-75.),(240,35.,5.),(130,5.,35.)]
PUBLIC=OUT/'inputs'
TIMES=[2.4,4.,5.6,6.7]


def generate(job):
    i,dx=job
    F,a,b=DESIGN[i]
    steps=round(6/dx)
    cap=np.zeros((4,round(24/dx)))
    p,v,t,c,e,m,r,h,log=solve(a,1.2,65.,1.4,1.4,F*.001,dx,steps,3.,12.,True,b,14,.24,0.,True,10.,10.,cap)
    assert max(log[:round(6.7*steps),3])==0 and h==0
    if dx==.0025:
        x=(np.arange(cap.shape[1])+.5)*dx-12.
        bed=np.clip(.3+F/1000+x/3,0,.3+F/1000)
        # x=-11.975,...,-0.025 m. 50 mm cell averages, exclude all dry cells.
        wet=np.where(cap[:,:len(x)//2]>1e-6,cap[:,:len(x)//2]+bed[:len(x)//2]-.3,np.nan)
        surf=(1000*wet).reshape(4,-1,round(.05/dx)).mean(axis=2)
        sig=[round(1000*train(j/10,a,b,65.,10.,10.),3) for j in range(68)]
        item=dict(cutoff_s=6.7,stop_s=14.,threshold_Lsm=.1,depth_mm=300,
                  freeboard_mm=F,crest_mm=240,slope_H_per_V=3,source_m=-12.,
                  command_time_s=[j/10 for j in range(68)],command_mm=sig,
                  section_time_s=TIMES,section_x_m=[round(.05*j-11.975,3) for j in range(240)],
                  surface_mm=[[round(y,1) if np.isfinite(y) else None for y in row] for row in surf])
        (PUBLIC/f'{i+1:02d}.json').write_text(json.dumps(item,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
    return dict(item=i+1,dx=dx,F_mm=F,second=a,fourth=b,peak_Lsm=p,volume_Lm=v,first_s=t,cfl=c,
                mass_error=e,net_input=m,reverse=r,boundary_h=h,pre_peak=max(log[:round(6.7*steps),3]))


if __name__=='__main__':
    PUBLIC.mkdir(exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        for dx in [.0025,.005,.00125]:
            rows=list(pool.map(generate,[(i,dx) for i in range(8)]))
            save('key_'+str(round(1/dx))+'.csv',rows)
            print(dx,[round(row['peak_Lsm'],4) for row in rows],flush=True)

    # Additional sensitivity check on the mixed prototype pairs and two nearby offsets.
    DESIGN.extend([(220,-75.,-5.),(220,-5.,-75.),(225,-75.,-5.),(225,-5.,-75.)])
    with ThreadPoolExecutor(4) as pool:
        rows=list(pool.map(generate,[(i,.000625) for i in [0,4,2,5,8,9,10,11]]))
        save('extra_fine.csv',rows)
        print('fine',[round(r['peak_Lsm'],5) for r in rows])
