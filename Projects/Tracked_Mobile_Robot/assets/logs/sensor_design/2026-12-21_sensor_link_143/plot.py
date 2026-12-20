"""One-page comparison with separate video and encoder time bases."""
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from compare_runs import HERE, runs

mpl.rcParams.update({'font.family':'Noto Sans CJK JP', 'pdf.fonttype':3, 'font.size':10.5,
                     'text.color':'#142d43','axes.edgecolor':'#bfcad3',
                     'xtick.color':'#395166','ytick.color':'#395166'})
fig=plt.figure(figsize=(12.6,8.7), facecolor='white')
blue, green, gray = '#4e67bb', '#007970', '#4a6377'
rows = list(runs())
fig.text(.074,.948,'SENSOR-LINK     /     142 + 143     /     2026.12.21     /     카펫 직진     /     400 CPS · 5초',size=11,color=green,weight='bold')
fig.text(.072,.882,'두 번 모두 약 15 cm 전진했고 왼쪽으로 조금 치우쳤다',size=21,weight='bold')
for i, ((run, r, *_), color) in enumerate(zip(rows,[blue,green])):
    x=.075+i*.438
    v=r['video']
    fig.text(x,.822, f"{run}회    {v['source']}    ·    {v['frames']}장    ·    {v['fps']} fps", color=color,weight='bold',size=12)
    fig.text(x,.783, f"영상 {v['forward_mm']:.1f} mm     엔코더 {r['encoder']['track_mean_mm']:.1f} mm     왼쪽 {v['lateral_left_mm']:.1f} mm",size=11.5)

def panel(rect,title,lim,ticks):
    ax=fig.add_axes(rect)
    ax.spines[['top','right','left']].set_visible(False)
    ax.set(ylim=lim,yticks=ticks)
    ax.tick_params(length=0,pad=5)
    ax.set_title(title,loc='left',fontsize=12,weight='bold',pad=12)
    ax.grid(axis='y',color='#e1e7ed',linewidth=.8)
    ax.set_axisbelow(True)
    return ax

a=panel([.083,.477,.38,.218],'영상에서 본 전진 거리  (mm)',(-8,185),[0,50,100,150])
b=panel([.563,.477,.38,.218],'출발 방향에서 왼쪽으로 벗어난 거리  (mm)',(-.4,2.8),[0,1,2])
c=panel([.083,.178,.86,.17],'엔코더로 잰 좌우 평균 속도  (CPS)',(0,470),[0,100,200,300,400])
for ax in (a,b):
    ax.set(xlim=(-.4,5.5),xticks=range(6))
    ax.set_xlabel('움직임 감지 후 경과 시간 (초)',labelpad=4,color=gray)
    ax.axhline(0,color='#9babb9',lw=.8)
for i, ((run,r,m,cps,_), color) in enumerate(zip(rows,[blue,green])):
    v=r['video']
    times=(np.arange(len(m))-v['first_above_frame'])/v['fps']
    for ax,key in [(a,'forward_mm'), (b,'left_mm')]:
        ax.plot(times,m[key],color=color,lw=1.9 if i else 2.4,ls='-' if i else '--',zorder=4-i)
    bars=c.bar(np.arange(5)+(i-.5)*.32,cps.mean(axis=1),width=.29,color=color,label=f'{run}회')
    c.bar_label(bars,fmt='%.0f',padding=2,fontsize=10,color=color,weight='bold',
                bbox={'facecolor':'white','edgecolor':'none','pad':.4})
c.axhline(400,ls=':',color=gray,lw=1.4)
c.set(xlim=(-.56,4.56),xticks=range(5),xticklabels=[f'{i}~{i+1}초' for i in range(5)])
c.legend(loc='lower right',bbox_to_anchor=(1.,1.015),frameon=False,ncol=2,borderaxespad=0)
fig.text(.078,.105,'영상은 출발 위치에서 0.3 mm 넘게 움직인 첫 장면을 맞췄다. 기판 눈금으로 거리를 추정했다. 두 영상 모두 저장 간격은 33.3 ms다.',size=10,color=gray)
fig.text(.078,.068,'아래 그래프는 보드 구동 시작부터 1초마다 누적 카운트를 보간했다. 점선은 목표 400 CPS다. 카메라와 보드 사이에 공통 시각 신호가 없다.',size=10,color=gray)
fig.savefig(HERE/'distance143.pdf',metadata={'CreationDate':None})
fig.savefig(HERE/'distance143.png',dpi=132)
