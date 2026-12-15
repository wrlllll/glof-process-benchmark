"""Development-only numerical and data quality checks for the fifth review."""
from itertools import product
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from r014_hrw import classify
from r014_margin import groups, read, run_one, signals, single_bound
from r014_margin_audit import audit, summarize
from r014_rank_check import simulate, result
from r014_rank_stress import extended
from r014_round5 import reproduce
from r014_sparse_probe import probe


def test_all_single_time_bounds():
    for w in range(8):
        x=signals(w)
        np.testing.assert_array_equal(np.sort(x),np.tile(np.sort(x[0]),(4,1)))
        assert len(np.unique(x[:,[6,20]],axis=0))==4
        for values in product(range(2),repeat=4):
            y=np.array(values)
            # Exhaust the best classifier on each possible one-time observation.
            best=max(sum(np.bincount(y[c==v]).max() for v in np.unique(c)) for c in x.T)
            assert single_bound(y)==best


def test_near_boundary_and_flip_are_different():
    near=summarize([[0,.2,0,0],[.09,.2,0,0]])
    assert near['stable']==1 and near['screen']==0
    assert not summarize([[0,.2,0,0],[.19,.2,0,0]])['stable']
    assert summarize([[0,.2,0,0],[.03,.2,0,0]])['screen']
    assert not summarize([[0,.2,0,.2]])['screen']
    assert not result(0, [[0,.3,.3,.1]]*3,0)['same_unique']
    assert not result(0, [[0,.3,.1,.1]]*3,.001)['qualified']


def test_no_lost_or_shuffled_cases():
    r=read('coarse')
    assert len(groups(r))==72
    with pytest.raises(ValueError):
        groups(r[:-1])
    with pytest.raises(ValueError):
        groups([r[1],r[0],*r[2:]])
    with pytest.raises(ValueError):
        groups(r+r[:4])
    keys,s=audit(extra=True)
    assert keys==[(4,180),(6,200)] and len(s)==14
    assert [(r['w'],r['F_mm']) for r in s if r['screen_all']==1]==[(6,200)]
    for name,rows in reproduce().items():
        assert read(name)==[{k:str(v) for k,v in row.items()} for row in rows]
    assert read('rank_extended')==[{k:str(v) for k,v in row.items()} for row in extended()]


def test_recompute_main_and_transfer_from_parameters():
    coarse=groups(read('coarse'))
    new=groups(read('rank_200'))
    for w,fb,a,b in [(6,200,0,1),(2,160,1,0)]:
        assert run_one((w,fb,a,b,200,1))['future']==pytest.approx(
            coarse[w,fb,200,1][0][2*a+b],abs=1e-8)
        assert simulate((w,a,b,200))['future']==pytest.approx(
            new[w,160,200,1][0][2*a+b],abs=1e-8)


def test_fine_stress_changes_two_events_and_keeps_the_top():
    r=[r for r in read('neighborhood') if int(r['F_mm'])==200]
    assert [x['pattern'] for x in r]==['0100']*5+['0111']
    assert all(np.argmax([float(x['q'+k]) for k in ('00','01','10','11')])==1 for x in r)
    assert float(r[-1]['margin']) < .05
    assert sum(int(r['qualified']) for r in read('rank_summary'))==5


def test_external_data_flags_are_not_event_labels():
    data=read('hrw')
    assert len(data)==95 and sum(int(r['paired']) for r in data)==92
    assert all('target' not in r for r in data)
    assert len(read('hrw_repeats'))==4
    assert all(r['contrast']=='0' for r in read('hrw_repeats'))
    assert sum(r['base']=='quiet' for r in data)==10
    assert sum(r['reason']=='eligible' for r in data)==84
    assert len([r for r in data if r['half']==r['base']==r['double']=='quiet'])==5
    assert all(r['base']=='excluded' for r in data if r['reason']!='eligible')
    assert classify(False,0,0,0,1)=='excluded'
    assert classify(True,.1,0,.5,1)=='unclear'
    assert classify(True,10,.2,.001,1)=='unclear'
    assert classify(True,10,7,.5,1)=='active'


def test_sparse_rule_is_only_perfect_after_screening():
    assert [r['w'] for r in extended() if r['band_ok']]==[0,4]
    data=probe()
    assert read('shortcuts')==[{k:str(v) for k,v in r.items()} for r in data]
    assert all(r['two_correct']==4 and r['single_upper']==3 for r in data if r['selected'])
    assert all(len(r['patterns'].split('|'))==6 for r in extended() if r['band_ok'])
    all_cases=[r for r in data if r['source']=='rank_800']
    assert sum(r['two_correct'] for r in all_cases)==27
    assert sum(r['always_yes'] for r in all_cases)==29
