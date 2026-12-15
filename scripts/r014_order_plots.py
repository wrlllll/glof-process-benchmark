"""Figures from archived order controls, fold predictions and NOAA profiles."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
from r014_order import OUT


def read(name):
    return np.genfromtxt(OUT/(name+'.csv'),delimiter=',',names=True,encoding='utf8',dtype=None)


def main():
    fonts={f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams.update({'font.sans-serif':[f for f in ['Microsoft YaHei','Noto Sans CJK SC','SimHei','DejaVu Sans'] if f in fonts],
                         'axes.unicode_minus':False,'font.size':11,'axes.spines.top':False,'axes.spines.right':False,
                         'axes.edgecolor':'#bdd0d7','text.color':'#163443','axes.labelcolor':'#335664',
                         'xtick.color':'#466071','ytick.color':'#466071','axes.titleweight':'bold'})
    teal,red,grey='#046e7e','#bc4a22','#465e70'
    def layout(title,subtitle):
        fig,axes=plt.subplots(2,1,figsize=(11,7.6))
        fig.subplots_adjust(left=.11,right=.955,top=.77,bottom=.14,hspace=.6)
        fig.text(.055,.915,title,fontsize=20,weight='bold')
        fig.text(.055,.855,subtitle,fontsize=11,color=grey)
        for ax in axes:
            ax.grid(axis='y',color='#dfebee',lw=.8)
            ax.set_axisbelow(True)
        return fig,axes
    fig,(a,b)=layout('固定主峰时刻，只交换前后两个小波','入口给定三段波形。两组的末值、峰值、峰值时刻和排序后的全部 46 个读数完全相同。')
    inputs=read('triplet_inputs')
    for first,col,style,label in [(35,teal,'-','35 → 65 → 5 mm'),(5,red,'--','5 → 65 → 35 mm')]:
        s=inputs[inputs['first_mm']==first]
        a.plot(s['time_s'],s['incident_mm'],marker='o',ms=3,lw=2.3,ls=style,color=col,label=label)
        d=read('triplet_'+str(first))
        b.plot(d['end_s'],d['crest_flux_Lsm'],ls=style,color=col,lw=2.4)
    a.legend(loc='upper right',frameon=False)
    a.set_title('A   截至 4.5 秒的入口波形指令',loc='left',pad=10)
    b.set_title('B   坝顶末端的数值通量（网格 2.5 mm，超高 210 mm）',loc='left',pad=10)
    a.set(xlim=(0,4.5),ylim=(-3,75),ylabel='等效水位变化（mm）',xlabel='模拟时间（s）')
    b.set(xlim=(4.5,12),ylim=(-.03,.50),ylabel='单宽流量（L/s/m）',xlabel='模拟时间（s）')
    b.axhline(.1,color=grey,ls=':',lw=1.3)
    b.text(4.65,.115,'诊断阈值 0.1 L/s/m',color=grey)
    b.text(8.55,.31,'较弱的小波先到达时，\n本配置下的坝顶通量更大。',color=red)
    fig.text(.05,.032,'只适用于给定边界的开发对照。入口指令与湖内测点记录有区别。10 mm 网格下两例均未过阈。',fontsize=10,color=grey)
    fig.savefig(OUT/'locked.png',dpi=155)
    plt.close(fig)
    data=read('scores')
    rows=data[data['threshold']==.1]
    labels=['静态','静态＋末帧','静态＋峰值','无序序列','峰值和时刻','无序＋峰时','有序序列']
    fig,(a,b)=layout('保留波序，哪些问题答得更好？','1 cm 网格上的开发诊断   /   每个输入均含超高和净输入水量。测试时移除训练中完全相同的单波。')
    for ax,key,title in [(a,'brier','A   全部 480 例的 Brier 分数，越低越好'),(b,'both_mixed','B   33 对相反结局中，两例均判对的对数，越高越好')]:
        bars=ax.bar(labels,rows[key],width=.59,color=['#8396a3']*5+[teal,red])
        ax.bar_label(bars,fmt='%.3f' if key=='brier' else '%d',padding=4)
        ax.set_ylim(0,.14 if key=='brier' else 16)
        ax.set_title(title,loc='left',pad=10)
    fig.text(.055,.038,'不同目标下的结果不能互换。每一对的两次计算同组留出。结局受数值分辨率影响，不能外推为真实灾害成绩。',fontsize=10,color=grey)
    fig.savefig(OUT/'controls.png',dpi=155)
    plt.close(fig)
    rows=read('dispersion_profiles')
    fig,(a,b)=layout('加入色散修正后，大波的前期剖面更接近实测','NOAA 平滩孤立波试验   /   相对波高 0.30，网格 0.05，CFL 0.42。纵横坐标均用静水深归一化。')
    for t,ax in [(15,a),(20,b)]:
        for method,col,style,label in [('SWE',grey,'--','浅水方程'),('filter0.2',teal,'-','加色散修正')]:
            d=rows[(rows['H']==.3)&(rows['dx']==.05)&(rows['cfl']==.42)&(rows['t']==t)&(rows['method']==method)]
            d=np.sort(d,order='x')
            ax.plot(d['x'],d['pred_h']+d['bed'],color=col,lw=2.3,ls=style,label=label)
        ax.scatter(d['x'],d['obs_eta'],s=21,edgecolor=red,facecolor='none',label='实验测点',zorder=4)
        ax.set(xlim=(0,20),ylim=(-.05,.39),ylabel='相对水面高程',xlabel='归一化离岸距离')
        ax.set_title('无量纲时间 t = '+str(t),loc='left',pad=7)
        ax.legend(frameon=False,loc='upper right')
    fig.text(.05,.037,'测点之间用线段连接。后两个时刻 t = 25、30 的误差反而略增。平滩没有坝顶，无法据此验证漫顶。',color=grey,fontsize=10)
    fig.savefig(OUT/'filtered.png',dpi=155)
    plt.close(fig)


if __name__=='__main__':
    main()
