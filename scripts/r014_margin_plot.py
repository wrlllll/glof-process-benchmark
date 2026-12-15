"""Plot the four numerical responses, including the failed finest-grid check."""
from argparse import ArgumentParser
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
from r014_margin import read


def draw(path):
    fonts={f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams.update({'font.sans-serif':[f for f in ['Microsoft YaHei','Noto Sans CJK SC','SimHei','DejaVu Sans'] if f in fonts],
                         'axes.unicode_minus':False,'font.size':12,'axes.spines.top':False,'axes.spines.right':False,
                         'axes.edgecolor':'#acbec4','text.color':'#163443','axes.labelcolor':'#335664',
                         'xtick.color':'#466071','ytick.color':'#466071','axes.titleweight':'bold',
                         'grid.color':'#e1eaed','axes.axisbelow':True})
    rows=[r for r in read('neighborhood') if r['F_mm']=='200' and r['dt_reduction']=='1']
    fig,axes=plt.subplots(1,2,figsize=(12.4,5.7))
    fig.subplots_adjust(left=.083,right=.968,top=.77,bottom=.22,wspace=.24)
    fig.text(.038,.91,'更细的网格改变了过阈判断，最高峰仍来自排列 01',fontsize=18,weight='bold')
    fig.text(.04,.835,'同一组四种波序  /  初始超高 200 mm  /  仅考察 6.7 秒之后的坝顶末端单宽正向流量',fontsize=12,color='#466071')
    x=np.arange(len(rows))
    for ax,keys,top in zip(axes,[['00','01','10','11'],['00','10','11']],[.60,.245]):
        ax.axhspan(.05,.15,color='#f6f0df',zorder=-2)
        ax.axhline(.1,linestyle='--',color='#a47021',lw=1.7)
        for key in keys:
            y=[float(r['q'+key]) for r in rows]
            color={'00':'#645098','01':'#08776e','10':'#3c74b5','11':'#c24c28'}[key]
            ax.plot(x,y,marker='o',label=key,color=color,linewidth=2.5)
            if len(keys)==3 or key=='01':
                ax.text(x[-1]-(.77 if key=='10' else .05),y[-1]+.046*top,f'{key}   {y[-1]:.3f}',ha='right',fontsize=11,color=color,weight='bold')
        ax.grid(axis='y')
        ax.set(xticks=x,xticklabels=[f"{float(r['dx_mm']):g}" for r in rows],xlabel='网格间距（mm）',ylim=(-.018*top,top))
        ax.legend(loc='upper left',frameon=False,ncol=2,fontsize=10,columnspacing=1)
    axes[0].set_ylabel('峰值（L/s/m）')
    axes[0].set_title('A   全部排列',loc='left',pad=10)
    axes[1].set_title('B   放大其余三条曲线',loc='left',pad=10)
    fig.text(.04,.04,'虚线表示试验阈值 0.1，浅色带为上下各 0.05 的诊断区。两位数字依次表示是否交换首尾波、是否交换第二与第四波。',fontsize=11,color='#466071')
    fig.savefig(path,dpi=145)
    plt.close(fig)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    draw(p.parse_args().output)
