"""Plot the 100 ms speed intervals after the first correction for each ground run."""
import csv
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties

root = Path(__file__).resolve().parent
data = json.loads((root/'summary.json').read_text())
rows = list(csv.DictReader((root/'corrections.csv').open()))
font = Path('/usr/share/fonts/opentype/noto')
regular, bold = [FontProperties(fname=font/f'NotoSansCJK-{s}.ttc') for s in ('Regular', 'Bold')]
ink, grey, left, right = '#123349', '#416076', '#0067A4', '#C34B16'
fig = plt.figure(figsize=(11.7, 8.3), facecolor='white')


def label(x, y, value, size=10, color=ink, heavy=False):
    fig.text(x, y, value, color=color, fontsize=size, fontproperties=bold if heavy else regular)


label(.055, .953, 'TRACKED MOBILE ROBOT     /     SENSOR-LINK 135     /     2026.12.20', 10, grey, True)
label(.055, .892, '목표 400 CPS에서 카펫의 좌우 속도 차이가 더 컸다', 21, heavy=True)
label(.055, .846, '5초 전진     ·     보정 47회씩     ·     첫 보정부터 경과한 시간 (초)     ·     점선은 목표 400 CPS', 11, grey)
label(.76, .846, '왼쪽 CPS', 11, left, True)
label(.854, .846, '오른쪽 CPS', 11, right, True)
for col, (surface, title) in enumerate([('marble','대리석'), ('carpet','카펫')]):
    info = data['summary'][surface]
    mean = info['pass_only']
    x = .085 + .47*col
    label(x, .778, f"{title}    완료 {info['pass_count']} / 3건", 14, ink, True)
    l, r = mean['mean_cps']
    label(x, .742, f"평균 좌 {l:.1f} · 우 {r:.1f}    |    좌우 차이 {mean['mean_abs_gap_cps']:.1f} CPS", 10, grey)
    for i, run in enumerate(row for row in data['runs'] if row['surface'] == surface):
        s = run['session']
        block = [r for r in rows if int(r['session']) == s]
        t = [(int(r['ms'])-int(block[0]['ms']))/1000 for r in block]
        y = .565-i*.19
        ax = fig.add_axes([x, y, .395, .121])
        ax.set(xlim=(0,4.6), ylim=(240,510), xticks=[0,1,2,3,4,4.6], yticks=[300,400,500])
        ax.grid(axis='y', color='#d5e1e8', lw=.6)
        ax.axhline(400, color=ink, ls='--', lw=1)
        for key, color in [('cps_L', left), ('cps_R', right)]:
            ax.stairs([int(r[key]) for r in block[1:]], t, baseline=None, color=color, lw=1.45)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, colors=grey, labelsize=9, labelbottom=i==2)
        state = '완료' if run['result']=='PASS' else '출력 0 보고 후 중단'
        label(x, y+.133, f"{i+1}회    {state}", 10, ink if state=='완료' else '#9D3F13', True)
        label(x+.235, y+.133, f"좌우 차이 {run['mean_abs_gap_cps']:.1f} CPS", 9, grey)
label(.055, .089, '상단 평균은 완료한 구동만 집계했다. 좌우 차이는 같은 시점의 두 속도 차이를 절댓값으로 바꿔 평균했다.', 10, grey)
label(.055, .047, '대리석 3회차는 보정 47회를 모두 기록했고 출력과 속도 0을 보고한 뒤 W 키 해제로 분류됐다.', 10, ink, True)
for ext in ('png','pdf'):
    fig.savefig(root/f'ground135.{ext}', dpi=155)
