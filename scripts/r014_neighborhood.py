"""Post-hoc sensitivity grid. 195 and 205 first, then complete the 205-centred interval."""
import argparse
from r014_margin import run


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--reuse-offset',action='store_true')
    args=parser.parse_args()
    if not args.reuse_offset:
        run('offset',[(6,195),(6,205)],1600,1,args.workers)
    for n,scale in [(200,1),(400,1),(400,2),(800,1),(1600,1)]:
        levels=[210] if n==1600 else [195,205,210]
        run(f'neighbors_{n}_{scale}',[(6,f) for f in levels],n,scale,args.workers)
