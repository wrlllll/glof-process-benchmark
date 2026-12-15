"""Refine the union of ambiguous groups from two complete grids, without reselection."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from itertools import product

from r014_history import write
from r014_history_audit import read
from r014_two_swaps import DEST, GROUPS, FBS, describe, job


def tables():
    keys = list(product(GROUPS, range(2), FBS))
    grids = {}
    for n in (200,400):
        data = read(DEST/f'swaps_{n}.csv')
        if any(float(r['dx']) != 1/n for r in data):
            raise ValueError('Grid mismatch')
        rows = describe(data)
        assert [(r['g'],r['w'],r['F_mm']) for r in rows] == keys
        assert read(DEST/f'patterns_{n}.csv') == [{k:str(v) for k,v in r.items()} for r in rows]
        grids[n] = dict(zip(keys, rows))
    selected = [key for key in keys if any(grid[key]['best_single'] < 4 for grid in grids.values())]
    return grids, selected


def verify():
    grids, selected = tables()
    data = read(DEST/'swaps_selected_800.csv')
    assert all(float(r['dx'])==.00125 for r in data)
    fine = describe(data)
    assert [(r['g'],r['w'],r['F_mm']) for r in fine] == selected
    grids[800] = dict(zip(selected, fine))
    result=[]
    for key in selected:
        patterns=[grids[n][key]['pattern'] for n in (200,400,800)]
        result.append(dict(g=key[0],w=key[1],F_mm=key[2],
            coarse=patterns[0],medium=patterns[1],fine=patterns[2],
            stable_ambiguous=int(len(set(patterns))==1 and grids[800][key]['best_single']<4)))
    return result


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--workers',type=int,default=4)
    args=parser.parse_args()
    _, selected=tables()
    print('Selected groups',len(selected),flush=True)
    jobs=[(*key,a,b,.00125) for key in selected for a,b in product(range(2),repeat=2)]
    with ThreadPoolExecutor(args.workers) as pool:
        data=list(pool.map(job,jobs))
    write(DEST/'swaps_selected_800.csv',data)
    write(DEST/'swap_check.csv',verify())
    print(verify())
