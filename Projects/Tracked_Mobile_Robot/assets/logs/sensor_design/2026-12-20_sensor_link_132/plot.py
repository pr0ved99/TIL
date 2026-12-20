"""Plot the retained 100 ms speed samples and the 500 to 400 CPS comparison."""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

here = Path(__file__).resolve().parent
summary = json.loads((here/'summary.json').read_text())['summary']
with (here/'corrections.csv').open() as f:
    rows = [r for r in csv.DictReader(f) if r['goal'] == '400' and int(r['n']) > 1]
ink, muted, blue, orange = '#112f45', '#486075', '#006DA6', '#BE4D11'
fonts = Path('/usr/share/fonts/opentype/noto')
normal, bold = [FontProperties(fname=fonts/f'NotoSansCJK-{k}.ttc') for k in ('Regular','Bold')]
fig = plt.figure(figsize=(12, 8.5), facecolor='white')


def text(x, y, s, size=11, color=ink, heavy=False):
    fig.text(x, y, s, fontsize=size, fontproperties=bold if heavy else normal, color=color)


text(.045, .944, 'TRACKED MOBILE ROBOT     /     SENSOR-LINK 132     /     2026.12.20', 10, muted, True)
text(.045, .883, '400 CPS에서 출력은 10% 아래였고, 카펫에서는 좌우 속도 차이가 컸다', 19, ink, True)
text(.045, .837, '전진 PI     ·     각 2초 중 첫 보정 이후 1.6초     ·     한 점은 0.1초간 평균 속도 (CPS)', 10.5, muted)
text(.713, .837, '● 왼쪽', 11, blue, True)
text(.793, .837, '■ 오른쪽', 11, orange, True)
text(.885, .837, '┄ 목표', 11, muted, True)
surfaces = [('marble','대리석'), ('carpet','카펫')]
for i, (surface, label) in enumerate(surfaces):
    y = .605-i*.255
    v = summary['400'][surface]
    text(.045, y+.17, label, 15, ink, True)
    text(.045, y+.126, '평균 CPS', 10, muted)
    for j, (side, color) in enumerate([('좌',blue),('우',orange)]):
        text(.045, y+.086-j*.041, f"{side}   {v['mean_cps'][j]:.1f}", 12, color, True)
    for col in range(3):
        session = 1+3*i+col
        run = [r for r in rows if int(r['session']) == session]
        x = .198+col*.268
        text(x, y+.17, f'{col+1}회', 10.5, ink, True)
        ax = fig.add_axes([x, y, .219, .151])
        ax.set_xlim(.04, 1.66)
        ax.set_ylim(249, 490)
        ax.set_yticks([300, 400, 480])
        ax.set_xticks([.1,.6,1.1,1.6])
        ax.grid(axis='y', color='#e4ebef')
        ax.axhline(400, color=muted, ls=(0,(4,3)), lw=1.1)
        for key, color, symbol in [('cps_L',blue,'o'), ('cps_R',orange,'s')]:
            ax.plot([(int(r['n'])-1)/10 for r in run], [int(r[key]) for r in run],
                    lw=1.45, marker=symbol, ms=3, color=color)
        ax.spines[:].set_visible(False)
        ax.tick_params(colors=muted, labelsize=9, length=0, pad=4)
text(.045, .265, '목표 500 CPS  →  400 CPS', 13, ink, True)
text(.713, .265, '가로축은 첫 보정 후 경과 시간 (초)', 10, muted)
for x, s in zip([.045,.195,.47,.735],['바닥','10% 도달 (102개 중)','목표 대비 평균 절대 오차','같은 시점의 좌우 차이']):
    text(x, .213, s, 10, muted, True)
for i, (surface, label) in enumerate(surfaces):
    y = .165-i*.045
    a, b = [summary[g][surface] for g in ('500','400')]
    text(.045,y,label,11,ink,True)
    for x, key, fmt, unit in [(.195,'cap_hits','d','회'),(.47,'mae_pct','.1f','%'),(.735,'mean_abs_gap_cps','.1f',' CPS')]:
        text(x,y,f'{a[key]:{fmt}}{unit}   →   {b[key]:{fmt}}{unit}',11,ink,True)
text(.045,.054,'각 조건 3회     ·     좌우 차이는 매 표본에서 구한 절댓값의 평균     ·     엔코더로 측정한 속도이며 차체의 이동 경로는 측정하지 않았다.',9.5,muted)
fig.savefig(here/'ground132.png', dpi=150)
fig.savefig(here/'ground132.pdf', metadata={'CreationDate':None})
