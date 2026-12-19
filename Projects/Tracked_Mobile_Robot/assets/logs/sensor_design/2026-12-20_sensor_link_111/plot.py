"""Plot the six recorded forward trials. No hardware access."""
import csv
from pathlib import Path
from statistics import mean

import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
INK, GRAY, L, R, GRID = '#132b43', '#486073', '#116a98', '#bc4814', '#dbe4e9'
mpl.rcParams.update({'axes.spines.top': False, 'axes.spines.right': False, 'axes.spines.left': False,
                     'axes.edgecolor': GRID, 'ytick.major.size': 0, 'xtick.major.size': 0,
                     'xtick.color': GRAY, 'ytick.color': GRAY, 'pdf.fonttype': 3})


def font(bold=False):
    face = 'Bold' if bold else 'Regular'
    return FontProperties(fname=f'/usr/share/fonts/opentype/noto/NotoSansCJK-{face}.ttc')


def read(folder, name):
    return list(csv.DictReader((folder/name).read_text().splitlines()))


fig = plt.figure(figsize=(12, 7.6))


def label(x, y, words, size=11, color=INK, bold=False, align='left'):
    fig.text(x, y, words, ha=align, va='center', fontsize=size, fontproperties=font(bold), color=color)


label(.05, .953, 'SENSOR-LINK  110  /  111     ·     2026. 12. 20     ·     공중 전진 5초 × 6회', 10, GRAY, True)
label(.05, .888, '오른쪽을 감속해도 두 궤도 모두 계속 돌았다', 22, INK, True)
label(.05, .831, '왼쪽 목표는 500 CPS로 유지했다. 각 칸은 같은 설정으로 진행한 세 번의 측정 중 한 번이다.', 11, GRAY)
for x, color, title in [(.06, L, '왼쪽 실측'), (.18, R, '오른쪽 실측'), (.32, INK, '최종 목표')]:
    fig.add_artist(Line2D([x, x+.026], [.77, .77], color=color, ls='--' if color == INK else '-',
                          lw=1.3 if color == INK else 2.2, transform=fig.transFigure))
    label(x+.034, .771, title, 10, color, True)
label(.948, .77, '음영은 감속 후 평균을 계산한 구간  ·  약 2.0~4.5초', 10, GRAY, False, 'right')

for row, folder in enumerate([HERE.parent/'2026-12-20_sensor_link_110', HERE]):
    totals = [r for r in read(folder, 'speeds.csv') if r['intervals'] == '25']
    data = read(folder, 'intervals.csv')
    goal = int(totals[0]['goal_R'])
    av_l, av_r = (mean(float(s[k]) for s in totals) for k in ('L_mean', 'R_mean'))
    y = .468 - .338*row
    label(.05, y+.243, f'오른쪽 목표 {goal} CPS', 13, INK, True)
    label(.953, y+.243, f'세 번 평균     왼쪽 {av_l:.1f}     오른쪽 {av_r:.1f} CPS', 11, GRAY, True, 'right')
    for j, record in enumerate(totals):
        name = record['name']
        run = [r for r in data if r['name'] == name]
        ax = fig.add_axes([.080+j*.300, y, .272, .194])
        t = [float(s['elapsed_ms'])/1000 for s in run]
        ax.axvspan(t[22], t[47], color='#eaf1f5', lw=0)
        ax.set_xlim(-.1, 5.32)
        ax.set_ylim(-45, 650)
        ax.set_yticks([0, 200, 400, 600])
        ax.set_xticks(range(6))
        ax.tick_params(labelsize=9, labelleft=(j == 0))
        ax.grid(axis='y', color=GRID, lw=.65)
        for k, value, color in [('L', 500, L), ('R', goal, R)]:
            ax.plot(t, [float(s['cps_'+k]) for s in run], lw=1.5, color=color)
            ax.plot([t[22], t[47]], [value, value], color=INK, lw=1, ls=(0, (3, 3)))
        label(.216+.300*j, y-.048, f"{name}     좌 {float(record['L_mean']):.1f}   /   우 {float(record['R_mean']):.1f} CPS",
              10, INK, True, 'center')
label(.05, .029, '가로축은 첫 엔코더 변화 후 시간(초), 세로축은 약 0.1초마다 측정한 속도(CPS)다.   출발 듀티 9%  ·  상한 10%  ·  지면 주행 미검증', 9.5, GRAY)
fig.savefig(HERE/'speed111.png', dpi=160)
fig.savefig(HERE/'speed111.pdf', metadata={'CreationDate': None, 'ModDate': None})
