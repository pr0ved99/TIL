"""Render the speed traces and compare both 9% starts at their actual timestamps."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

HERE = Path(__file__).resolve().parent
INK, GRAY, RED = '#142E46', '#485F72', '#ae3050'
COLORS = {90: '#ae5705', 100: '#086d99', 110: '#6446b4', 120: '#00806e'}


def font(n, bold=False):
    variant = 'Bold' if bold else 'Regular'
    return FontProperties(fname=f'/usr/share/fonts/opentype/noto/NotoSansCJK-{variant}.ttc', size=n)


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


points = read(HERE/'samples.csv')
summary = read(HERE/'summary.csv')
prev = read(HERE.with_name('2026-12-21_sensor_link_152')/'right_reverse.csv')
fig, (a, b) = plt.subplots(1, 2, figsize=(12.3, 5.7), dpi=140, gridspec_kw={'width_ratios':[1.52, 1]})
fig.subplots_adjust(left=.065, right=.965, top=.705, bottom=.226, wspace=.245)
fig.text(.042, .9, '오른쪽 후진  ·  같은 9%에서 출발 결과가 달라졌다',
         fontproperties=font(19, True), color=INK)
fig.text(.044, .826, 'SENSOR-LINK 153    /    공중 고정    /    오른쪽 단독    /    PI 꺼짐    /    10% → 11% → 12% → 9%',
         fontproperties=font(11), color=GRAY)
for ax, name in [(a, '153회차  ·  듀티별 속력 (CPS)'), (b, '9% 후진  ·  출발점부터 회전량 (카운트)')]:
    ax.set_title(name, loc='left', fontproperties=font(12,True), color=INK, pad=15)
    ax.spines[:].set_visible(False)
    ax.grid(axis='y',color='#DFE7EC')
    ax.set_axisbelow(True)
    ax.tick_params(length=0, pad=6, colors=GRAY)
for trial in summary:
    pm = int(trial['pm'])
    r = [x for x in points if int(x['pm']) == pm]
    a.plot([int(x['ms'])/1000 for x in r], [-int(x['cps_R']) for x in r],
           lw=1.85, color=COLORS[pm], label=f'{pm//10}%')
    if pm == 90:
        # The last active sample precedes coasting. Use the measured starting count.
        base = int(r[3]['count_R']) + int(trial['counts_at_initial_end'])
        b.plot([0]+[int(x['ms']) for x in r[:7]],
               [0]+[base-int(x['count_R']) for x in r[:7]],
               color=COLORS[pm], lw=2.2, marker='o', label='153회차  완료')
b.plot([0]+[int(x['ms']) for x in prev], [0]+[-int(x['signed_count_from_start']) for x in prev],
       color=RED, marker='s', lw=2.2, label='152회차  중단')
a.set(xlim=(0,5), ylim=(0,825), xticks=range(6), yticks=range(0,801,200))
b.set(xlim=(-5,680), ylim=(0,310), xticks=range(0,651,100), yticks=range(0,301,50))
a.set_xlabel('구동 시간 (초)', color=GRAY, fontproperties=font(10))
b.set_xlabel('구동 시작 후 시간 (ms)', color=GRAY, fontproperties=font(10))
a.legend(ncol=4, loc='lower right', frameon=False, prop=font(10), handlelength=1.5)
b.legend(loc='upper left', frameon=False, prop=font(10))
fig.text(.044, .061, '후진 방향을 양수로 표시했다. 153회차의 9%는 12% 시험 후 정지한 상태에서 시작했다. 각 조건의 측정은 한 번씩이다.',
         fontproperties=font(10), color=GRAY)
fig.savefig(HERE/'speed.png')
