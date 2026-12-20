"""Plot only the three saved runs from the 125 screen, offline."""
import csv
import json
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

here = Path(__file__).resolve().parent
with (here / 'corrections.csv').open() as f:
    rows = list(csv.DictReader(f))
runs = json.loads((here / 'summary.json').read_text())[1:]
averages = [mean(r['completed_metrics']['mean_cps'][i] for r in runs) for i in (0, 1)]
ink, gray, blue, orange = '#132f45', '#4a6475', '#006bb3', '#bf480e'
fonts = Path('/usr/share/fonts/opentype/noto')
regular, bold = [FontProperties(fname=fonts/f'NotoSansCJK-{k}.ttc') for k in ('Regular', 'Bold')]
fig = plt.figure(figsize=(12.6, 8.9), facecolor='white')

def label(x, y, text, size=10, color=ink, heavy=False):
    fig.text(x, y, text, fontsize=size, color=color, fontproperties=bold if heavy else regular)

label(.048, .94, 'TRACKED MOBILE ROBOT     /     SENSOR-LINK 127     ·     2026.12.20     /     공중 직진 PI', 10, gray, True)
label(.048, .876, '목표 500 CPS  ·  세 번의 평균은 왼쪽 %.1f, 오른쪽 %.1f CPS' % tuple(averages), 21, ink, True)
label(.048, .83, '첫 보정부터 마지막 보정까지 1.6초의 평균이다. 회색은 출발 구간이고 점선은 목표 속도다.', 10.5)
label(.764, .83, '●   왼쪽', 10.5, blue, True)
label(.856, .83, '◆   오른쪽', 10.5, orange, True)
for i, run in enumerate(runs):
    session = run['session']
    stats = run['completed_metrics']
    data = [r for r in rows if int(r['session']) == session]
    x = .077 + .316*i
    t = [int(r['ms'])/1000 for r in data]
    at = [int(r['applied_ms'])/1000 for r in data]
    label(x, .762, f'{session}회차    ·    보정 17회 후 정지 확인', 12.5, ink, True)
    label(x, .723, '평균 속도    좌 %.1f    우 %.1f CPS' % tuple(stats['mean_cps']), 10, gray)
    label(x, .675, '엔코더 속도 (CPS)', 9.5, gray)
    label(x, .417, 'PWM 듀티 (%%)     10%% 도달    좌 %d회 / 우 %d회' % tuple(stats['cap_reports']), 9.4, gray)
    for speed, y, h in [(True, .496, .153), (False, .243, .15)]:
        ax = fig.add_axes([x, y, .257, h])
        ax.spines[:].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis='y', color='#d3dee6', lw=.65)
        ax.tick_params(labelsize=8.5, length=0, pad=5, colors=gray)
        ax.set_xlim(0, 2.02)
        ax.set_xticks([0, .5, 1, 1.5, 2])
        ax.axvspan(0, t[0], color='#edf2f6', zorder=-1)
        if speed:
            ax.set_ylim(385, 555)
            ax.set_yticks([400, 450, 500, 550])
            ax.axhline(500, color=ink, lw=1.2, ls=(0,(4,3)))
        else:
            ax.set_ylim(8.8, 10.12)
            ax.set_yticks([9, 9.5, 10])
        for side, color, marker in [('L',blue,'o'),('R',orange,'D')]:
            if speed:
                ax.plot(t, [int(r['cps_'+side]) for r in data], color=color, marker=marker,
                        lw=1.5, ms=4.7, mec='white', mew=.4)
            else:
                v = [int(r['pm_'+side])/10 for r in data]
                ax.step([0]+at+[2], [9]+v+v[-1:], where='post', color=color, lw=1.65,
                        ls='-' if side == 'L' else '--')
    label(x+.047, .178, '첫 출력부터 경과 시간 (초)', 9, gray)
label(.048, .117, '출력 확인', 10.2, ink, True)
label(.143, .117, '100 ms마다 속도를 읽고 정한 좌우 출력 51쌍이 PC 계산과 일치했다. 그래프는 2초 명령 구간까지만 그렸다.', 10)
label(.048, .075, '정지 확인', 10.2, ink, True)
label(.143, .075, '양쪽 출력 0을 처음 보고한 STM32 시각은 첫 출력 후 2.045~2.055초다. 보고 시각만으로 실제 정지 시간을 알 수 없다.', 10)
label(.048, .028, '자료    125 화면의 원본 JSON 3건과 STM32 USB 엔코더 기록    /    첫 회는 탭 기록이 없어 속도 비교에서 제외했다.', 8.6, gray)
fig.savefig(here/'air127.png', dpi=135)
fig.savefig(here/'air127.pdf', metadata={'CreationDate':None})
