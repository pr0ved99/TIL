"""Plot the two complete air trials archived here. No board access."""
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
    rows = list(csv.DictReader(f))
reports = json.loads((here/'summary.json').read_text())
fig = plt.figure(figsize=(11.7, 8.27), facecolor='white')

def text(x, y, s, size=10, color=ink, heavy=False):
    fig.text(x, y, s, fontsize=size, fontproperties=bold if heavy else reg, color=color)

text(.062, .945, 'TRACKED MOBILE ROBOT     /     SENSOR-LINK 121      ·      2026.12.20     /     공중 전진 PI     ·     2초', 10, muted, True)
text(.061, .885, '목표는 양쪽 500 CPS, 두 번의 보정 구간 평균은 478.75~482.50 CPS', 20, ink, True)
text(.062, .84, '점은 보정 직전의 엔코더 속도다. 아래 계단선은 그 측정값으로 계산한 다음 출력이다.', 10.5)
text(.755, .84, '●   왼쪽', 10, blue, True)
text(.846, .84, '◆   오른쪽', 10, orange, True)
for idx, rep in enumerate(reports[1:]):
    session = rep['session']
    data = [r for r in rows if int(r['session']) == session]
    stats = rep['completed_metrics']
    t = [int(r['ms'])/1000 for r in data]
    applied = [int(r['applied_ms'])/1000 for r in data]
    x = .088+.468*idx
    text(x, .775, f'{session}회차    ·    17회 보정 후 정지 확인', 12.5, ink, True)
    text(x, .737, '평균 속도    좌 %.2f     우 %.2f CPS' % tuple(stats['mean_cps']), 10, muted)
    for is_speed, y, height in ((True, .505, .178), (False, .258, .154)):
        ax = fig.add_axes([x, y, .38, height])
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=5, labelsize=9, colors=muted)
        ax.grid(axis='y', linewidth=.7, color=grid)
        ax.set_xlim(0, 2.02)
        ax.set_xticks([0, .5, 1, 1.5, 2])
        ax.set_axisbelow(True)
        ax.axvspan(0, t[0], color='#edf2f6', zorder=-2)
        if is_speed:
            ax.set_ylim(335, 555)
            ax.set_yticks([350,400,450,500,550])
            ax.axhline(500, ls=(0,(4,3)), lw=1.2, color=ink)
            text(x, .695, '엔코더 속도 (CPS)    ·    점선은 목표 속도', 9, muted)
        else:
            ax.set_ylim(8.85,10.2)
            ax.set_yticks([9,9.5,10])
            text(x, .425, 'PWM 듀티 (%%)    ·    10%% 도달    좌 %d회 / 우 %d회' % tuple(stats['cap_reports']), 9, muted)
        for side, color, marker in [('L',blue,'o'), ('R',orange,'D')]:
            if is_speed:
                ax.plot(t, [int(r['cps_'+side]) for r in data], marker=marker, ms=4.4, mew=.4,
                        markeredgecolor='white', color=color, lw=1.6)
            else:
                values = [int(r['pm_'+side])/10 for r in data]
                ax.step([0]+applied+[2], [9]+values+values[-1:], where='post', color=color,
                        ls='-' if side=='L' else '--', lw=1.65)
        if not is_speed:
            text(x+.118, .196, '첫 출력부터 경과 시간 (초)', 9, muted)
text(.062, .137, '평균 계산', 10, ink, True)
text(.151, .137, '회색 출발 구간을 빼고 첫 보정부터 마지막 보정까지 1.6초를 비교했다. 그래프는 2초 명령 구간까지만 표시했다.', 9.6)
text(.062, .090, '첫 시도', 10, ink, True)
text(.151, .090, '좌우 엔코더가 68 / 83카운트 증가한 뒤 중단됐다. 이때의 탭 기록이 없어 위 비교에서 제외했다.', 9.6)
text(.062, .038, '자료    조종 탭 원본 JSON 2건과 STM32 USB 기록    /    두 번 모두 17개 보정값이 PC 재계산과 일치했다. 지면 주행은 미측정이다.', 8.6, muted)
fig.savefig(here/'air121.png', dpi=145)
fig.savefig(here/'air121.pdf', metadata={'CreationDate': None})
