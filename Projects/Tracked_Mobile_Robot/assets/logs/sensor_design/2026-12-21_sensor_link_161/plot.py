"""One point for each measured quantity per session. No smoothed trajectories."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

HERE = Path(__file__).resolve().parent
ink, gray, left, right = '#182c42','#52677a','#036a75','#a85317'


def font(sz, bold=False):
    weight = 'Bold' if bold else 'Regular'
    return FontProperties(fname=f'/usr/share/fonts/opentype/noto/NotoSansCJK-{weight}.ttc',size=sz)


def draw():
    with (HERE / 'summary.csv').open() as f:
        rows = list(csv.DictReader(f))
    fig,(a,b)=plt.subplots(1,2,figsize=(10.4,5.6),gridspec_kw={'width_ratios':[1.15,1]})
    fig.subplots_adjust(left=.09,right=.965,top=.73,bottom=.145,wspace=.22)
    fig.text(.05,.908,'공중 좌회전 10회   /   속도를 보정하는 동안 오른쪽이 매번 더 돌았다',
             color=ink,fontproperties=font(16,True))
    fig.text(.05,.845,'왼쪽 후진 9.5% · 오른쪽 전진 9% 출발     |     첫 PI 보고부터 마지막 PI 보고까지 4.6초씩 비교',
             color=gray,fontproperties=font(10))
    for ax in (a,b):
        ax.set_ylim(len(rows)-.5,-.5)
        ax.set_yticks(range(len(rows)), [r['session'] for r in rows] if ax is a else [])
        ax.tick_params(length=0,pad=6,colors=gray)
        ax.grid(axis='x',color='#e3e9ed',lw=.8)
        ax.axhspan(-.5,.5,color='#f0f5f9',zorder=0)
        for sp in ax.spines.values():
            sp.set_visible(False)
    a.set(xlim=(-26,75),xticks=[-20,0,20,40,60])
    b.set(xlim=(380,402),xticks=[380,385,390,395,400])
    a.axvline(0,color='#667b8b',lw=.9)
    b.axvline(400,color='#667b8b',lw=1,ls='--')
    a.set_title('오른쪽 진행량 − 왼쪽 진행량  (카운트)',loc='left',pad=10,color=ink,fontproperties=font(11,True))
    b.set_title('구간 평균 속력  (CPS)     ·     목표 400',loc='left',pad=10,color=ink,fontproperties=font(11,True))
    for i,r in enumerate(rows):
        x=int(r['first_gap'])
        y=x+int(r['pi_gap_change'])
        a.annotate('',xy=(y,i),xytext=(x,i),arrowprops=dict(arrowstyle='-|>',color=left,lw=1.75,shrinkA=1,shrinkB=0))
        a.scatter(x,i,c=left,s=16,zorder=4)
        a.text(x-1.9,i,str(x),ha='right',va='center',color=gray,fontsize=9)
        a.text(y+1.4,i,str(y),va='center',color=left,fontsize=9,weight='bold')
        l,u=float(r['mean_cps_L']),float(r['mean_cps_R'])
        b.plot([l,u],[i,i],lw=1.8,color='#c0ccd5')
        b.scatter([l,u],[i,i],c=[left,right],s=36,zorder=4)
    fig.text(.09,.037,'저장 세션 번호     ·     ● 첫 보정  →  마지막 보정',color=gray,fontproperties=font(9))
    fig.text(.566,.037,'● 왼쪽 후진',color=left,fontproperties=font(10,True))
    fig.text(.71,.037,'● 오른쪽 전진',color=right,fontproperties=font(10,True))
    fig.savefig(HERE/'comparison.png',dpi=135)


if __name__ == '__main__':
    draw()
