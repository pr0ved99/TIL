"""Trace of 100 ms USB rates. Report counts are from the completed operator session."""
import csv
import json
from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

here=Path(__file__).resolve().parent
def table(name):
    with (here/name).open() as f:
        return list(csv.DictReader(f))

rows = table('intervals.csv')
mid = table('speeds.csv')[0]
with (here/'end.jsonl').open() as f:
    view=next(x for _,_,x in map(json.loads,f) if x.get('kind')=='pv_state')
assert (view['ctl'],view['goal'],view['phase'],view['index'])==('PI',500,'PASS',2)
ink,gray,teal,orange,grid='#132E44','#465D70','#006C70','#BD490E','#D4E2E9'
def face(bold=False):
    return FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if bold else 'Regular')+'.ttc')
mpl.rcParams.update({'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':grid,
                    'xtick.color':gray,'ytick.color':gray,'xtick.major.size':0,'ytick.major.size':0,'axes.axisbelow':True})
fig=plt.figure(figsize=(12,7.2))
def text(x,y,s,size=11,color=ink,b=False,align='left'):
    fig.text(x,y,s,fontproperties=face(b),fontsize=size,color=color,ha=align,va='center')
text(.057,.946,'SENSOR-LINK 102     /     2026.12.18     /     공중 전진     /     PI 500 CPS · 5초',10,teal,True)
text(.055,.875,'500 CPS를 목표로 왼쪽은 평균 507.5, 오른쪽은 500.25 CPS로 돌았다',19,ink,True)
text(.057,.81,'첫 엔코더 변화 후 0.5~4.5초의 속도다. 점 하나는 직전 0.1초 동안의 평균이며 점선은 목표 속도다.',11,gray)
def draw(ax,data,top):
    ax.grid(axis='y',color=grid,lw=.7)
    ax.tick_params(pad=6)
    ax.axhline(500,color='#64788F',ls=(0,(4,3)),lw=1.25)
    for side,color,marker in [('L',teal,'o'),('R',orange,'s')]:
        ax.plot([int(r['elapsed_ms'])/1000 for r in data],[float(r[side]) for r in data],
                marker=marker,ms=3.5 if top else 2.5,lw=1.8 if top else 1.45,color=color)
text(.06,.74,'가운데 4초의 속도 변동 (CPS)',11,ink,True)
text(.52,.74,'●  왼쪽',11,teal,True)
text(.61,.74,'■  오른쪽',11,orange,True)
ax=fig.add_axes([.089,.405,.595,.29])
ax.set(xlim=(.5,4.55),xticks=[.5,1.5,2.5,3.5,4.5],ylim=(435,565),yticks=[440,460,480,500,520,540,560])
draw(ax,[r for r in rows if 500<int(r['elapsed_ms'])<=4500],True)
text(.06,.316,'출발부터 정지까지 (CPS)',11,ink,True)
ax=fig.add_axes([.089,.146,.595,.137])
ax.set(xlim=(-.26,5.65),xticks=range(6),ylim=(-33,610),yticks=[0,250,500])
ax.axvspan(.5,4.5,color='#E8F1F4')
draw(ax,rows,False)
text(.685,.072,'첫 변화 이후 경과 시간 (초)',10,gray,False,'right')
text(.737,.737,'목표에서 벗어난 크기',11,ink,True)
text(.737,.69,'0.1초마다 오차의 절댓값을 평균',10,gray)
for i,(side,label,color) in enumerate([('L','왼쪽',teal),('R','오른쪽',orange)]):
    text(.737,.618-i*.069,label,11,color,True)
    text(.946,.618-i*.069,f"{float(mid[side+'_mae']):g} CPS",14,color,True,'right')
fig.add_artist(plt.Line2D([.737,.95],[.49,.49],transform=fig.transFigure,color=grid,lw=1))
text(.737,.434,'10% 출력 도달 횟수',11,ink,True)
text(.737,.383,f"전체 보정 보고 {view['updates']}회 중",10,gray)
text(.737,.319,f"왼쪽 {view['capL']}회",13,teal,True)
text(.844,.319,f"오른쪽 {view['capR']}회",13,orange,True)
text(.737,.234,'양쪽 모두 9%로 출발했다.',10,gray)
text(.737,.19,'상한에 닿은 시각은 기록되지 않았다.',10,gray)
text(.737,.098,'공중 고정 1회 · 지면 부하 미측정',10,ink,True)
fig.savefig(here/'speed102.pdf')
fig.savefig(here/'speed102.png',dpi=130)
