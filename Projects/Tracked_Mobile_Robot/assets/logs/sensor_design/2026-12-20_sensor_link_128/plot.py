"""Draw the six saved trials and the frequency of reaching the 10% duty ceiling."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

here = Path(__file__).resolve().parent
data = json.loads((here/'summary.json').read_text())
ink, gray, blue, orange = '#132f45', '#456273', '#0069ab', '#bf480e'
fonts = Path('/usr/share/fonts/opentype/noto')
regular, bold = [FontProperties(fname=fonts/f'NotoSansCJK-{k}.ttc') for k in ('Regular', 'Bold')]
fig = plt.figure(figsize=(12.4, 7.7), facecolor='white')


def label(x, y, text, size=10, color=ink, heavy=False):
    fig.text(x, y, text, fontsize=size, color=color, fontproperties=bold if heavy else regular)


label(.05, .94, 'TRACKED MOBILE ROBOT     /     SENSOR-LINK 128     ·     2026.12.20     /     전진 PI  ·  125 화면', 10, gray, True)
label(.05, .87, '카펫에서는 출력 상한에 더 자주 닿았고 양쪽 평균 속도도 낮았다', 21, ink, True)
label(.05, .82, '양쪽 목표 500 CPS    ·    출발 9%    ·    상한 10%    ·    2초씩 바닥별 3회    ·    여섯 건 모두 정지 보고 확인', 11, gray)
for i, (key, name) in enumerate([('marble', '대리석'), ('carpet', '카펫')]):
    item = data['saved_only'][key]
    x = .05 + i*.48
    label(x, .745, name, 15, ink, True)
    label(x+.083, .746, '평균    좌 %.1f    /    우 %.1f CPS' % tuple(item['mean_cps']), 11, ink)
    ax = fig.add_axes([x+.045, .40, .368, .284])
    ax.axhline(500, ls=(0,(4,3)), color=gray, lw=1.25)
    ax.set_ylim(375, 527)
    ax.set_yticks([400, 425, 450, 475, 500])
    ax.set_xlim(-.5, 2.5)
    runs = [r for r in data['runs'] if r['surface'] == key]
    for n, r in enumerate(runs):
        left, right = r['completed_metrics']['mean_cps']
        ax.plot([n-.14,n+.14], [left,right], color='#adbfca', lw=2)
        for pos, v, color, symbol in ((n-.14,left,blue,'o'), (n+.14,right,orange,'s')):
            ax.plot(pos, v, symbol, color=color, ms=8)
            ax.text(pos, v+9, f'{v:.1f}', color=color, ha='center', fontsize=10, weight='bold')
    ax.set_xticks(range(3), [f"#{r['session']}" for r in runs])
    ax.spines[:].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis='y', color='#e5ecf0')
    ax.tick_params(length=0, pad=7, colors=gray)
    pct = item['cap_percent_both']
    label(x, .302, '10% 출력 횟수', 11, ink, True)
    label(x+.211, .302, f"{sum(item['cap_reports'])} / {2*item['pairs']}회     {pct:.1f}%", 12, ink, True)
    ax = fig.add_axes([x, .25, .409, .024])
    ax.set_xlim(0, 100)
    ax.barh(0, 100, color='#e5ecf0')
    ax.barh(0, pct, color='#176b68')
    ax.axis('off')
label(.05, .186, '●  왼쪽', 10, blue, True)
label(.125, .186, '■  오른쪽', 10, orange, True)
label(.223, .186, '점선은 목표 500 CPS, #은 저장 파일의 세션 번호다. 속도는 첫 보정 이후 1.6초의 평균이다.', 10, gray)
label(.05, .116, '출력 집계', 10, ink, True)
label(.143, .116, '바닥마다 3회 × 17번 보정 × 좌우 2개에서 PWM이 100‰에 도달한 횟수를 셌다. 좌우 102쌍이 PC 계산과 일치했다.', 10)
label(.05, .066, '해석 범위', 10, ink, True)
label(.143, .066, '엔코더로 궤도 회전 속도를 비교했다. 차체의 실제 이동 거리, 직진 오차와 정지 거리는 측정하지 않았다.', 10)
fig.savefig(here/'ground128.png', dpi=135)
fig.savefig(here/'ground128.pdf', metadata={'CreationDate':None})
