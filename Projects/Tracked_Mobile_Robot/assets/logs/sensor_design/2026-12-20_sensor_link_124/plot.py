"""Plot the three saved carpet trials archived here. No board access."""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

here = Path(__file__).resolve().parent
fonts = Path('/usr/share/fonts/opentype/noto')
reg, bold = (FontProperties(fname=fonts/f'NotoSansCJK-{k}.ttc') for k in ('Regular', 'Bold'))
ink, muted, grid, blue, orange = '#102e42', '#486074', '#d7e2ea', '#0966ad', '#c14a0d'
with (here/'corrections.csv').open() as f:
    rows = [r for r in csv.DictReader(f) if r['surface']=='carpet']
reports = json.loads((here/'summary.json').read_text())['runs']['carpet']
fig = plt.figure(figsize=(11.7, 8.27), facecolor='white')

def text(x, y, s, size=10, color=ink, heavy=False):
    fig.text(x, y, s, fontsize=size, fontproperties=bold if heavy else reg, color=color)

text(.062, .945, 'TRACKED MOBILE ROBOT     /     SENSOR-LINK 124      ·      2026.12.20     /     카펫 전진 PI     ·     2초', 10, muted, True)
text(.061, .885, '카펫에서 목표 500 CPS에 평균 왼쪽 439.0, 오른쪽 435.6 CPS', 19, ink, True)
text(.062, .84, '저장된 세 구간에서 측정한 속도와 그 직후의 출력이다. 점선은 목표 속도, 회색은 첫 보정 전 구간이다.', 10)
text(.755, .84, '●   왼쪽', 10, blue, True)
text(.846, .84, '◆   오른쪽', 10, orange, True)
for idx, rep in enumerate(reports):
    session = rep['session']
    data = [r for r in rows if int(r['session']) == session]
    stats = rep['completed_metrics']
    t = [int(r['ms'])/1000 for r in data]
    applied = [int(r['applied_ms'])/1000 for r in data]
    x = .078+.308*idx
    text(x, .775, f'세션 {session}    ·    17회 보정 후 정지 확인', 11.7, ink, True)
    text(x, .737, '평균 속도    좌 %.2f     우 %.2f CPS' % tuple(stats['mean_cps']), 10, muted)
    for is_speed, y, height in ((True, .505, .178), (False, .258, .154)):
        ax = fig.add_axes([x, y, .255, height])
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=5, labelsize=9, colors=muted)
        ax.grid(axis='y', linewidth=.7, color=grid)
        ax.set_xlim(0, 2.02)
        ax.set_xticks([0, .5, 1, 1.5, 2])
        ax.set_axisbelow(True)
        ax.axvspan(0, t[0], color='#edf2f6', zorder=-2)
        if is_speed:
            ax.set_ylim(275, 560)
            ax.set_yticks([300,350,400,450,500,550])
            ax.axhline(500, ls=(0,(4,3)), lw=1.2, color=ink)
            text(x, .695, '엔코더 속도 (CPS)    ·    점선은 목표 속도', 9, muted)
        else:
            ax.set_ylim(8.3,10.2)
            ax.set_yticks([8.5,9,9.5,10])
            text(x, .425, 'PWM 듀티 (%%)    ·    10%% 도달    좌 %d회 / 우 %d회' % tuple(stats['cap_reports']), 9, muted)
        for side, color, marker in [('L',blue,'o'), ('R',orange,'D')]:
            if is_speed:
                ax.plot(t, [int(r['cps_'+side]) for r in data], marker=marker, ms=4.0, mew=.4,
                        markeredgecolor='white', color=color, lw=1.6)
            else:
                values = [int(r['pm_'+side])/10 for r in data]
                ax.step([0]+applied+[2], [9]+values+values[-1:], where='post', color=color,
                        ls='-' if side=='L' else '--', lw=1.65)
        if not is_speed:
            text(x+.055, .196, '첫 출력부터 경과 시간 (초)', 9, muted)
text(.062, .137, '평균 구간', 10, ink, True)
text(.151, .137, '각 파일에서 첫 보정부터 마지막 보정까지 1.6초씩 비교했다. 10% 상한에 닿은 횟수는 전체 102개 출력 중 52개다.', 9.6)
text(.062, .090, '바닥 비교', 10, ink, True)
text(.151, .090, '대리석 세 건의 10% 상한 도달률은 19.6%, 카펫은 51.0%였다. 100 ms별 좌우 속도 차이도 평균 25.8에서 70 CPS로 커졌다.', 9.6)
text(.062, .038, '자료    조종 탭 원본 JSON 3건    /    엔코더로 궤도 회전을 측정했다. 차체의 실제 이동 거리와 정지 시간은 측정하지 않았다.', 8.6, muted)
fig.savefig(here/'carpet124.png', dpi=145)
fig.savefig(here/'carpet124.pdf', metadata={'CreationDate': None})
