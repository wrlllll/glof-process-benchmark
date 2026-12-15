import json,sys,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from r014_input_check import DEST,OUT,variants,PAIRS
import numpy as np

def test_input_version_content():
    assert len(list((DEST/'observations').glob('*/*.json')))==64
    for p in (OUT/'inputs').glob('*.json'):
        obj=json.loads(p.read_text(encoding='utf8'))
        out=variants(obj)
        assert len(out)==8
        for name,v in out.items():
            assert v==json.loads((DEST/'observations'/name/p.name).read_text(encoding='utf8'))
            assert not {'item','group','peak_Lsm','first_s','label','volume_Lm'}.intersection(v)
        assert len(out['last_surface']['surface_mm'])==1
        assert out['last_surface']['surface_mm'][0]==out['all_surfaces']['surface_mm'][-1]
        assert sorted(out['ordered']['command_mm'])==out['unordered']['command_mm_sorted']

def test_prefix_separation():
    with (DEST/'distinguishable.csv').open() as fp:
        rows=list(csv.DictReader(fp))
    assert len(rows)==4
    for r,(i,j) in zip(rows,PAIRS):
        a,b=[variants(json.loads((OUT/f'inputs/{k:02}.json').read_text(encoding='utf8'))) for k in (i,j)]
        for key in a:
            assert int(r[key])==int(a[key]!=b[key])==int(key not in ('static','end','unordered'))
        delta=np.abs(np.array(a['last_surface']['surface_mm'],float)-np.array(b['last_surface']['surface_mm'],float))
        assert np.isfinite(delta).sum()==int(r['shared_cells'])
        assert np.nanmax(delta).round(1)==float(r['gap_max_mm'])
        assert (delta>=10).sum()==int(r['gaps_ge_10mm'])
