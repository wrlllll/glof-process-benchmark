"""Tests cover reproducibility and evidence boundaries, not physical certification."""
import csv
import json
import numpy as np
from scripts import r014_channel as model
from scripts.r014_figures import sustained, CREST, GUIDES


def table(name):
    with (model.OUT / name).open(encoding='utf8') as src:
        return list(csv.DictReader(src))


def test_ink_requires_consecutive_columns():
    rows = [dict(x_px=i, time_s=i/100, centre_mm=2.1) for i in [0,1,3,4,5]]
    assert sustained(rows,2) == .03
    assert sustained(rows,3) is None
    for name, channels in [('wave_lobes.csv', GUIDES),('crest_depth.csv', CREST)]:
        rows = table(name)
        assert {int(r['ch']) for r in rows} == set(channels)
        assert all(float(r['ink_low_mm']) <= float(r['centre_mm']) <= float(r['ink_high_mm']) for r in rows)
    assert all(float(r['earliest_2mm_s']) <= float(r['first_2mm_s']) <= float(r['latest_2mm_s'])
               for r in table('crest_summary.csv'))


def test_wet_dry_rest_and_ritter():
    coarse, fine = model.verify(.04), model.verify(.02)
    assert fine['rest_h_max_m'] < 1e-12 and fine['rest_q_max_m2s'] < 1e-12
    assert fine['ritter_relative_l1'] < coarse['ritter_relative_l1'] < .01


def test_static_control_and_conservation():
    a, b = [model.run(.02,.08,width)[0] for width in (1.6,5.2)]
    for row in [a,b]:
        assert abs(row['excess_m2']-.0516) < 1e-12
        assert row['min_h_m'] >= -1e-12
        assert row['mass_error_m2'] < 1e-11
        assert row['downstream_error_m2'] < 1e-11
        assert row['end_boundary_depth_m'] == 0
    assert a['peak_m2s'] > 1e-3 and b['peak_m2s'] == 0
    assert a['first_q_gt_0.0001_s'] > 4
    assert b['first_q_gt_0.0001_s'] is None


def test_late_frame_collision_depends_on_precision():
    rows = table('prefix_controls.csv')
    assert len(rows)==96
    for r in rows:
        if float(r['cutoff_s'])==3.5:
            assert r['same_history']=='0'
            if r['precision_mm']=='10':
                assert r['narrow_last_mm']==r['wide_last_mm']=='20'
            if r['precision_mm']=='1':
                assert r['same_last']=='0'
    examples = json.loads((model.OUT/'prefix_examples.json').read_text(encoding='utf8'))
    assert examples[0]==examples[1]
    assert examples[-2]!=examples[-1]
    for example in examples:
        assert len(example['elevation_change_mm'])==1+round(example['cutoff_s']/example['step_s'])
        assert not {'width_m','face_q_m2s','volume_m2','label','family','actual_s'} & set(example)


def test_grid_sensitivity_and_family_limits():
    rows = table('refinement.csv')
    assert len(rows)==12
    for row in rows:
        assert (float(row['peak_m2s'])>1e-3)==(row['width_m']=='1.6')
        assert float(row['mass_error_m2']) < 1e-11
        assert float(row['end_boundary_depth_m']) == 0
    assert all(float(r['first_diff_ge_5mm_s'])==2.5 for r in table('visibility.csv'))
    assert all(r['formal_test']=='no' for r in table('sources.csv'))



def test_noaa_profile_mappings_and_point_errors():
    rows = table('beach_profiles.csv')
    summary = table('beach_metrics.csv')
    for height, n, times in [(0.0185,313,[30,40,50,60,70]), (.3,299,[15,20,25,30])]:
        chosen = [r for r in rows if float(r['H'])==height and r['dx']=='0.05' and r['velocity']=='travelling']
        assert len(chosen)==n
        assert sorted({int(r['t']) for r in chosen})==times
        for time in times:
            data = [r for r in chosen if int(r['t'])==time]
            stat = next(r for r in summary if float(r['H'])==height and r['dx']=='0.05'
                        and r['velocity']=='travelling' and r['t']==str(time))
            sq = [(max(float(r['obs_eta'])-float(r['bed']),0)-float(r['pred_h']))**2 for r in data]
            assert np.isclose(np.sqrt(np.mean(sq))/height,float(stat['rmse_h_by_H']))
            assert float(stat['obs_peak'])==max(float(r['obs_eta']) for r in data)
