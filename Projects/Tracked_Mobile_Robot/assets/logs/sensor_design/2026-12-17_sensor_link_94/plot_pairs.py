"""Plot the four observed 22:54 runs, without splicing the individual-track data."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D

here = Path(__file__).resolve().parent
def data(filename):
    with (here/filename).open() as f:
        return list(csv.DictReader(f))

runs = data('later_runs.csv')
raw = {int(r['seq']):r for r in data('later_intervals.csv')}
assert ''.join(g['direction'] for g in runs)=='WSDA'
names = ['전진','후진','우회전 방향','좌회전 방향']
navy, muted, blue, red, teal = '#152F46','#485D71','#125CB7','#BA471B','#006753'
fig=plt.figure(figsize=(12.8,8.6),facecolor='white')

def font(size,bold):
    style='Bold' if bold else 'Regular'
    return FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-'+style+'.ttc',size=size)

def note(x,y,s,sz=11,c=navy,b=False,align='left'):
    fig.text(x,y,s,va='center',ha=align,fontproperties=font(sz,b),color=c)

def rule(y):
    fig.add_artist(Line2D([.05,.95],[y,y],transform=fig.transFigure,color='#CDDAE3',lw=.85))

def cps(n):
    return f'{float(n):+,.1f}'.replace('-','−').removesuffix('.0')

note(.05,.952,'SENSOR-LINK 94     /     2026.12.17     /     22시 54분     /     공중 구동',11,teal,True)
note(.05,.891,'MDD10A 수동 버튼으로 확인한 양쪽 궤도 속도',22,navy,True)
note(.05,.834,'전진은 왼쪽이 472.5 CPS 더 빨랐고, 후진은 좌우 속력 차이가 158.5 CPS였다.',13)
note(.05,.772,'관측한 방향과 버튼',10,muted,True)
note(.318,.772,'시간에 따른 방향과 속도',10,muted,True)
note(.708,.772,'가운데 2초 평균',10,muted,True,'center')
note(.901,.772,'0.1초 최고 속력¹',10,muted,True,'center')
rule(.746)
for idx,(run,name) in enumerate(zip(runs,names)):
    y=.678-.13*idx
    note(.05,y+.022,name,14,navy,True)
    note(.05,y-.021,run['expected_buttons'].replace('+',' + '),10.8,muted)
    ax=fig.add_axes([.25,y-.05,.32,.1])
    a,b=int(run['first_seq']),int(run['last_seq'])
    mid=(b-a+1-20)//2
    ax.axvspan(mid*.1,mid*.1+2,color='#E2F3EF')
    ax.axhline(0,color='#A0B1BF',lw=.85)
    for side,color,style,dy in [('left',blue,'solid',.022),('right',red,'dashed',-.022)]:
        vals=[float(raw[n][side+'_cps']) for n in range(a,b+1)]
        ax.stairs(vals,[k/10 for k in range(len(vals)+1)],baseline=None,color=color,lw=1.75,linestyle=style)
        note(.616,y+dy,'왼쪽' if side=='left' else '오른쪽',10.4,color,True)
        note(.766,y+dy,cps(run['mid_2s_'+side]),13,color,True,'right')
        note(.935,y+dy,f"{float(run['peak_abs_'+side]):,.0f}",13,color,True,'right')
    ax.spines[:].set_visible(False)
    ax.set(xlim=(0,5),ylim=(-11000,11000),yticks=[-9000,0,9000],xticks=range(6))
    ax.set_yticklabels(['−9k','0','+9k'])
    if idx!=3:
        ax.tick_params(labelbottom=False)
    ax.tick_params(length=0,labelsize=8.7,colors=muted,pad=3)
    if idx!=3:rule(y-.065)
note(.05,.184,'그래프는 구간별 경과 시간(초)과 CPS를 나타낸다. 연녹색은 평균 구간이며 +는 전진, −는 후진이다.',10,muted)
note(.05,.151,'¹ 각 궤도에서 따로 찾은 0.1초 최고 속력이다. 같은 시점에 두 궤도가 각각 8,850 CPS 이상인 구간은 우회전 방향에서 관측됐다.',10,muted)
rule(.127)
note(.05,.089,'LiPo +선 표시',12,teal,True)
note(.189,.089,'기본 0.33 A      /      양쪽 출발 시 3 A 미만      /      회전 유지 0.93 A      /      기본 대비 +0.60 A',12,navy,True)
note(.05,.042,'전류는 별도로 읽은 계기 표시다. 개별 구간과의 시각 동기화, 순간 기동 전류, 버튼 듀티, 지면 주행 속도는 확인하지 않았다.',10,muted)
fig.savefig(here/'pairs94.pdf',metadata={'CreationDate':None})
fig.savefig(here/'pairs94.png',dpi=160)
