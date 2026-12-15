"""Recompute denominators and grid stability, including all rejection paths."""
import numpy as np
from r014_transfer import OUT,save
from r014_review_plots import read


def mixed(a,threshold=.1):
    y=(a['peak_Lsm']>threshold).reshape(-1,2)
    return y[:,0]!=y[:,1]


def rows():
    first=read('all')
    second=read('refine_400')
    last=read('refine_800')
    keys=['g','w','F_mm','order']
    cohort=first[np.repeat(mixed(first),2)]
    for x in [second,last]:
        for k in keys: assert np.array_equal(cohort[k],x[k])
    for geo in [-1,*range(8)]:
        sel=lambda arr:arr if geo==-1 else arr[arr['g']==geo]
        full=sel(first)
        B,C=sel(second),sel(last)
        ok=mixed(B)&mixed(C)
        yield dict(g=geo,n=len(full)//2,candidates=sum(mixed(full)),mixed_2_5=sum(mixed(B)),
                   mixed_1_25=sum(mixed(C)),all_three=sum(ok),
                   fourth_higher_pass=sum(ok&(C['peak_Lsm'][1::2]>.1)),
                   same_both_above=sum(np.all((full['peak_Lsm']>.1).reshape(-1,2),axis=1)),
                   same_both_below_or_equal=sum(np.all((full['peak_Lsm']<=.1).reshape(-1,2),axis=1)))


def wet():
    data=read('uk_fig17')
    g=data[data['x_m']==16.92]
    models=['SWE','SWE_drag','filtered','filtered_drag']
    for name in ['fig17',*models]:
        r=g if name=='fig17' else read('uk_'+name+'_fine')
        h=r['mm' if name=='fig17' else 'crest_mm']
        for lo,hi in [(0,14),(20,40)]:
            for mm in [2,5,10,20]:
                times=r['t_s'][(h>=mm)&(r['t_s']>lo)&(r['t_s']<=hi)]
                yield dict(source=name,start_s=lo,end_s=hi,depth_mm=mm,first_sample_s=times[0] if len(times) else '')


def shortcut():
    # Post hoc diagnostic. Read one time point from one input at a time.
    data=read("signals")["mm"].reshape(3,2,68)
    y=read("all")
    z=read("refine_800")
    final=mixed(z)&mixed(read("refine_400"))
    for name,d,mask in [("all_5",y,np.ones(len(y)//2,dtype=bool)),
                        ("mixed_5",y,mixed(y)),("same_5",y,~mixed(y)),
                        ("retained_1.25",z,final)]:
        p=d[np.repeat(mask,2)]
        truth=p["peak_Lsm"]>.1
        for i,gt in [(20,False),(48,True)]:
            x=data[p["w"],p["order"],i]
            pred=(x>20) if gt else (x<20)
            correct=pred==truth
            yield dict(subset=name,t=i/10,rule="gt20" if gt else "lt20",total_cases=len(p),
                       correct=int(correct.sum()),pairs=len(p)//2,
                       both=int(correct.reshape(-1,2).all(axis=1).sum()))


if __name__=='__main__':
    save('shortcut.csv',shortcut())
    save('uk_depth.csv',wet())
    save('counts.csv',rows())
    print(list(rows())[0])
