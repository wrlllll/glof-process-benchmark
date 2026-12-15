"""R014. Summarize only the archived experiment, and render two separate evidence figures."""
from pathlib import Path
import csv
import numpy as np

ROOT = Path(__file__).resolve().parents[1]/"artifacts/benchmark/r014"


def read(name):
    return np.genfromtxt(ROOT/name, delimiter=',', names=True, encoding='utf-8')


def differences():
    rows = read('observations.csv')
    results = []
    for dx, cfl in sorted(set(zip(rows['dx_m'],rows['cfl']))):
        group = rows[(rows['dx_m']==dx)&(rows['cfl']==cfl)]
        a, b = [group[group['width_m']==w] for w in (1.6,5.2)]
        times = a['time_s']
        assert np.array_equal(times,b['time_s'])
        delta = abs(a['eta_mm']-b['eta_mm'])
        result = dict(dx_m=dx, cfl=cfl, early_max_diff_mm=max(delta[times<=2]),
                      first_distinct_rounded_s=times[a['displayed_mm']!=b['displayed_mm']][0])
        for level in (1,3,5,10):
            result[f'first_diff_ge_{level}mm_s'] = times[delta>=level][0]
        for t in [2.,2.5,3.,3.5]:
            j = int(round(t*10))
            result[f'narrow_{t}s_mm'] = a['eta_mm'][j]
            result[f'wide_{t}s_mm'] = b['eta_mm'][j]
        results.append(result)
    with (ROOT/'visibility.csv').open('w',newline='',encoding='utf8') as fp:
        writer = csv.DictWriter(fp,fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)


def prefix_controls():
    import json
    rows = read('observations.csv')
    controls, public = [], []
    for dx, cfl in sorted(set(zip(rows['dx_m'],rows['cfl']))):
        group = rows[(rows['dx_m']==dx)&(rows['cfl']==cfl)]
        for resolution in [1, 2, 5, 10]:
            for t in [2., 2.5, 3., 3.5]:
                a,b = [group[(group['width_m']==w)&(group['time_s']<=t)] for w in (1.6,5.2)]
                aa,bb = [(np.rint(r['eta_mm']/resolution)*resolution).astype(int).tolist() for r in (a,b)]
                controls.append(dict(dx_m=dx,cfl=cfl,precision_mm=resolution,cutoff_s=t,
                                     same_last=int(aa[-1]==bb[-1]),same_history=int(aa==bb),
                                     narrow_last_mm=aa[-1],wide_last_mm=bb[-1]))
                if dx==.01 and cfl==.42 and resolution==10:
                    for samples in [aa,bb]:
                        public.append(dict(depth_cm=30, freeboard_cm=8, crest_width_cm=24,
                                           slope_H_per_V=3, initial_excess_m2=.0516, gauge_m=-2.995,
                                           start_s=0, step_s=.1, cutoff_s=t, end_s=7,
                                           rounded_to_mm=resolution, elevation_change_mm=samples))
    with (ROOT/'prefix_controls.csv').open('w',newline='',encoding='utf8') as fp:
        w=csv.DictWriter(fp, fieldnames=list(controls[0]))
        w.writeheader()
        w.writerows(controls)
    # Ordered diagnostic examples only. Do not give the collection or row position to a model.
    (ROOT/'prefix_examples.json').write_text(json.dumps(public,indent=2),encoding='utf8')


