"""Compare saved, single-track restarts. Reads only local files, no robot access."""
import csv
import gzip
import json
from pathlib import Path
from statistics import median

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties

HERE = Path(__file__).resolve().parent
RAW = HERE.parent / '2026-12-16_sensor_link_54' / 'board'
WINDOWS = HERE.parent / '2026-12-16_sensor_link_65' / 'windows.csv'
LEVELS = range(61, 100)
CASES = [('06', 'left', 1), ('09', 'left', -1), ('07', 'right', 1), ('11', 'right', -1)]


def read_case(number, side, sign):
    name = 'bench' + number
    frames = {}
    with gzip.open(RAW / (name + '.jsonl.gz'), 'rt') as source:
        for line in source:
            report = json.loads(line)[2]
            if 'tel_count' in report:
                frames.setdefault(report['tel_count'], report)
    out = {}
    with WINDOWS.open() as source:
        for step in csv.DictReader(source):
            level = int(step['duty_pm']) * sign
            if step['run'] != '54/board/' + name or level not in LEVELS:
                continue
            assert step['side'] == side and step['rest'] == '1' and level not in out
            first = int(step['first_tel'])
            assert int(step['last_tel']) == first + 9
            points = [frames[first + i] for i in range(10)]
            for i, point in enumerate(points):
                assert point['encoder_valid'] and point[side + '_pwm'] == sign * level
                assert point['encoder_t_ms'] - points[0]['encoder_t_ms'] == i * 100
                assert point[('right' if side == 'left' else 'left') + '_pwm'] == 0
            counts = [int(p[side + '_count']) for p in points]
            early = sign * (counts[3] - counts[0])
            late = sign * (counts[9] - counts[4])
            assert late * 2 == float(step['rate'])
            out[level] = [name, side, sign * level, first, points[0]['encoder_t_ms'],
                          early, round(early / .3, 1), late, late * 2]
    assert sorted(out) == list(LEVELS)
    return out


def draw(data):
    font = FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    fig, axes = plt.subplots(2, 2, figsize=(11, 5.5), sharex=True, sharey=True)
    fig.subplots_adjust(left=.08, right=.979, top=.88, bottom=.115, wspace=.085, hspace=.39)
    for ix, (side, label) in enumerate([('left', '왼쪽'), ('right', '오른쪽')]):
        for iy, (field, time) in enumerate([(6, '초기 300 ms'), (8, '후반 500 ms')]):
            ax = axes[iy, ix]
            ax.set_title(label + '  /  ' + time, fontproperties=font, loc='left', size=13,
                         color='#18344a', pad=7)
            ax.set(xlim=(6, 10), ylim=(0, 720), xticks=[6.1, 7, 8, 9, 9.9],
                   yticks=[0, 200, 400, 600])
            ax.axvspan(8.957, 9.043, color='#dee5ed')
            ax.grid(axis='y', color='#dce5ed', linewidth=.7)
            for sign, color, marker, title in [(1, '#006a88', 'o', '전진'), (-1, '#c94c20', 's', '후진')]:
                ax.plot([x/10 for x in LEVELS], [data[side, sign][x][field] for x in LEVELS],
                        color=color, marker=marker, markersize=3.4, linewidth=1.35, label=title)
            ax.spines[:].set_visible(False)
            ax.tick_params(length=0, colors='#385267', pad=5)
            if not ix:
                ax.set_ylabel('CPS', color='#385267')
            if iy:
                ax.set_xlabel('PWM 듀티 (%)', fontproperties=font, color='#385267')
    handles, names = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, names, loc='upper right', frameon=False, prop=font, ncol=2,
               bbox_to_anchor=(.983, 1))
    fig.savefig(HERE / 'direction.png', dpi=180, facecolor='white')
    plt.close(fig)


if __name__ == '__main__':
    data = {(s, d): read_case(n, s, d) for n, s, d in CASES}
    with (HERE / 'direction.csv').open('w', newline='') as out:
        w = csv.writer(out, lineterminator='\n')
        w.writerow(['run', 'side', 'signed_duty_pm', 'first_tel', 'first_encoder_ms',
                    'first_300_counts', 'first_300_cps', 'last_500_counts', 'last_500_cps'])
        for values in data.values():
            w.writerows(values[k] for k in LEVELS)
    for side in ('left', 'right'):
        fwd, rev = data[side, 1], data[side, -1]
        for column, seconds in [(5, .3), (7, .5)]:
            diff = [fwd[k][column] - rev[k][column] for k in LEVELS]
            print(side, seconds, 'median F-B (CPS)', round(median(diff)/seconds, 1),
                  'F faster/equal/B faster', [sum((x > 0) - (x < 0) == j for x in diff)
                                                for j in (1, 0, -1)])
    draw(data)
