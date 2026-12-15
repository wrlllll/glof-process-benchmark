"""Graphics for the third R014 development review."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from r014_transfer import OUT
import numpy as np


def read(name):
    return np.genfromtxt(OUT/(name+'.csv'),delimiter=',',names=True,encoding='utf8',dtype=None)


def style():
    fonts={f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams.update({'font.sans-serif':[f for f in ['Microsoft YaHei','Noto Sans CJK SC','SimHei','DejaVu Sans'] if f in fonts],
                         'axes.unicode_minus':False,'font.size':11,'axes.spines.top':False,'axes.spines.right':False,
                         'axes.edgecolor':'#bdd0d7','text.color':'#163443','axes.labelcolor':'#335664',
                         'xtick.color':'#466071','ytick.color':'#466071','axes.titleweight':'bold',
                         'grid.color':'#e1eaed','axes.axisbelow':True})
teal,red,grey,blue='#007979','#bf4f22','#43596b','#426ab0'


def uk():
    style()
    fig=plt.figure(figsize=(11,8))
    grid=fig.add_gridspec(2,2,left=.093,right=.95,bottom=.13,top=.77,wspace=.26,hspace=.60)
    fig.text(.05,.921,'实测水深能对上多少？再核对 40 秒过水总量',fontsize=20,weight='bold')
    fig.text(.05,.864,'英国 UKCRF 孤立波试验   /   同一轮主波与反射波，三个网格。实测曲线由原文图 17 提取。',color=grey)
    a,b,c=fig.add_subplot(grid[0,0]),fig.add_subplot(grid[0,1]),fig.add_subplot(grid[1,:])
    data=read('uk_fig17')
    d=data[data['x_m']==16.92]
    for ax,t1,t2,hi,label in [(a,10.4,13.2,75,'A   主波经过迎水端'),(b,26.5,30.,34,'B   反射波经过同一测点')]:
        ax.plot(d['t_s'],d['mm'],lw=3,color='#9aa7b4',label='实测图线')
        for name,col,tag in [('SWE_drag',blue,'浅水＋摩阻'),('filtered_drag',red,'色散修正＋摩阻')]:
            r=read('uk_'+name+'_fine')
            ax.plot(r['t_s'],r['crest_mm'],lw=2,color=col,label=tag)
        ax.set(xlim=(t1,t2),ylim=(-1,hi),xlabel='时间（s）',ylabel='堤顶水深（mm）')
        ax.set_title(label,loc='left',pad=9)
        ax.grid(axis='y')
    a.legend(loc='upper left',ncol=3,bbox_to_anchor=(-.08,1.4),fontsize=10,frameon=False)
    metrics=read('uk_metrics')
    for i,(dx,col) in enumerate([(.01,'#a8bcc7'),(.005,'#5896a5'),(.0025,teal)]):
        vals=metrics[metrics['dx']==dx]['net_Lm']
        bars=c.bar(np.arange(4)+(i-1)*.23,vals,.21,color=col,label=f'{dx*1000:g} mm')
        c.bar_label(bars,fmt='%.1f',fontsize=9,padding=2)
    c.axhline(30.6,ls='--',lw=1.3,color=red)
    c.text(.25,31.7,'实测 30.6',ha='right',color=red,fontsize=10)
    c.set(xlim=(-.48,3.61),ylim=(0,47),ylabel='单宽总量（L/m）')
    c.set_xticks(range(4),['浅水','色散修正','浅水＋摩阻','色散修正＋摩阻'])
    c.set_title('C   40 秒累计净过水量与网格间距',loc='left',pad=10)
    c.legend(ncol=3,frameon=False,loc='lower right',bbox_to_anchor=(1,1.0),fontsize=10)
    fig.text(.045,.036,'上排用 2.5 mm 网格。造波边界为近似给定，未拟合实测时间。单次海堤试验只用于诊断。来源见 Orszaghova 等（2012）。',color=grey,fontsize=10)
    fig.savefig(OUT/'uk.png',dpi=150)
    plt.close(fig)

def cards(output=None):
    import json
    from r014_prototype import PUBLIC
    style()
    for file in sorted(PUBLIC.glob('*.json')):
        s=json.loads(file.read_text(encoding='utf8'))
        F=s['freeboard_mm']
        fig=plt.figure(figsize=(11,9.5))
        fig.text(.05,.94,'水槽中的五段来波',fontsize=21,weight='bold')
        fig.text(.05,.896,'截至 6.7 s 已取得以下记录。之后入口净流量为零，计算至 14 s。水面相对静水位，空白处无完整湿单元。',color=grey)
        grid=fig.add_gridspec(3,1,left=.105,right=.95,top=.82,bottom=.14,hspace=.68,height_ratios=[1,1.2,1.4])
        a,b,c=[fig.add_subplot(grid[i]) for i in range(3)]
        a.set_title('A   固定床纵剖面，向右传播（局部放大）',loc='left',pad=9)
        x=np.linspace(-2.3,.6,1001)
        z=np.clip(F+x*1000/3,-300,F)
        a.fill_between(x,-320,z,color='#d7c9b6')
        a.fill_between(x,z,0,where=z<=0,color='#c6e6ee')
        a.plot(x,z,color='#746353')
        a.axvline(.24,ls='--',color=red)
        a.text(.27,-147,'判定断面',fontsize=10,color=red)
        a.text(-2.20,-185,'静水深 300 mm',color=grey)
        a.text(-2.18,148,f'迎水坡 1V∶3H    超高 {F} mm    顶宽 240 mm',color=grey)
        a.set(xlim=(-2.3,.6),ylim=(-320,290),ylabel='高程（mm）',xlabel='相对坝顶起点的位置（m）')
        b.set_title('B   入口等效水位指令，位置为 −12 m（采样间隔 0.1 s）',loc='left',pad=8)
        b.plot(s['command_time_s'],s['command_mm'],lw=2,color=teal,marker='o',ms=3)
        b.set(xlim=(0,6.7),ylim=(-85,85),ylabel='变化（mm）',xlabel='时间（s）')
        b.grid(axis='y')
        c.set_title('C   四个时刻的水面位置（沿程每 50 mm 取均值）',loc='left',pad=11)
        for k,(t,row) in enumerate(zip(s['section_time_s'],s['surface_mm'])):
            c.plot(s['section_x_m'],row,lw=1.9,color=[grey,blue,teal,red][k],label=f'{t:g} s')
        c.set(xlim=(-12,0),ylim=(-120,180),xlabel='相对坝顶起点的位置（m）',ylabel='水面高程（mm）')
        c.legend(frameon=False,ncol=4,loc='upper left',fontsize=10)
        c.grid(axis='y')
        fig.text(.055,.049,'在 6.7 到 14 秒之间，判定断面的最大正向单宽流量会超过 0.1 L/s/m 吗？请给出概率、依据和不确定之处。',fontsize=12,weight='bold')
        fig.text(.055,.016,'开发样题   /   一维浅水近似、固定坝体、无摩阻。阈值用于比较模拟输出，不用于判断工程安全。',color=grey,fontsize=10)
        fig.savefig((output or file.parent) / (file.stem+'.png'),dpi=136)
        plt.close(fig)



def five():
    style()
    fig,(a,b)=plt.subplots(2,1,figsize=(11,7.9))
    fig.subplots_adjust(left=.095,right=.96,top=.78,bottom=.16,hspace=.64)
    data=read('counts')
    d=data[1:]
    n=data[0]
    fig.text(.05,.92,'控制首波、主峰和尾波后，还能靠什么猜对？',weight='bold',fontsize=20)
    fig.text(.05,.86,'每种地形比较 45 对正脉冲。交换第二波和第四波，两组波形的有序读数不同，按幅值排序后全部一致。',color=grey)
    s=read('signals')
    for order,col,style_,label in [(0,blue,'-','第二波 35，第四波 5'),(1,red,'--','第二波 5，第四波 35')]:
        row=s[(s['w']==0)&(s['order']==order)]
        a.plot(row['t'],row['mm'],lw=2.3,color=col,ls=style_,label=label)
    a.set(xlabel='时间（s）',ylabel='入口指令（mm）',xlim=(0,6.7),ylim=(-5,77))
    a.grid(axis='y')
    a.set_title('A   第一组波形，图中只到观测截止点',loc='left',pad=10)
    a.legend(frameon=False,loc='upper right',fontsize=10)
    labels=['基准','陡坡','缓坡','窄顶','宽顶','水下隆起','组合一','组合二']
    for delta,field,color,tag in [(-.19,'candidates','#9cb8c6','5 mm 下相反'),(.19,'all_three',teal,'三个网格都相反')]:
        bars=b.bar(np.arange(8)+delta,d[field],width=.35,color=color,label=tag)
        b.bar_label(bars,padding=3)
    b.set_xticks(range(8),labels)
    b.set(ylim=(0,21),ylabel='配对数')
    b.grid(axis='y')
    b.legend(frameon=False,ncol=2,loc='lower right',bbox_to_anchor=(1,.998),fontsize=10)
    b.set_title('B   改变几何后，哪些配对经得住加密？',loc='left',pad=12)
    fig.text(.05,.065,f"360 对中有 {n['candidates']} 对初筛结局相反，复算至 1.25 mm 后 {n['all_three']} 对在三个网格均相反。仅在这批保留对中，",color=grey)
    fig.text(.05,.025,f"只猜第四波较大的一侧过阈即可答对 {n['fourth_higher_pass']} 对。该规则无法同时答对同结局的两侧。图中不含事后加入的波谷试验。",color=grey)
    fig.savefig(OUT/'five.png',dpi=146)
    plt.close(fig)

if __name__=='__main__':
    uk()
    cards()
    five()
