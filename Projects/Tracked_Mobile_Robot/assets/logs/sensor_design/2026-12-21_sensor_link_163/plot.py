"""Plot the measured left lead, aligned at each first powered telemetry sample."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

HERE = Path(__file__).resolve().parent


def font(size, weight='Regular'):
    return FontProperties(fname=f'/usr/share/fonts/opentype/noto/NotoSansCJK-{weight}.ttc', size=size)


def draw():
    with (HERE/'timeline.csv').open() as f:
        rows = list(csv.DictReader(f))
    fig, ax = plt.subplots(figsize=(10, 5.6))
    fig.subplots_adjust(left=.09, right=.96, top=.76, bottom=.24)
    ink = '#193146'
    fig.text(.055, .90, '공중 우회전 3회 모두 왼쪽이 100카운트 이상 앞섰다', color=ink, fontproperties=font(18,'Bold'))
    fig.text(.055, .83, '왼쪽 전진량 − 오른쪽 후진량  (카운트)     |     목표 속력 양쪽 400 CPS     |     출발 듀티 양쪽 9%', color='#466171', fontproperties=font(11))
    ax.set_xlim(-24, 1940)
    ax.set_ylim(-9, 122)
    ax.axhspan(100, 122, color='#f5edeb')
    ax.axhline(100, color='#915344', lw=1.2, ls='--')
    ax.text(18, 104, '중단 기준 100', color='#763623', fontproperties=font(10))
    for name, sid, color in [('1차','1','#007568'), ('2차','2','#a34a1e'), ('3차','5','#4858a0')]:
        group = [x for x in rows if x['session']==sid]
        zero = next(i for i,x in enumerate(group) if int(x['pwm_L'])==0)
        # Include the first unpowered report only. Do not smooth or extrapolate.
        x = [int(v['stm_encoder_ms'])-int(group[0]['stm_encoder_ms']) for v in group[:zero+1]]
        y = [int(v['L_lead']) for v in group[:zero+1]]
        ax.plot(x,y,'.-',color=color, lw=2.1, ms=6)
        ax.text(x[-1]+24, y[-1]+5, f'{name}  {y[-1]}', color=color, va='center',fontproperties=font(11,'Bold'))
        first = next((i for i,v in enumerate(group) if v['pi']=='1'),None)
        if first is not None:
            ax.plot(x[first], y[first], 'o', markerfacecolor='white',markeredgecolor=color,ms=8,mew=2)
    ax.spines[:].set_visible(False)
    ax.tick_params(axis='both', length=0, colors='#465e73', pad=7)
    ax.set_xticks(range(0,1801,200))
    ax.set_yticks(range(0,101,20))
    ax.set_axisbelow(True)
    ax.grid(axis='y',color='#dce6eb',linewidth=.75)
    ax.set_xlabel('구동 출력이 처음 기록된 시점부터 지난 시간 (ms)', fontproperties=font(10), color=ink, labelpad=7)
    fig.text(.055, .061, '빈 원은 첫 PI 보정이다. 2차는 그 전에 중단됐다. 각 선은 좌우 PWM이 처음 0으로 기록된 지점에서 끝난다.',fontproperties=font(10),color='#466171')
    fig.savefig(HERE/'lead.png',dpi=150)
    plt.close(fig)


if __name__ == '__main__':
    draw()
