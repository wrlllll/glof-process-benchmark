"""Secondary audit: exhaust the remaining coarse candidates without reranking."""
import argparse
from r014_margin import choose, groups, read, run, single_bound, LIMIT


def remaining(coarse):
    initial=set(choose(coarse))
    return sorted((w,f) for (w,f,n,s),(q,pre) in coarse.items()
                  if pre==0 and single_bound(q>LIMIT)<4 and (w,f) not in initial)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers',type=int,default=4)
    args=parser.parse_args()
    selected=remaining(groups(read('coarse')))
    print(selected,flush=True)
    for name,n,s in [('medium',400,1),('half_dt',400,2),('fine',800,1)]:
        run('other_'+name,selected,n,s,args.workers)
