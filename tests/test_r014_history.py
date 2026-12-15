"""R014 development controls. These are numerical checks, not field validation."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from r014_swap_audit import verify
from r014_history import folds, features, metrics
from r014_history_audit import audit, read
from r014_prefixes import DEST, records, reconstruct
from r014_refine_controls import refined, same_mask, rerun


@pytest.mark.parametrize('split,n,train_n,test_n', [
    ('geometry',8,630,90), ('wave',3,480,240), ('both',24,420,30)])
def test_group_exclusions_and_coverage(split,n,train_n,test_n):
    ids,_ = records()
    coverage = np.zeros(len(ids),int)
    parts = list(folds(ids,split))
    assert len(parts) == n
    for train,test in parts:
        assert train.sum()==train_n and test.sum()==test_n
        for column,axis in enumerate(['geometry','wave']):
            if split in (axis,'both'):
                assert not set(ids[test,column]) & set(ids[train,column])
        np.testing.assert_array_equal(test[::2], test[1::2])
        np.testing.assert_array_equal(train[::2], train[1::2])
        coverage += test
    assert np.all(coverage==1)


def test_visible_arrays_and_degenerate_signals():
    ids,y = records()
    path = DEST/'prefixes.npz'
    x = features(ids,path)
    for name in ['static','unordered']:
        np.testing.assert_array_equal(x[name][::2],x[name][1::2])
    assert set(x['single'][:,-1]) == {5,10,15,35,40,45}
    assert np.unique(x['single'],axis=0).shape[0] == 720
    assert np.unique(x['last'],axis=0).shape[0] == 720
    np.testing.assert_array_equal(x['last'][:,4:], x['history'][:,-480:])
    np.testing.assert_array_equal(x['repeated'][:,4:],np.tile(x['last'][:,4:],(1,4)))
    with np.load(path,allow_pickle=False) as raw:
        assert set(raw.files)=={'ids','times','height_mm'}
        for i in [0, 475]:
            np.testing.assert_allclose(reconstruct((ids[i],y[i])),raw['height_mm'][i],atol=1e-5)


def test_metrics_count_both_sides_and_keep_wrong_pairs():
    y = np.array([False,False,False,True,True,True,True,False])
    p = np.array([0,0,1,0,1,0,1,0])
    assert metrics(y,p)==dict(correct=5, mixed=1, same=1,brier=.375)


def test_coarse_predictions_and_refined_labels():
    ids,peaks = records()
    y = peaks > .1
    fine = refined()
    controls = np.flatnonzero(same_mask(y))
    assert len(controls)==532
    i = controls[-1]
    assert rerun(ids[i])['peak_Lsm']==pytest.approx(fine[i],abs=1e-8)
    for name,rows in audit().items():
        assert read(DEST/(name+'.csv'))==[{k:str(v) for k,v in row.items()} for row in rows]
    assert np.sum(y[::2]!=y[1::2])==94
    assert np.sum(y != (fine>.1)) == 51
    assert np.sum((fine[::2]>.1) != (fine[1::2]>.1)) == 97


def test_double_swap_screen_keeps_failed_candidates():
    checked = verify()
    assert len(checked) == 13 and not any(r['stable_ambiguous'] for r in checked)
    assert read(DEST/'swap_check.csv') == [{k:str(v) for k,v in r.items()} for r in checked]
    for n, count in [(200,6),(400,7)]:
        rows = read(DEST/f'patterns_{n}.csv')
        assert len(rows) == 60 and sum(int(r['best_single'])<4 for r in rows) == count
