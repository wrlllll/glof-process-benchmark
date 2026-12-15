"""Post-hoc shortcut audit. Never treat the screened quartets as independent tests."""
import argparse
import numpy as np
from r014_order import train
from r014_margin import ORDERS, ROOT, read, groups, write
from r014_rank_check import NEW
from r014_rank_stress import extended


def visible(w):
    values=[]
    for a,b in ORDERS:
        lead,end,c,x,y=NEW[w]
        if a: lead,end=end,lead
        if b: x,y=y,x
        values.append([round(1000*train(t/10,x,y,c,lead,end),3) for t in range(68)])
    return np.array(values)


def probe():
    keep=[r['w'] for r in extended() if r['band_ok']]
    if keep!=[0,4]:
        raise ValueError('Revisit the post-hoc rule on this changed selection')
    result=[]
    # The cutoff was chosen after inspecting the retained amplitudes.
    for name in ('rank_200','rank_400','rank_800','rank_extra_400_2','rank_extra_1600_1','rank_extra_3200_1'):
        d=groups(read(name))
        for (w,f,n,s),(q,pre) in d.items():
            x=visible(w)
            y=q>.1
            np.testing.assert_array_equal(np.sort(x),np.tile(np.sort(x[0]),(4,1)))
            oracle=max(sum(max(np.bincount(y[col==v].astype(int))) for v in np.unique(col))
                       for col in x.T)
            p=(x[:,6]>35) | (x[:,20]>35)
            result.append(dict(source=name,w=w,selected=int(w in keep),n=n,scale=s,
                               always_yes=int(y.sum()),single_upper=int(oracle),
                               two_correct=int(sum(y==p)),all_four=int(np.all(y==p))))
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    data=probe()
    if args.write:
        write(ROOT/'shortcuts.csv',data)
    if read('shortcuts')!=[{k:str(v) for k,v in r.items()} for r in data]:
        raise ValueError('Shortcut audit mismatch')
    for name in dict.fromkeys(r['source'] for r in data):
        rows=[r for r in data if r['source']==name]
        print(name,len(rows)*4,*(sum(r[k] for r in rows) for k in ('always_yes','single_upper','two_correct','all_four')))
