"""Recheck published diagnostics and prefix-only stimuli. No evidence of safety."""
from pathlib import Path
import sys
import json
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from r014_transfer import OUT,incident,case
from r014_uk import simulate
from r014_review_plots import read
from r014_diagnostics import rows,shortcut,mixed


def test_grid_counts_and_one_sample_shortcut():
    a=read('all')
    assert len(a)==720
    assert list(rows())[0]==dict(g=-1,n=360,candidates=94,mixed_2_5=71,mixed_1_25=60,
      all_three=60,fourth_higher_pass=60,same_both_above=146,same_both_below_or_equal=120)
    assert [r['both'] for r in shortcut()]==[94,94,94,94,0,0,60,60]
    assert np.all(a['pre_peak']==0)
    for w in range(3):
        x,y=[incident(w,o) for o in [0,1]]
        assert len(x)==68 and x!=y and sorted(x)==sorted(y)
        assert x[:15]==y[:15] and x[27:42]==y[27:42] and x[54:]==y[54:]
        assert np.argmax(x)==np.argmax(y)==34
    assert case((5,0,160,0,.005))['peak_Lsm']==pytest.approx(a[(a['w']==0)&(a['F_mm']==160)&(a['g']==5)&(a['order']==0)]['peak_Lsm'][0],abs=1e-8)


def test_mass_cutoff_and_challenge():
    for name in ['all','refine_400','refine_800','challenge','challenge_refined','local','local_refined']:
        r=read(name)
        assert max(r['mass_error'])<1e-10 and max(r['boundary_h'])==0
        assert max(r['cfl'])<.5 and max(r['pre_peak'])==0
        np.testing.assert_allclose(r['net_input'][::2],r['net_input'][1::2],atol=1e-12,rtol=0)
    r=read('local_refined')
    assert len(r)==68 and sum(mixed(r[:34])&mixed(r[34:]))==1
    assert not mixed(read('challenge_refined')).any()


def test_no_targets_or_future_frames_in_model_inputs(tmp_path):
    from r014_review_plots import cards
    cards(output=tmp_path)
    keys=read('key_400')
    for i in range(8):
        item=json.loads((OUT/'inputs'/f'{i+1:02d}.json').read_text(encoding='utf8'))
        assert set(item)==set('cutoff_s stop_s threshold_Lsm depth_mm freeboard_mm crest_mm slope_H_per_V source_m command_time_s command_mm section_time_s section_x_m surface_mm'.split())
        assert max(item['command_time_s'])==max(item['section_time_s'])==item['cutoff_s']==6.7
        assert item['command_mm'][20]==keys['second'][i] and item['command_mm'][48]==keys['fourth'][i]
        assert item['freeboard_mm']==keys['F_mm'][i]
        assert (tmp_path/f'{i+1:02d}.png').read_bytes().startswith(b'\x89PNG')
        assert np.shape(item['surface_mm'])==(4,240)
        assert np.nanmax(np.abs(np.asarray(item['surface_mm'],dtype=float)))<=120
    early=read('key_800')
    fine=read('extra_fine')
    assert early[2]['peak_Lsm']<.1<fine[fine['item']==3]['peak_Lsm'][0]
    assert 0<fine[1]['peak_Lsm']<.1<fine[0]['peak_Lsm']


def test_grey_trace_and_observations():
    z=read('uk_fig17')
    assert len(np.unique(z['x_m']))==5
    for site in np.unique(z['x_m']):
        a=z[z['x_m']==site]
        assert np.all(np.diff(a['t_s'])>0) and a['t_s'][0]==0 and a['t_s'][-1]>=40
    peak=z[z['x_m']==16.92]
    assert abs(max(peak['mm'])-66)<1
    assert 15<max(peak[peak['t_s']>20]['mm'])<17
    assert 88<max(z[z['x_m']==8.33]['mm'])<91
    m=read('uk_metrics')
    assert len(m)==12 and np.all(m['ref_Lm']==30.6)
    np.testing.assert_allclose(m['relative'],m['net_Lm']/30.6-1)
    assert max(m['mass_error'])<1e-10 and max(m['cfl'])<.5
    for k in m[m['dx']==.0025]:
        t=read('uk_'+k['model']+'_fine')
        assert t['net_Lm'][-1]==pytest.approx(k['net_Lm'],abs=1e-6)


def test_uk_rest_and_rerun():
    t,m,c,n,r,o=simulate(.01,.008,True,0.,2)
    assert np.max(abs(t[:,1:]))<1e-7 and m<1e-10 and n==r==o==0
    t,m,c,n,r,o=simulate(.01,.008,True)
    assert t[-1,-1]==pytest.approx(32.0766,abs=.001) and c<.5
