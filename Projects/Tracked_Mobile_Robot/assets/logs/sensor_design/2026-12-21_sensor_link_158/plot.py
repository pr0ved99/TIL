"""Draw measured travel gaps separately from output arithmetic on frozen inputs."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties


HERE = Path(__file__).resolve().parent
INK, MUTED, BLUE, TEAL, RED = '#152e42', '#455d70', '#265fac', '#007065', '#b13c18'


def font(size, bold=False):
    weight = 'Bold' if bold else 'Regular'
    return FontProperties(fname=f'/usr/share/fonts/opentype/noto/NotoSansCJK-{weight}.ttc', size=size)


def table(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def plot():
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 5.35))
    fig.subplots_adjust(left=.065, right=.976, bottom=.27, top=.72, wspace=.21)
    fig.text(.043, .914, '좌회전 때 벌어진 차이와 보정 방식 비교', color=INK, fontproperties=font(20, True))
    fig.text(.045, .848, '공중 회전 400 CPS   /   왼쪽 후진 · 오른쪽 전진', color=MUTED, fontproperties=font(11))
    for ax in (a, b):
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, labelsize=9, pad=5, colors=MUTED)
        ax.grid(axis='y', color='#dae4ec')
        ax.set_axisbelow(True)
        ax.set_xlabel('출발 후 시간 (초)', fontproperties=font(10), color=MUTED)
        ax.set_xticks([0, .5, 1, 1.5, 2])
    a.set_title('실측   |   오른쪽이 더 돈 양 (카운트)', loc='left', color=INK, pad=12, fontproperties=font(13, True))
    a.set(xlim=(-.02, 2.45), ylim=(-1, 112))
    a.axhline(100, color=RED, ls='--')
    a.text(1.19, 103, '중단 기준 100', color=RED, fontproperties=font(10))
    for number, time, first, stop, color, dy in [
        (147, 'encoder_ms_from_start', 355, 450, BLUE, -11),
        (148, 'encoder_ms', 345, 2345, TEAL, -13)
    ]:
        events = table(HERE.with_name(f'2026-12-21_sensor_link_{number}') / 'timeline.csv')
        series = {int(r[time]): int(r['right_lead']) for r in events if 0 <= int(r[time]) <= stop}
        a.plot([t / 1000 for t in series], list(series.values()), lw=2.4, color=color)
        a.scatter([first/1000], [series[first]], s=57, c=color, edgecolor='white', zorder=5)
        a.text(.44, series[first]+dy, f'{number}회차 첫 보정  {series[first]}', fontproperties=font(10, True), color=color)
    b.set_title('계산   |   기존 대비 오른쪽 출력 변화 (‰)', loc='left', color=INK, pad=12, fontproperties=font(13, True))
    b.set(xlim=(-.02, 2.4), ylim=(-22, 2))
    b.set_yticks([-20, -16, -12, -8, -4, 0])
    data = [r for r in table(HERE/'replay.csv') if r['source']=='148']
    for key, color in [('combined_R', TEAL), ('integrated_R', RED)]:
        b.plot([int(r['ms'])/1000 for r in data],
               [int(r[key])-int(r['recorded_R']) for r in data], color=color, marker='o', ms=4, lw=2.4)
    b.text(.82, -2.75, '앞선 쪽만 제한  −4‰', color=TEAL, fontproperties=font(10, True))
    b.text(.14, -15.7, '차이를 PI에 계속 반영', color=RED, fontproperties=font(10, True))
    b.text(.14, -18.4, '최대 −20‰', color=RED, fontproperties=font(10, True))
    fig.text(.045, .09, '왼쪽은 첫 PWM 0 보고까지 측정한 값이다. 오른쪽은 148회차의 같은 엔코더 입력으로 두 식을 비교한 결과다.',
             fontproperties=font(10), color=MUTED)
    fig.text(.045, .034, '실제 궤도가 새 출력에서 얼마나 돌지, 누적 차이가 줄어들지는 아직 측정하지 않았다.',
             fontproperties=font(10, True), color=INK)
    fig.savefig(HERE/'pivot.png', dpi=145)
    plt.close(fig)


if __name__ == '__main__':
    plot()
