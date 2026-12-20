"""Visualize signed progress differences up to the first zero-output sample."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

HERE = Path(__file__).resolve().parent
ink, muted = '#142e46', '#425d71'
colors = ['#a85126','#937011','#006e73']


def font(size, bold=False):
    face = 'Bold' if bold else 'Regular'
    return FontProperties(fname=f'/usr/share/fonts/opentype/noto/NotoSansCJK-{face}.ttc', size=size)


def draw():
    with (HERE / 'comparison.csv').open() as f:
        rows = list(csv.DictReader(f))
    fig, ax = plt.subplots(figsize=(10.3, 4.6))
    fig.subplots_adjust(left=.08, right=.95, top=.74, bottom=.17)
    fig.text(.055,.90,'공중 좌회전   /   첫 PI 보정 때 좌우 차이는 11카운트',fontproperties=font(17,True),color=ink)
    fig.text(.055,.815,'오른쪽 전진량 − 왼쪽 후진량  (카운트)      ·      양수는 오른쪽 선행, 음수는 왼쪽 선행',fontproperties=font(10),color=muted)
    ax.set(xlim=(-.08,5.26),ylim=(-45,121),xticks=range(6),yticks=[-25,0,25,50,75,100])
    ax.grid(axis='y',color='#e5ebef')
    ax.tick_params(length=0,colors=muted,pad=7)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.axhline(0,color='#8497a3',lw=1)
    ax.axhline(100,color='#a84439',ls='--',lw=1)
    ax.text(5.2,104,'오른쪽 선행 중단 기준',ha='right',color='#a84439',fontproperties=font(9))
    for n,color,first,label in zip([147,148,160],colors,[355,345,350],['147회  9%','148회  9%','160회  9.5%']):
        data = {int(r['ms']):int(r['lead_R']) for r in rows if int(r['run'])==n}
        ax.plot([t/1000 for t in data],list(data.values()),color=color,lw=2.7 if n==160 else 2)
        ax.scatter(first/1000,data[first],s=45,color=color,zorder=5,ec='white')
        t=max(data)
        ax.scatter(t/1000,data[t],s=42,color=color,zorder=5,marker='s')
        x,y = {147:(.55,86),148:(.53,42),160:(.23,-31)}[n]
        ax.text(x,y,label+'    '+str(data[first]),color=color,fontproperties=font(10,True))
    ax.text(5.06,44,'+36',ha='center',color=colors[2],fontproperties=font(11,True))
    ax.text(3.05,-38,'−25',ha='center',color=colors[2],fontproperties=font(10,True))
    fig.text(.08,.026,'●  첫 PI 보정       ■  첫 양쪽 출력 0 보고       %는 왼쪽 출발 듀티',fontproperties=font(9),color=muted)
    fig.text(.95,.026,'출발 후 경과 시간 (초)',ha='right',fontproperties=font(9),color=muted)
    fig.savefig(HERE/'lead.png',dpi=140)


if __name__ == '__main__':
    draw()
