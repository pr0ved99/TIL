"""One-page summary of the measured 12% forward encoder rates."""
import csv
from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

here = Path(__file__).resolve().parent
def read(name):
    with (here / name).open() as f:
        return list(csv.DictReader(f))
rows = [r for r in read('intervals.csv') if int(r['elapsed_ms']) <= 5400]
short, mid, *seconds = read('speeds.csv')
ink, gray, teal, orange, grid = '#112D43', '#465D70', '#006C70', '#BC4612', '#D5E1E8'
def face(bold=False):
    return FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if bold else 'Regular')+'.ttc')
mpl.rcParams.update({'axes.spines.top': False,'axes.spines.right': False,'axes.spines.left': False,
                     'axes.edgecolor': grid,'xtick.color':gray,'ytick.color':gray,'axes.axisbelow':True,
                     'font.size':10,'xtick.major.size':0,'ytick.major.size':0})
fig = plt.figure(figsize=(12,7.2),facecolor='white')
def label(x,y,s,size=11,col=ink,bold=False,align='left'):
    fig.text(x,y,s,fontsize=size,color=col,fontproperties=face(bold),ha=align,va='center')
label(.06,.944,'SENSOR-LINK 100     /     2026.12.18     /     공중 전진     /     고정 듀티 12% · 5초',10,teal,True)
label(.058,.868,f"가운데 4초 동안 왼쪽이 평균 {float(mid['mean_gap_cps']):g} CPS 더 빨랐다",22,ink,True)
label(.06,.8,'첫 엔코더 변화가 기록된 시각을 0초로 잡았다. 음영은 평균에 사용한 0.5~4.5초 구간이다.',11,gray)
ax=fig.add_axes([.079,.36,.63,.36])
ax.axvspan(.5,4.5,color='#E8F3F5')
ax.set(xlim=(-.25,5.4),ylim=(-55,1000),xticks=range(6),yticks=range(0,1001,200))
ax.tick_params(pad=6)
ax.grid(axis='y',color=grid,linewidth=.7)
ax.axhline(500,color='#72899D',ls='--',lw=1)
for side,color,symbol in [('left',teal,'o'),('right',orange,'s')]:
    ax.plot([float(r['elapsed_ms'])/1000 for r in rows],[float(r[side+'_cps']) for r in rows],
            marker=symbol,ms=2.7,color=color,lw=1.85)
label(.079,.755,'엔코더 속도 (CPS)',10,gray,True)
label(.709,.294,'경과 시간 (초)',10,gray,False,'right')
label(.075,.294,'점선은 검토 중인 500 CPS 기준이다.',10,gray)
label(.753,.755,'0.5~4.5초 평균',11,ink,True)
for i,(side,name,color) in enumerate([('left','●  왼쪽',teal),('right','■  오른쪽',orange)]):
    yy=.68-i*.204
    label(.753,yy,name,11,color,True)
    label(.751,yy-.054,mid[side+'_mean']+' CPS',19,color,True)
    label(.753,yy-.106,f"범위  {float(mid[side+'_min']):g}~{float(mid[side+'_max']):g} CPS",10,gray)
fig.add_artist(plt.Line2D([.06,.94],[.244,.244],transform=fig.transFigure,color=grid,lw=1))
label(.06,.192,'측정 시간을 늘려서 보인 차이',12,ink,True)
label(.06,.135,'오른쪽은 첫 1초 구간(0.5~1.5초)에 평균 672 CPS, 마지막 1초 구간(3.5~4.5초)에 724 CPS를 기록했다.',11,ink)
label(.06,.069,'STM32 USB 엔코더 100 ms 간격  ·  양쪽 +120‰ 요청 1회  ·  속도 보정 미사용  ·  지면 주행과 500 CPS 추종은 미측정',10,gray)
fig.savefig(here/'speed100.pdf')
fig.savefig(here/'speed100.png',dpi=145)
