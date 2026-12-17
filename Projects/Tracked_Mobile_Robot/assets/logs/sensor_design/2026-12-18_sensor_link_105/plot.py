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
assert (view['ctl'],view['goal'],view['goalR'],view['phase'],view['index'])==('PI_PAIR',500,320,'PASS',2)
ink,gray,teal,orange,grid='#132E44','#465D70','#006C70','#BD490E','#D4E2E9'
def face(bold=False):
    return FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if bold else 'Regular')+'.ttc')
mpl.rcParams.update({'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':grid,
                    'xtick.color':gray,'ytick.color':gray,'xtick.major.size':0,'ytick.major.size':0,'axes.axisbelow':True})
fig=plt.figure(figsize=(12,7.2))
def text(x,y,s,size=11,color=ink,b=False,align='left'):
    fig.text(x,y,s,fontproperties=face(b),fontsize=size,color=color,ha=align,va='center')
start,end = (int(mid[k])/1000 for k in ('start_ms','end_ms'))
window = [s for s in rows if int(s['analysis'])]
assert len(window) == int(mid['intervals']) and end-start == len(window)/10
sides = [('L','왼쪽',teal,'o',view['goal']),('R','오른쪽',orange,'s',view['goalR'])]
text(.058,.946,'SENSOR-LINK 105     /     2026.12.18     /     공중 전진 5초     /     좌우 독립 PI',10,teal,True)
text(.056,.87,f"감속 후 왼쪽은 평균 {mid['L_mean']}, 오른쪽은 {mid['R_mean']} CPS로 돌았다",20,ink,True)
text(.058,.807,f"왼쪽 목표는 500 CPS로 유지하고 오른쪽 목표만 500에서 320 CPS로 낮췄다. 분석한 {len(window)}개 구간 모두 왼쪽이 빨랐다.",11,gray)
text(.058,.733,'감속 후 속도 (CPS)    /    점선은 각 궤도의 최종 목표',11,ink,True)
text(.526,.733,'●  왼쪽',11,teal,True)
text(.61,.733,'■  오른쪽',11,orange,True)
def chart(bounds,series,zoom):
    ax = fig.add_axes(bounds)
    ax.grid(axis='y',color=grid,lw=.65)
    ax.tick_params(pad=6)
    if zoom:
        ax.set(xlim=(start,end+.045),xticks=[2,2.5,3,3.5,4,4.5],
               ylim=(245,555),yticks=[260,320,380,440,500])
    else:
        ax.set(xlim=(-.25,5.55),xticks=range(6),ylim=(-40,590),yticks=[0,250,500])
        ax.axvspan(start,end,color='#E4EFF2',lw=0)
    for key,label,color,mark,goal in sides:
        if zoom:
            ax.axhline(goal,color=color,ls=(0,(4,3)),lw=1.3,alpha=.78)
        ax.plot([int(r['elapsed_ms'])/1000 for r in series],[int(r['cps_'+key]) for r in series],
                marker=mark,ms=4.2 if zoom else 2.6,lw=1.75 if zoom else 1.35,color=color)
chart([.092,.415,.59,.27],window,True)
text(.058,.331,'출발부터 정지까지 (CPS)    /    음영은 분석 구간 2.0~4.5초',11,ink,True)
chart([.092,.156,.59,.13],rows,False)
text(.058,.066,'첫 엔코더 변화가 0초다. 점 하나는 직전 0.1초간의 평균 속도다.',10,gray)
text(.682,.066,'경과 시간 (초)',10,gray,False,'right')
def rule(y):
    fig.add_artist(plt.Line2D([.728,.949],[y,y],transform=fig.transFigure,color=grid,lw=.9))
text(.728,.733,'목표와 실측 비교 (CPS)',11,ink,True)
text(.728,.674,'항목',10,gray)
for j,txt in enumerate(['목표','평균','범위','평균 절대 오차']):
    text(.728,.62-j*.056,txt,10,gray)
for x,(key,label,color,_,goal) in zip([.87,.95],sides):
    text(x,.674,label,10,color,True,'right')
    values=[goal,mid[key+'_mean'],mid[key+'_low']+'~'+mid[key+'_high'],mid[key+'_mae']]
    for j,value in enumerate(values):
        text(x,.62-j*.056,str(value),10,color,True,'right')
rule(.651)
rule(.414)
text(.728,.36,'좌우 속도 차이',11,ink,True)
text(.728,.303,f"목표 180   /   평균 {mid['mean_gap']} CPS",11,ink,True)
text(.728,.237,f"보정 보고 {view['updates']}회 중 10% 출력 도달",10,gray)
text(.728,.187,f"왼쪽 {view['capL']}회    /    오른쪽 {view['capR']}회",11,ink,True)
text(.728,.066,'공중 고정 1회 · 지면 주행 미측정',10,gray)
fig.savefig(here/'speed105.pdf',metadata={'CreationDate':None})
fig.savefig(here/'speed105.png',dpi=130)
