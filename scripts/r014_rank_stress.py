"""Post hoc. Keep the original 3-grid protocol separate from all further checks."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from r014_rank_check import ROOT, GRIDS, ORDERS, groups, read, write, score, result, simulate
from r014_margin_audit import summarize, patterns


def cases():
    return [(400,2,list(range(8))), (1600,1,list(range(8))),
            (3200,1,[r['w'] for r in score() if r['same_binary_and_ambiguous']])]


def extended():
    data=[groups(read('rank_'+str(n))) for n in GRIDS]
    for n,scale,ws in cases():
        batch=groups(read(f'rank_extra_{n}_{scale}'))
        if set(batch)!={(w,160,n,scale) for w in ws}:
            raise ValueError('Unexpected batch')
        data.append(batch)
    rows=[]
    for w in range(8):
        runs=[v for grid in data for key,v in grid.items() if key[0]==w]
        qs,pre=zip(*runs)
        answer=result(w,qs,max(pre))
        detail=summarize(qs)
        rows.append(dict(**answer,patterns='|'.join(patterns(q) for q in qs),
                         min_margin=detail['margin'],band_ok=int(detail['screen'] and max(pre)==0)))
    return rows


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--simulate',action='store_true')
    parser.add_argument('--workers',type=int,default=4)
    args=parser.parse_args()
    if args.simulate:
        for n,scale,ws in cases():
            print(n,scale,ws,flush=True)
            with ThreadPoolExecutor(args.workers) as pool:
                rows=list(pool.map(simulate,[(w,a,b,n,scale) for w in ws for a,b in ORDERS]))
            write(ROOT/f'rank_extra_{n}_{scale}.csv',rows)
        write(ROOT/'rank_extended.csv',extended())
    if read('rank_extended')!=[{k:str(v) for k,v in r.items()} for r in extended()]:
        raise ValueError('Unexpected extra results')
    print('Verified extension')
