"""Replay all screen decisions. Fixed diagnostics, not field thresholds."""
import argparse
import numpy as np
from r014_margin import ROOT, LIMIT, BAND, groups, read, run, choose, single_bound, write
from r014_margin_followup import remaining


def load_groups():
    initial=groups(read('coarse'))
    top,other=choose(initial),remaining(initial)
    grids=[{(w,f):v for (w,f,n,s),v in initial.items()}]
    for name,n,s in [('medium',400,1),('half_dt',400,2),('fine',800,1)]:
        merged={}
        for prefix,keys in [('',top),('other_',other)]:
            g=groups(read(prefix+name))
            if set(g)!={(w,f,n,s) for w,f in keys}:
                raise ValueError('Unexpected group or grid')
            merged.update({(w,f):g[w,f,n,s] for w,f in keys})
        grids.append(merged)
    return top, grids


def summarize(qs):
    q=np.asarray(qs)
    if np.any(~np.isfinite(q)) or q.ndim!=2 or q.shape[1]!=4:
        raise ValueError('Invalid group')
    y=q>LIMIT
    stable=bool(np.all(y==y[0]))
    margin=float(np.min(abs(q-LIMIT)))
    passed=stable and margin>=BAND and single_bound(y[0])<4
    return dict(stable=int(stable),margin=margin,screen=int(passed))


def patterns(arr):
    return ''.join(str(int(v>LIMIT)) for v in arr)


def audit(extra=False):
    top, grids=load_groups()
    rows=[]
    selected=[]
    for key in sorted(grids[-1]):
        values=[d[key] for d in grids]
        qs=[q for q,p in values]
        if any(pre!=0 for _,pre in values):
            raise ValueError('Premature flow')
        result=summarize(qs)
        if result['screen']:
            selected.append(key)
        rows.append(dict(w=key[0],F_mm=key[1],initial_pick=int(key in top),
            coarse=patterns(qs[0]),medium=patterns(qs[1]),half_dt=patterns(qs[2]),
            fine=patterns(qs[3]),**result))
    if extra:
        fine=groups(read('extra'))
        if set(fine)!={(w,f,1600,1) for w,f in selected}:
            raise ValueError('Missing or unselected extra result')
        for row in rows:
            w,f=row['w'],row['F_mm']
            row.update(extra='',margin_all='',stable_all='',screen_all='')
            if (w,f) in selected:
                q,pre=fine[w,f,1600,1]
                if pre!=0:
                    raise ValueError('Premature flow')
                ans=summarize([d[w,f][0] for d in grids]+[q])
                row.update(extra=patterns(q),margin_all=ans['margin'],
                           stable_all=ans['stable'],screen_all=ans['screen'])
    return selected,rows


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--simulate',action='store_true')
    p.add_argument('--workers',type=int,default=4)
    args=p.parse_args()
    keys,_=audit()
    if args.simulate:
        run('extra',keys,1600,1,args.workers)
    _,results=audit(extra=True)
    if args.simulate:
        write(ROOT/'screen.csv',results)
    if read('screen')!=[{k:str(v) for k,v in row.items()} for row in results]:
        raise ValueError('Screen mismatch')
    print(len(results),'candidates,',len(keys),'further checked,',
          sum(r['screen_all']==1 for r in results),'retained')
