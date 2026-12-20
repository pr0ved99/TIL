"""Plot the 100 ms speed intervals after the first correction for each air run."""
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


label(.055, .949, 'TRACKED MOBILE ROBOT     /     SENSOR-LINK 134     /     2026.12.20', 10, grey, True)
label(.055, .89, '공중 전진 5초에서 양쪽 속도가 400 CPS에 얼마나 가까워졌나', 20, heavy=True)
label(.055, .841, '세 번 모두 47회 보정 후 정지 확인     ·     출발 9%     ·     최대 10%     ·     한쪽당 2,100카운트 한도', 11, grey)
label(.055, .782, '왼쪽 CPS', 11, left, True)
label(.155, .782, '오른쪽 CPS', 11, right, True)
label(.29, .782, '점선은 목표 400 CPS', 10, grey)
label(.57, .782, '음영은 첫 보정 후 1.6초, 흰 구간은 이후 3초', 10, grey)
for i, run in enumerate(data['runs']):
    s = run['session']
    block = [r for r in rows if int(r['session']) == s]
    t = [(int(r['ms'])-int(block[0]['ms']))/1000 for r in block]
    y = .6-i*.193
    ax = fig.add_axes([.1, y, .63, .145])
    ax.set(xlim=(0, 4.6), ylim=(250, 510), yticks=[300, 400, 500], xticks=[0, .8, 1.6, 2.4, 3.2, 4, 4.6])
    ax.axvspan(0, 1.6, color='#e8f1f6')
    ax.grid(axis='y', color='#d6e0e6', lw=.6)
    ax.axhline(400, color=ink, ls='--', lw=1.05)
    for col, color in [('cps_L', left), ('cps_R', right)]:
        ax.stairs([int(r[col]) for r in block[1:]], t, baseline=None, color=color, lw=1.55)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, colors=grey, labelsize=9, labelbottom=i==2)
    label(.027, y+.063, f'{s}회', 11, ink, True)
    label(.765, y+.104, '평균 속도   왼쪽 / 오른쪽', 10, grey)
    for key, off, name in [('early', .060, '앞'), ('late', .016, '뒤')]:
        a, b = run[key]['mean_cps']
        label(.765, y+off, f'{name}   {a:.1f}  /  {b:.1f}', 12, ink, True)
label(.1, .158, '첫 보정부터 경과한 시간 (초)', 10, grey)
for key, x, title in [('early', .055, '첫 1.6초'), ('late', .375, '이후 3초'), ('full', .69, '보정 후 전체 4.6초')]:
    a, b = data['windows'][key]['mean_cps']
    label(x, .098, title+' 평균 (좌 / 우 CPS)', 10, grey)
    label(x, .048, f'{a:.1f}  /  {b:.1f}', 17, ink, True)
for ext in ('png', 'pdf'):
    fig.savefig(root/f'air134.{ext}', dpi=155)
