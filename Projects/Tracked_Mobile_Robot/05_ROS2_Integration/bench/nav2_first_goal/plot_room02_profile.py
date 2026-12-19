"""Draw the five-second reference and nominal selections. No measured speeds."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

from room02_profile import read


def draw(folder):
    fonts = Path('/usr/share/fonts/opentype/noto')
    body = FontProperties(fname=fonts/'NotoSansCJK-Regular.ttc')
    strong = FontProperties(fname=fonts/'NotoSansCJK-Bold.ttc')
    ink, muted, grey = '#142d43', '#48647b', '#dbe5ed'
    colors = {'L': '#1362ab', 'R': '#ba4d16'}
    rows = read(folder/'schedule.csv')
    ticks = read(folder/'synthetic.csv')
    fig = plt.figure(figsize=(11.7, 7.4), facecolor='white')
    def note(x, y, value, size, color=ink, bold=False, **kw):
        fig.text(x, y, value, color=color, fontproperties=strong if bold else body,
                 fontsize=size, **kw)

    note(.071, .942, 'ROOM-02   /   SENSOR-LINK 113      ·      공중 전진 시험 설계', 10, muted, True)
    note(.07, .88, '5초 동안 PI가 읽을 좌우 목표 속도', 21, bold=True)
    note(.071, .837, '선은 시간표의 목표, 점은 0.3초부터 0.1초마다 PI가 선택하는 목표다. 실측 속도는 포함하지 않았다.', 11)
    note(.795, .89, '●  왼쪽', 11, colors['L'], True)
    note(.88, .89, '■  오른쪽', 11, colors['R'], True)
    def panel(rect, xmin, xmax, ymin, ymax, xt, yt, sides):
        ax = fig.add_axes(rect)
        ax.set(xlim=(xmin, xmax), ylim=(ymin, ymax), xticks=xt, yticks=yt)
        ax.grid(axis='y', color=grey, lw=.75)
        ax.spines[['top', 'left', 'right']].set_visible(False)
        ax.spines['bottom'].set_color(grey)
        ax.tick_params(length=0, pad=6, labelsize=9, colors=muted)
        for side in sides:
            x = [int(q['ms'])/1000 for q in rows]+[5]
            y = [int(q['goal_'+side]) for q in rows]
            ax.step(x, y+[y[-1]], where='post', color=colors[side], lw=1.9)
            ax.scatter([int(q['ms'])/1000 for q in ticks], [int(q['goal_'+side]) for q in ticks],
                       c=colors[side], ec='white', linewidth=.85, s=27 if xmin == 0 else 54,
                       zorder=4, marker='o' if side == 'L' else 's')
        return ax

    all5 = panel([.082, .505, .87, .284], 0, 5, 200, 552, [0, 1, 2, 2.597, 3, 4, 5],
                 [230, 300, 383, 450, 500], 'LR')
    all5.set_xticklabels(['0', '1', '2', '2.597', '3', '4', '5 s'])
    all5.set_ylabel('CPS', fontsize=10, color=muted)
    all5.axvspan(0, 2.597, fc='#f2f6f9', zorder=-2)
    all5.axvline(2.597, color=muted, lw=1, ls='--')
    all5.axvline(5, color=ink, lw=2)
    all5.text(.07, 522, '준비 구간    왼쪽 500 → 383', fontproperties=strong, fontsize=10, color=muted)
    all5.text(2.67, 522, '저장한 명령 143~172번    2.403초', fontproperties=strong, fontsize=10, color=muted)
    all5.text(4.96, 522, '종료', fontproperties=strong, fontsize=10, ha='right', color=ink)
    all5.text(.13, 250, '0초는 첫 PWM 출력 시각\n출발은 양쪽 9%, 회전 확인 후 PI 시작',
              fontproperties=body, fontsize=10, color=muted)
    note(.081, .415, '①  더 빠른 쪽이 오른쪽에서 왼쪽으로 바뀌는 순간', 12, bold=True)
    note(.562, .415, '②  오른쪽 230 CPS가 80 ms 동안만 유지되는 순간', 12, bold=True)
    left = panel([.082, .19, .391, .19], 2.58, 3.02, 365, 530, [2.6, 2.7, 2.8, 2.9, 3.0],
                 [381, 434, 463, 500], 'LR')
    right = panel([.562, .19, .39, .19], 4.56, 5, 220, 300, [4.6, 4.7, 4.8, 4.9, 5],
                  [230, 249, 270, 289], 'R')
    left.axvspan(2.838, 2.9, fc='#dfedf6', zorder=-1)
    right.axvspan(4.691, 4.771, fc='#fde9da', zorder=-1)
    for ax in (left, right):
        ax.set_ylabel('CPS', fontsize=9, color=muted)
    note(.082, .115, '2.838초에 바뀐 목표를 2.900초에 선택한다.', 10, muted)
    note(.562, .115, '4.700초에 선택하고, 4.800초에 직전 구간의 속도를 읽는다.', 10, muted)
    note(.082, .048, '시간 단위는 초. 100 ms 주기의 계산 예시에서 원본 30개 중 24개를 선택한다. 5초가 되면 남은 명령과 관계없이 출력을 끈다.', 10, ink)
    fig.savefig(folder/'profile.pdf', metadata={'CreationDate': None, 'Title': 'ROOM-02 | 113'})
    fig.savefig(folder/'profile.png', dpi=140)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    draw(parser.parse_args().folder)