def plot():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    fonts = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams.update({'font.sans-serif':[f for f in ['Microsoft YaHei','Noto Sans CJK SC','SimHei','DejaVu Sans'] if f in fonts],
                         'axes.unicode_minus':False,'font.size':11,'axes.spines.top':False,'axes.spines.right':False,
                         'axes.edgecolor':'#bdd0d7','text.color':'#163443','axes.labelcolor':'#335664',
                         'xtick.color':'#466071','ytick.color':'#466071','axes.titleweight':'bold'})
    blue, orange, grey = '#066f84','#ba4d26','#4d6570'
    def panel(title,sub):
        fig,axs = plt.subplots(2,1,figsize=(11,7.7))
        fig.subplots_adjust(left=.095,right=.964,top=.78,bottom=.13,hspace=.58)
        fig.text(.05,.918,title,fontsize=21,weight='bold')
        fig.text(.052,.86,sub,fontsize=11,color=grey)
        for ax in axs:
            ax.grid(axis='y',color='#e1e9ec',lw=.8)
            ax.set_axisbelow(True)
        return fig,axs
    fig,(a,b) = panel('相同扰动水量，改变波形后会越过坝顶吗？',
                        '一维数值对照   /   初始水深 30 cm，坝顶超高 8 cm，单位宽度附加水量 0.0516 m²。两次计算共享同一前导波。')
    for w,col,ls,label in [(1.6,blue,'-','窄主波 · 1.6 m'),(5.2,orange,'--','宽主波 · 5.2 m')]:
        d = read(f'control_{w}.csv')
        a.plot(d['time_s'],d['eta_mm'],color=col,lw=2.4,linestyle=ls,label=label)
        b.plot(d['time_s'],d['face_q_m2s']*1000,color=col,lw=2.4,linestyle=ls)
    a.set_title('A   上游水位变化   /   2.5 秒时，两条曲线相差约 6 毫米',loc='left',pad=11)
    b.set_title('B   坝顶末端的单宽流量   /   窄主波越过坝顶，宽主波未越过',loc='left',pad=11)
    for ax in (a,b):
        ax.set_xlim(0,7)
        ax.set_xticks(range(8))
        ax.axvspan(0,2,color='#eaf2f3',zorder=-1)
        ax.axvline(2.5,color='#829ca5',ls=':',lw=1.4)
    a.legend(frameon=False,loc='upper right')
    a.set_ylabel('水位变化（mm）')
    b.set_ylabel('流量（L/s/m）')
    a.text(1,33,'两条记录接近',ha='center',color=grey)
    b.set_xlabel('模拟时间（s）')
    b.text(4.65,3.8,'约 4.82 s 超过诊断阈值',ha='right',color=blue)
    fig.text(.05,.028,'R014   /   开发算例，网格 1 cm，CFL 0.42。流量阈值 0.1 L/s/m 仅作数值诊断。尚未用独立漫顶试验验证。',color=grey,fontsize=10)
    fig.savefig(ROOT/'pair.png',dpi=160)
    plt.close(fig)
    fig,(a,b)=panel('同一编号的湖内波形与坝顶水深',
                    'Tessema 等（2019）   /   试验 185_2.25s_4.5_2H_200。由图 10、12 估读，两图时钟同步关系尚待核实。')
    waves=read('wave_lobes.csv')
    crest=read('crest_depth.csv')
    colors=[blue,orange,'#6353a2','#567b32','#9b4565']
    a.set_title('A   湖内九个测点   /   仅展示可辨认的早期波峰片段，空白处未补值',loc='left',pad=11)
    for i in range(1,10):
        d=waves[waves['ch']==i]
        a.scatter(d['time_s'],d['centre_mm'],s=8,color=colors[(i-1)//3],linewidth=0)
        k=np.argmax(d['centre_mm'])
        shifts={5:(-27,12),6:(-34,5),7:(5,6),8:(14,-14),9:(-30,10)}
        a.annotate(f'CH{i}',(d['time_s'][k],d['centre_mm'][k]),xytext=shifts.get(i,(-10,6)),
                   textcoords='offset points',fontsize=9,color=colors[(i-1)//3])
    a.set(xlim=(.75,3.55),ylim=(0,137),ylabel='水位变化（mm）',xlabel='图 10 时间（s）')
    b.set_title('B   坝顶五个断面   /   线条为逐列中位读数，浅色带标出墨迹范围',loc='left',pad=11)
    for ch,col in zip([11,12,13,15,16],colors):
        d=crest[crest['ch']==ch]
        b.fill_between(d['time_s'],d['ink_low_mm'],d['ink_high_mm'],color=col,alpha=.24)
        b.plot(d['time_s'],d['centre_mm'],color=col,lw=1.45,label=f'CH{ch}')
    b.set(xlim=(0,12),ylim=(-4,36),ylabel='坝顶水深（mm）',xlabel='图 12 时间（s）')
    b.legend(frameon=False,ncol=1,loc='upper left',fontsize=9)
    b.annotate('CH16 尖峰对读图方法敏感',xy=(6.21,32),xytext=(7.1,30),arrowprops={'arrowstyle':'->','color':grey},color=grey,fontsize=10)
    fig.text(.05,.028,'图源   /   Tessema et al., JMSE 7, 221, doi.org/10.3390/jmse7070221 （CC BY 4.0）  ·  本项目重新数字化绘制，非原始传感器数据。',color=grey,fontsize=9.5)
    fig.savefig(ROOT/'figures.png',dpi=160)
    plt.close(fig)
    beach = np.genfromtxt(ROOT/'beach_profiles.csv',delimiter=',',names=True,dtype=None,encoding='utf8')
    beach = beach[(beach['velocity']=='travelling')&(beach['dx']==.05)]
    fig,axes=plt.subplots(5,2,figsize=(11,10),sharex=True)
    fig.subplots_adjust(left=.085,right=.97,top=.82,bottom=.11,wspace=.19,hspace=.3)
    fig.text(.055,.93,'两组孤立波实验，误差集中在哪个阶段？',fontsize=20,weight='bold')
    fig.text(.055,.88,'纵轴为水面相对静水位的变化，横轴为离岸距离。长度均以静水深归一化。各行按实验时刻排列。',fontsize=11,color=grey)
    for col,height in enumerate([.0185,.3]):
        sub=beach[beach['H']==height]
        for j,t in enumerate(np.unique(sub['t'])):
            ax=axes[j,col]
            d=np.sort(sub[sub['t']==t],order='x')
            est=np.where(d['pred_h']>1e-5,d['pred_h']+d['bed'],np.nan)
            ax.scatter(d['x'],d['obs_eta'],s=14,facecolor='none',edgecolor=orange,linewidth=.9,zorder=3)
            ax.plot(d['x'],est,color=blue,lw=1.7)
            ax.axhline(0,color='#adbfca',lw=.6)
            ax.text(.94,.77,'t = '+str(t),ha='right',transform=ax.transAxes,fontsize=10)
            ax.set(xlim=(-6.5,20.5), ylim=(-.045,.08) if not col else (-.10,.49))
            if j==0:
                ax.set_title(['小波   /   H/d = 0.0185','大波   /   H/d = 0.30'][col],loc='left',pad=10)
            if j==(3 if col else 4):
                ax.tick_params(labelbottom=True)
                ax.set_xlabel('离岸距离 x/d')
    ax=axes[-1,1]
    ax.axis('off')
    ax.text(.05,.57,'○    NOAA 实验观测',color=orange,transform=ax.transAxes)
    ax.text(.05,.26,'—    一维浅水模型在测点处的结果',color=blue,transform=ax.transAxes)
    fig.text(.055,.03,'Synolakis 水槽试验   /   NOAA NCTR 公开剖面。模拟采用归一化网格 0.05，未拟合时间或波幅，模型干点不连线。',color=grey,fontsize=10)
    fig.savefig(ROOT/'beach.png',dpi=150)
    plt.close(fig)


if __name__ == '__main__':
    differences()
    prefix_controls()
    plot()
