"""Aligned D telemetry and PI-window means, based only on saved samples."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

HERE = Path(__file__).resolve().parent
ink, muted = '#18334a', '#455c70'


def font(size, bold=False):
    w = 'Bold' if bold else 'Regular'
    return FontProperties(fname=f'/usr/share/fonts/opentype/noto/NotoSansCJK-{w}.ttc',size=size)


def read(name):
    with (HERE / name).open() as f:
        return list(csv.DictReader(f))


def draw():
    summary, samples = read('summary.csv'), read('timeline.csv')
    fig = plt.figure(figsize=(12,5.6))
    a = fig.add_axes([.078,.22,.46,.52])
    b = fig.add_axes([.645,.22,.307,.52])
    fig.text(.05,.885,'공중 우회전 5회 중 첫 번째만 좌우 차이가 100카운트를 넘었다',
             fontproperties=font(17,True),color=ink)
    fig.text(.05,.814,'좌 +400 / 우 −400 CPS    ·    출발 +90 / −90‰    ·    5초    ·    100카운트 중단 조건을 우회전에서만 해제',
             fontproperties=font(11),color=muted)
    for ax in (a,b):
        ax.tick_params(axis='both',length=0,pad=6,colors=muted)
        ax.spines[:].set_visible(False)
        ax.set_axisbelow(True)
    a.set(xlim=(-.08,5.93),ylim=(-18,325),xticks=range(6),yticks=range(0,301,50))
    a.set_title('왼쪽 전진량 − 오른쪽 후진량  (카운트)',loc='left',fontproperties=font(11,True),color=ink,pad=9)
    a.grid(axis='y',color='#e1e8ec')
    a.axhline(100,lw=1.1,ls='--',c=muted)
    a.text(3.7,112,'기존 중단 기준',fontproperties=font(9),color=muted)
    b.set(xlim=(327,411),ylim=(4.55,-.55),xticks=[340,360,380,400])
    b.set_yticks(range(5),[f'{i}차' for i in range(1,6)],fontproperties=font(10))
    b.set_title('첫 PI 보정부터 마지막까지 평균 속력  (CPS)',loc='left',fontproperties=font(11,True),color=ink,pad=9)
    b.grid(axis='x',color='#e1e8ec')
    b.axvline(400,lw=1.1,ls='--',color=muted)
    colors = ['#ae4216','#455ca3','#036953','#84428b','#117e99']
    left, right = '#036953', '#ae4216'
    for i,r in enumerate(summary):
        group = [x for x in samples if x['session']==r['session'] and int(x['ms'])<=int(r['zero_pwm_ms'])]
        ts = [int(x['ms'])/1000 for x in group]
        gaps = [int(x['gap']) for x in group]
        a.plot(ts,gaps,color=colors[i],lw=2 if i==0 else 1.5)
        label_y = [294,44,74,14,-10][i]
        a.plot([ts[-1],5.31],[gaps[-1],label_y],color=colors[i],lw=.85)
        a.text(5.35,label_y,f'{i+1}차',fontproperties=font(9,True),color=colors[i],va='center')
        l,rr = [float(r['mean_cps_'+s]) for s in 'LR']
        b.plot([rr,l],[i,i],color='#bfcdd3',lw=2)
        for x,dy,col in [(l,-.097,left),(rr,.097,right)]:
            b.scatter([x],[i+dy],s=28,c=col,zorder=3)
            b.text(x+(-1.75 if dy>0 else 1.75),i+dy,f'{x:.1f}',color=col,
                   ha='right' if dy>0 else 'left',va='center',fontsize=9,bbox=dict(fc='white',ec='none',pad=.2))
    fig.text(.078,.094,'출발 후 시간 (초)   ·   첫 PWM 0 보고까지',fontproperties=font(10),color=muted)
    fig.text(.645,.094,'● 왼쪽 전진',fontproperties=font(10,True),color=left)
    fig.text(.76,.094,'● 오른쪽 후진',fontproperties=font(10,True),color=right)
    fig.savefig(HERE/'comparison.png',dpi=135)
    plt.close(fig)


if __name__ == '__main__':
    draw()
