"""Plot one-second means and the early and late four-second intervals."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
INK, GRAY, TEAL, ORANGE = '#132f43','#465f71','#006f79','#b44916'


def font(size, bold=False):
    style = 'Bold' if bold else 'Regular'
    return FontProperties(fname=f'/usr/share/fonts/opentype/noto/NotoSansCJK-{style}.ttc',size=size)


with (HERE/'seconds.csv').open() as stream:
    seconds = list(csv.DictReader(stream))
with (HERE/'summary.csv').open() as stream:
    data = {r['code']:r for r in csv.DictReader(stream)}

fig, axes = plt.subplots(1, 2, figsize=(12.4,6.9), dpi=135)
fig.subplots_adjust(left=.068,right=.965,top=.73,bottom=.32,wspace=.168)
fig.text(.043,.904,'같은 11% 출력에서 후진 속력이 더 크게 변했다',fontproperties=font(19,True),color=INK)
fig.text(.045,.834,'공중 단독 구동  ·  1초별 평균 속력 (CPS)  ·  음영은 1~5초와 26~30초 비교 구간',
         fontproperties=font(11),color=GRAY)
fig.legend(handles=[Line2D([0],[0],lw=2.4,color=c,marker='o',ms=5,label=n)
                    for c,n in ((TEAL,'전진'),(ORANGE,'후진'))],
           loc='upper right',bbox_to_anchor=(.974,.88),ncol=2,frameon=False,
           prop=font(11,True),labelcolor=INK,handlelength=1.6)
for ax, side, title in zip(axes,'LR',('왼쪽 궤도','오른쪽 궤도')):
    ax.set_title(title,loc='left',color=INK,fontproperties=font(13,True),pad=10)
    ax.spines[:].set_visible(False)
    ax.set_xlim(0,30)
    ax.set_ylim(240,740)
    ax.set_yticks(range(300,701,100))
    ax.set_xticks(range(0,31,5),[str(v)+'초' for v in range(0,31,5)],fontproperties=font(9))
    ax.tick_params(length=0,pad=6,colors=GRAY)
    ax.grid(axis='y',color='#dae5eb')
    for start in (1,26):
        ax.axvspan(start,start+4,color='#ecf2f6',zorder=0)
    for direction, label, color, pos in [('F','전진',TEAL,-.285),('R','후진',ORANGE,-.414)]:
        series = [r for r in seconds if r['code']==side+direction]
        ax.plot([int(r['from_s'])+.5 for r in series],[float(r['speed_cps']) for r in series],
                marker='o',ms=3.3,lw=1.85,color=color)
        row = data[side+direction]
        ax.text(0,pos,label,color=color,fontproperties=font(11,True),transform=ax.transAxes)
        ax.text(.15,pos,f"{row['cps_1_5']}  →  {row['cps_26_30']} CPS",color=INK,
                fontproperties=font(11),transform=ax.transAxes)
        ax.text(.98,pos,f"{float(row['delta']):+g} CPS  ({float(row['pct']):+.1f}%)",ha='right',
                color=color,fontproperties=font(11,True),transform=ax.transAxes)
fig.text(.045,.045,'각 방향 1회 측정. 왼쪽 후진은 30초 데이터와 정지 보고가 남았고 최종 판정은 미확인이다.',
         color=GRAY,fontproperties=font(10))
fig.savefig(HERE/'speed.png')
