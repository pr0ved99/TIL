"""Plot USB speed intervals and equal-window comparisons, without smoothing."""
import csv
from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

here=Path(__file__).resolve().parent
def table(name):
    with (here/name).open() as f:
        return list(csv.DictReader(f))
s=table('speeds.csv')
trace=[r for r in table('intervals.csv') if r['run']=='98' and int(r['interval'])>0]
ink,muted,grid='#152F42','#445D70','#DFE7EB'
colors=('#006C70','#C34B15')
def font(b=False):
    return FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc')
mpl.rcParams.update({'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':grid,
                     'xtick.color':muted,'ytick.color':muted,'axes.axisbelow':True,'font.size':11})
f=plt.figure(figsize=(12,6.2),facecolor='white')
def label(x,y,t,size=11,c=ink,b=False):
    f.text(x,y,t,fontproperties=font(b),fontsize=size,color=c,va='center')
label(.052,.935,'SENSOR-LINK 98     /     2026.12.18     /     공중 전진',10,colors[0],True)
label(.05,.85,'12%로 함께 출발했을 때 왼쪽이 308 CPS 더 빨랐다',21,ink,True)
label(.052,.771,'양쪽에 같은 듀티를 1초간 요청했다. 음영은 평균에 사용한 0.5초 구간이다.',11,muted)
for j,name in enumerate(('왼쪽','오른쪽')):
    label(.813+j*.069,.77,'● '+name,11,colors[j],True)
ax=f.add_axes([.09,.239,.478,.408])
bx=f.add_axes([.68,.239,.28,.408])
label(.055,.692,'12% 전진 중 0.1초마다 측정한 속도 (CPS)',13,ink,True)
label(.638,.692,'후반 0.5초 평균 (CPS)',13,ink,True)
for a in ax,bx:
    a.grid(axis='y',color=grid,linewidth=.75)
    a.set_ylim(-85,1030)
    a.set_yticks(range(0,1001,200))
    a.tick_params(length=0,pad=6,labelsize=10)
    a.axhline(0,color='#A6B8BF',linewidth=.9)
ax.set_xlim(.4,15.65)
ax.set_xticks([1,3,5,7,9,11,13,15])
ax.axvspan(5.5,10.5,color='#DFEFF1',zorder=0)
for k,(var,clr) in enumerate(zip(('left_cps','right_cps'),colors)):
    vals=[int(r[var]) for r in trace]
    ax.plot([int(r['interval']) for r in trace],vals,color=clr,marker='o' if not k else 's',markersize=4.6,linewidth=2)
    means=[int(r[var]) for r in s]
    bars=bx.bar([i+(2*k-1)*.18 for i in range(3)],means,width=.33,color=clr)
    bx.bar_label(bars,padding=4,color=clr,fontsize=11,fontweight='bold')
ax.set_xlabel('처음 변화가 잡힌 구간부터 센 순번 (각 0.1초)',fontproperties=font(),fontsize=10,labelpad=9,color=muted)
bx.set_xticks([0,1,2],['9%\n74회','9%\n93회','12%\n98회'],fontproperties=font())
label(.052,.075,'세 시험에서 모두 6~10번째 구간을 비교했다. 12%는 한 번 측정했으며, 지면에서의 속도와 기동 전류는 측정하지 않았다.',10,muted)
for ext in ('png','pdf'):
    f.savefig(here/('speed98.'+ext),dpi=155)
