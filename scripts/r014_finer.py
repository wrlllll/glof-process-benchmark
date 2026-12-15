"""Stress-test the sole 4-grid candidate, without replacing the previous thresholds."""
from argparse import ArgumentParser
from r014_margin import run
from r014_margin_audit import audit

if __name__ == '__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--workers',type=int,default=4)
    args=parser.parse_args()
    _,rows=audit(extra=True)
    keys=[(r['w'],r['F_mm']) for r in rows if r['screen_all']==1]
    if keys != [(6,200)]:
        raise ValueError('Original selection changed')
    run('stress',keys,3200,1,args.workers)
