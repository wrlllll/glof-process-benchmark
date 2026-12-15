"""Recheck R014 numerical screen, sensitivity grid and external signal summary."""
import argparse
from collections import Counter
import numpy as np

from r014_hrw import classify
from r014_margin import ROOT, groups, read, signals, single_bound, write, LIMIT
from r014_margin_audit import audit, load_groups, patterns
from r014_rank_check import score, result


def neighborhood():
    _, grids = load_groups()
    all_results = {}
    for grid,(n,s) in zip(grids,[(200,1),(400,1),(400,2),(800,1)]):
        all_results[6,200,n,s] = grid[6,200]
    all_results.update(groups(read('extra')))
    for fn in ['offset','neighbors_200_1','neighbors_400_1','neighbors_400_2',
               'neighbors_800_1','neighbors_1600_1','stress']:
        current=groups(read(fn))
        if set(current) & set(all_results):
            raise ValueError('Duplicate configuration')
        all_results.update(current)
    levels=[195,200,205,210]
    expected={(6,f,n,s) for f in levels for n,s in [(200,1),(400,1),(400,2),(800,1),(1600,1)]}
    assert set(all_results) == expected | {(4,180,1600,1),(6,200,3200,1)}
    rows=[]
    for key,(q,pre) in sorted(all_results.items()):
        w,f,n,s=key
        if w!=6:
            continue
        if pre!=0:
            raise ValueError('Nonzero pre-cutoff discharge')
        rows.append(dict(F_mm=f,dx_mm=1000/n,dt_reduction=s,
                    **{'q'+str(i//2)+str(i%2):v for i,v in enumerate(q)},
                    pattern=patterns(q),best_single=single_bound(q>LIMIT),
                    margin=float(min(abs(q-LIMIT)))))
    return rows


def reproduce():
    _,screen=audit(extra=True)
    assert read('screen')==[{k:str(v) for k,v in row.items()} for row in screen]
    for w in range(8):
        sig=signals(w)
        assert np.all(np.sort(sig)==np.sort(sig[0]))
        assert len(np.unique(sig[:,[6,20]],axis=0))==4
        assert all(len(np.unique(column))<=2 for column in sig.T)
    controls=neighborhood()
    _,grids=load_groups()
    initial=[]
    for key in sorted(grids[-1]):
        qs,pre=zip(*(g[key] for g in grids))
        initial.append(dict(F_mm=key[1],**result(key[0],qs,max(pre))))
    hrw=read('hrw')
    if len(set(r['run'] for r in hrw))!=len(hrw):
        raise ValueError('Duplicate experiment')
    for r in hrw:
        for name,k in [('half',.5),('base',1.),('double',2.)]:
            tag=classify(r['reason']=='eligible',float(r['tank_abs_mm']),float(r['rise_mm']),
                         float(r['crest_delta'] or 'nan'),k)
            if tag!=r[name]:
                raise ValueError('Signal assignment drift')
    counts=[]
    for name in ('half','base','double'):
        c=Counter(r[name] for r in hrw)
        counts.append(dict(band=name,**{key:c[key] for key in ('quiet','unclear','active','excluded')}))
    eligible=[r for r in hrw if r['reason']=='eligible']
    blocks=[]
    for config in sorted(set(r['run'][8:] for r in eligible)):
        group=[r for r in eligible if r['run'][8:]==config]
        if len(group)<2:
            continue
        blocks.append(dict(config=config,ids='|'.join(r['run'][:7] for r in group),
            seeds='|'.join(r['seed'] for r in group),base='|'.join(r['base'] for r in group),
            rises_mm='|'.join(r['rise_mm'] for r in group),
            contrast=int({'quiet','active'} <= {r['base'] for r in group})))
    return {'neighborhood':controls,'hrw_counts':counts,'hrw_repeats':blocks,
            'rank_initial':initial,'rank_summary':score()}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--write',action='store_true')
    args=p.parse_args()
    for name,rows in reproduce().items():
        if args.write:
            write(ROOT/(name+'.csv'),rows)
        if read(name)!=[{k:str(v) for k,v in row.items()} for row in rows]:
            raise ValueError(f'Unexpected {name} output')
        print('Verified',name,len(rows))
