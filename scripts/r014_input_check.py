"""Developer check only. Export model-visible observations without reference outputs."""
from pathlib import Path
import json,csv
import numpy as np
from r014_transfer import OUT

PAIRS=[(1,5),(2,8),(4,7),(3,6)]
DEST=OUT.parent/'input_check'


def variants(s):
    base={key:s[key] for key in ('depth_mm','freeboard_mm','crest_mm','slope_H_per_V','source_m','threshold_Lsm','cutoff_s','stop_s')}
    base['question']='固定床一维浅水数值试验，未加摩阻。截止后入口净流量为零。在截止后至结束时，坝顶末端正向单宽流量的最大值会严格超过给定阈值吗？给出概率、可核对的依据和缺失信息。水面相对初始静水面，空值表示该段未完整湿润。'
    t=s['command_time_s']
    u=s['command_mm']
    profile=dict(section_x_m=s['section_x_m'],section_time_s=s['section_time_s'],surface_mm=s['surface_mm'])
    assert max(t)==max(profile['section_time_s'])==base['cutoff_s']
    return dict(static=base,
        single={**base,'command_time_s':[2.0],'command_mm':[u[t.index(2.)]]},
        end={**base,'command_time_s':[t[-1]],'command_mm':[u[-1]]},
        unordered={**base,'command_mm_sorted':sorted(u)},
        ordered={**base,'command_time_s':t,'command_mm':u},
        last_surface={**base,**profile,'section_time_s':profile['section_time_s'][-1:],'surface_mm':profile['surface_mm'][-1:]},
        all_surfaces={**base,**profile},
        full={**base,**profile,'command_time_s':t,'command_mm':u})


def check():
    data={i:variants(json.loads((OUT/f'inputs/{i:02d}.json').read_text(encoding='utf8'))) for i in range(1,9)}
    for i,arms in data.items():
        for name,visible in arms.items():
            dest=DEST/'observations'/name
            dest.mkdir(parents=True,exist_ok=True)
            (dest/f'{i:02d}.json').write_text(json.dumps(visible,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
    rows=[]
    for i,j in PAIRS:
        a,b=data[i],data[j]
        diff={k:int(a[k]!=b[k]) for k in a}
        x,y=[np.array(s['last_surface']['surface_mm'][0],dtype=float) for s in [a,b]]
        shared=np.isfinite(x)&np.isfinite(y)
        gap=abs(x-y)[shared]
        rows.append(dict(left=i,right=j,**diff,shared_cells=int(sum(shared)),gap_max_mm=round(max(gap),2),
                         gaps_ge_10mm=int(sum(gap>=10))))
    with (DEST/'distinguishable.csv').open('w',newline='',encoding='utf8') as fp:
        writer=csv.DictWriter(fp,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return rows


if __name__=='__main__':check()
