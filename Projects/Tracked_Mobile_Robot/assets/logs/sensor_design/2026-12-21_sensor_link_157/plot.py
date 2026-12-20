"""Plot the entire sequence and compare equal windows within the reverse legs."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
INK, GRAY, LEFT, RIGHT = '#152e42', '#475e71', '#007568', '#a83e12'


def font(n,bold=False):
    weight = 'Bold' if bold else 'Regular'
    return FontProperties(fname=f'/usr/share/fonts/opentype/noto/NotoSansCJK-{weight}.ttc',size=n)


def read(name):
    with (HERE/name).open() as f:
        return list(csv.DictReader(f))


def style(ax):
    ax.spines[:].set_visible(False)
    ax.set_axisbelow(True)
    ax.tick_params(length=0,pad=6,colors=GRAY,labelsize=9)
    ax.grid(axis='y',color='#dae4ec')


sec = read('seconds.csv')
rows = read('summary.csv')
fig = plt.figure(figsize=(12,7.6),dpi=135)
fig.text(.049,.919,'오른쪽 후진은 두 번 모두 초반에 느렸다',color=INK,fontproperties=font(19,True))
fig.text(.05,.855,'공중 고정 듀티 11%  ·  궤도별로 따로 측정한 60초 기록을 시작 시각에 맞춰 비교했다.',
         color=GRAY,fontproperties=font(11))
tracks = [('L','왼쪽',LEFT),('R','오른쪽',RIGHT)]
fig.legend(handles=[Line2D([0],[0],color=c,marker='o',label=n,lw=2) for _,n,c in tracks],
           loc='upper right',bbox_to_anchor=(.966,.91),ncol=2,frameon=False,
           prop=font(11,True),labelcolor=INK,handlelength=1.45)
ax = fig.add_axes([.093,.527,.842,.239])
style(ax)
ax.axhline(0,color='#98adbb',lw=1)
for i in range(4):
    t = 15*i
    ax.axvspan(t+10,t+15,color='#edf2f5',zorder=0)
    for dx,label in [(5,('전진' if i%2==0 else '후진')+' '+str(i//2+1)),(12.5,'정지')]:
        ax.text(t+dx,895,label,ha='center',color=GRAY if dx>10 else INK,fontproperties=font(10,dx==5))
for side,_,c in tracks:
    points = [r for r in sec if r['side']==side]
    ax.plot([int(r['from_s'])+.5 for r in points],[float(r['signed_cps']) for r in points],
            color=c,lw=1.85,marker='o',ms=3.2)
ax.set(xlim=(0,60),ylim=(-820,820),yticks=[-600,0,600])
ax.set_xticks(range(0,61,5),[str(v)+'초' for v in range(0,61,5)],fontproperties=font(9))
ax.set_ylabel('속도 (CPS)',fontproperties=font(10),color=GRAY,labelpad=8)
fig.text(.05,.415,'후진 속력 비교',color=INK,fontproperties=font(13,True))
fig.text(.195,.415,'구동 시작 후 1~5초와 6~10초의 평균  ·  단위 CPS',color=GRAY,fontproperties=font(10))
ax = fig.add_axes([.165,.125,.70,.235])
style(ax)
ax.grid(False,axis='y')
ax.grid(axis='x',color='#dfe8ed')
ax.set(xlim=(510,660),ylim=(-.55,3.55),yticks=[],xticks=list(range(520,661,20)))
for i,r in enumerate(x for x in rows if x['direction']=='R'):
    y = 3-i
    _,label,c = tracks[int(r['side']=='R')]
    a,b = float(r['cps_1_5']),float(r['cps_6_10'])
    ax.text(-.036,y,label+'  '+r['cycle']+'회',transform=ax.get_yaxis_transform(),
            ha='right',va='center',color=c,fontproperties=font(11,True))
    ax.plot([a,b],[y,y],color=c,lw=2.7)
    ax.scatter([a,b],[y,y],facecolors=['white',c],edgecolors=c,s=53,linewidths=1.9,zorder=3)
    ax.text(a-2.9,y,f'{a:g}',ha='right',va='center',color=INK,fontproperties=font(10))
    ax.text(b+2.9,y,f'{b:g}',va='center',color=INK,fontproperties=font(10))
    ax.text(1.02,y,f"+{float(r['pct']):.1f}%",transform=ax.get_yaxis_transform(),
            va='center',color=c,fontproperties=font(11,True))
fig.text(.05,.033,'위 그래프는 1초 평균이다. 음영은 출력이 0인 구간이며, 아래의 빈 점은 초반, 채운 점은 후반 속력이다.',
         color=GRAY,fontproperties=font(9.5))
fig.savefig(HERE/'cycles.png')
