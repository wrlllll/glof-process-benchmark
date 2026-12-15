"""Development diagnostics. No test here establishes physical validation."""
from pathlib import Path
import sys
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from r014_order import OUT, WAVES, one, FOCUS
from r014_triplet import visible, triple
from r014_baselines import members,series
from r014_dispersion import bands, make_filter


def read(name):
    return np.genfromtxt(OUT/(name+'.csv'),names=True,delimiter=',',encoding='utf8',dtype=None)


def test_prescribed_equivalence_and_cutoffs():
    for wave in WAVES:
        for sep in [1.4,1.8]:
            a,b=[series(wave,sep,i) for i in range(2)]
            assert len(a)==len(b)==37 and a[-1]==b[-1]==0
            assert np.array_equal(np.sort(a),np.sort(b))
            assert not np.array_equal(a,b)
    rows=read('sweep')
    assert len(rows)==480
    assert max(abs(rows['net_input'][::2]-rows['net_input'][1::2]))<1e-12
    assert max(rows['mass_error'])<1e-10
    assert max(rows['boundary_h'])==0
    assert min(rows['first_s'][rows['first_s']>=0])>3.6
    for order,r in enumerate(one(FOCUS,.01,600)):
        item=rows[(rows['a']==35)&(rows['b']==65)&(rows['fb_mm']==200)&(rows['sep']==1.4)&(rows['order']==order)]
        assert len(item)==1 and r['peak_Lsm']==pytest.approx(item['peak_Lsm'][0],abs=1e-9)


def test_fixed_peak_counterexample_and_threshold_caveat():
    a,b=visible(35,5),visible(5,35)
    assert len(a)==46 and a!=b and sorted(a)==sorted(b)
    assert np.argmax(a)==np.argmax(b)==23 and a[-1]==b[-1]==0
    left,right=[triple(x,y,210,.005,1200) for x,y in [(35,5),(5,35)]]
    assert left[5]==pytest.approx(right[5],abs=1e-11)
    assert left[0]<.1<right[0] and right[2]>4.5
    r=read('triplet')
    case=r[r['freeboard_mm']==210]
    assert np.all(case['peak_Lsm'][:2]<.1)
    assert np.all(case['peak_Lsm'][2::2]<.1) and np.all(case['peak_Lsm'][3::2]>.1)
    assert .01<case['peak_Lsm'][-2]<.1


def test_refinement_follows_every_mixed_pair():
    pairs=read('sweep')['peak_Lsm'].reshape(-1,2)>.1
    idx=np.flatnonzero(pairs[:,0]!=pairs[:,1])
    rows=read('screen')
    for dx in [.005,.0025]:
        d=rows[rows['dx']==dx]
        assert np.array_equal(d['pair_id'][::2],idx)
        keep=np.all((d['peak_Lsm'].reshape(-1,2)>.1)==pairs[idx],axis=1)
        assert np.array_equal(keep,d['kept'][::2])
        idx=idx[keep]
    assert len(idx)==5


def test_scores_from_predictions():
    r=read('predictions')
    for s in read('scores'):
        d=r[(r['model']==s['model'])&(r['threshold']==s['threshold'])]
        assert len(d)==480
        assert np.array_equal(d['row_id'],np.arange(480))
        assert np.array_equal(d['group'][::2],d['group'][1::2])
        assert np.mean((d['prob']-d['y'])**2)==pytest.approx(s['brier'])
        if s['model'] in ['static','last','maximum','unordered']:
            np.testing.assert_array_equal(d['prob'][::2],d['prob'][1::2])
        for group in np.unique(d['group']):
            assert sum(d['group']==group)==40
    for row in read('folds'):
        group=row['group']
        expected=40*sum(members(WAVES[group]).isdisjoint(members(w)) for w in WAVES)
        assert row['n_train']==expected and row['n_test']==40


def test_operator_and_unmodified_noaa_control():
    bed=-np.ones(21)
    matrix=bands(bed,.5,.2)
    np.testing.assert_allclose(matrix[:,10],[-4/3,1+8/3,-4/3])
    q=np.ones(21)
    make_filter(bed,.5,.2)(np.ones(21),q,np.zeros(21))
    np.testing.assert_allclose(q,1.)
    source=np.genfromtxt(OUT.parent/'beach_metrics.csv',delimiter=',',names=True,encoding='utf8',dtype=None)
    for row in read('dispersion_scores'):
        if row['method']!='SWE' or row['cfl']!=.42: continue
        prev=source[(source['H']==row['H'])&(source['dx']==row['dx'])&(source['velocity']=='travelling')&(source['t']==row['t'])]
        assert len(prev)==1
        assert row['rmse_h_by_H']==pytest.approx(prev[0]['rmse_h_by_H'],abs=1e-12)
