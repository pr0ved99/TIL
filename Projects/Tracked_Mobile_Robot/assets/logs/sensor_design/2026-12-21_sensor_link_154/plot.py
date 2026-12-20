"""Display the two observed series without fitting a duty-to-speed curve."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

HERE = Path(__file__).resolve().parent
INK, GRAY, OLD, NEW = '#122e44', '#4a6471', '#aa541b', '#006985'


def font(n, bold=False):
    style = 'Bold' if bold else 'Regular'
    return FontProperties(fname=f'/usr/share/fonts/opentype/noto/NotoSansCJK-{style}.ttc', size=n)


with (HERE/'comparison.csv').open() as stream:
    rows = list(csv.DictReader(stream))
fig, axes = plt.subplots(1, 2, figsize=(11.5, 5.3), dpi=135)
fig.subplots_adjust(left=.065, right=.97, top=.705, bottom=.205, wspace=.19)
fig.text(.045,.90,'오른쪽 후진  ·  10%에서 두 회차의 출발 속력 차이가 가장 컸다',
         color=INK, fontproperties=font(18,True))
fig.text(.047,.815,'153회차   10 → 11 → 12 → 9%',color=OLD,fontproperties=font(11,True))
fig.text(.38,.815,'154회차   9 → 10 → 11 → 12%',color=NEW,fontproperties=font(11,True))
for ax, key, title in zip(axes, ('initial_cps', 'mean_after_1s'),
                          ('첫 구동 표본부터 300 ms 평균', '구동 시작 후 1~5초 평균')):
    ax.set_title(title+' (CPS)',loc='left',color=INK,fontproperties=font(11,True),pad=13)
    ax.spines[:].set_visible(False)
    ax.grid(axis='y',color='#deeaed')
    ax.set_axisbelow(True)
    ax.tick_params(length=0,pad=6,colors=GRAY)
    for dx, prefix, color in [(-.19, 'previous_', OLD),(.19, '', NEW)]:
        x = [i+dx for i in range(4)]
        y = [float(r[prefix+key]) for r in rows]
        ax.bar(x, y, width=.345, color=color)
        for i, value in zip(x, y):
            ax.text(i,value+15,f'{value:.0f}',ha='center',color=color,weight='bold',size=10)
    ax.set(ylim=(0,820),yticks=range(0,801,200),xticks=range(4),xticklabels=['9%','10%','11%','12%'])
fig.text(.047,.065,'공중 고정  /  오른쪽만  /  설정마다 5초 한 번  /  속력은 반올림했다. 두 회차의 차이만으로 시험 순서의 영향을 확정할 수 없다.',
         color=GRAY,fontproperties=font(10))
fig.savefig(HERE/'compare.png')
