"""Plot observed speed magnitudes, leaving missing and duplicate trials explicit."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Patch

HERE = Path(__file__).resolve().parent
INK, GRAY, TEAL, BLUE, EXTRA = '#132E41', '#4D6775', '#007974', '#315FAD', '#AC4C12'


def font(size, bold=False):
    style = 'Bold' if bold else 'Regular'
    return FontProperties(fname=f'/usr/share/fonts/opentype/noto/NotoSansCJK-{style}.ttc', size=size)


with (HERE / 'summary.csv').open() as stream:
    rows = list(csv.DictReader(stream))
fig, axes = plt.subplots(1, 2, figsize=(12, 5.9), dpi=150)
fig.subplots_adjust(left=.065, right=.97, top=.718, bottom=.226, wspace=.18)
fig.text(.046,.895, '같은 듀티에서 왼쪽과 오른쪽 궤도는 얼마나 빨리 돌았을까?',
         fontproperties=font(18,True), color=INK)
fig.text(.047,.822, '공중 단독 구동   /   PI 꺼짐   /   구동 시작 후 1~5초의 평균 속력 (CPS)',
         fontproperties=font(11),color=GRAY)
fig.legend(handles=[Patch(color=TEAL,label='왼쪽'), Patch(color=BLUE,label='오른쪽')],
           loc='upper right',bbox_to_anchor=(.971,.866),ncol=2,frameon=False,
           prop=font(11,True), labelcolor=INK,handlelength=1)
for ax, direction, title in zip(axes,'FR', ('전진','후진')):
    ax.set_title(title,loc='left',pad=10,color=INK,fontproperties=font(12,True))
    ax.spines[:].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis='y',color='#DCE7EC')
    ax.set_ylim(0,840)
    ax.set_xlim(-.55,3.55)
    ax.set_xticks(range(4), ['9%','10%','11%','12%'])
    ax.set_yticks(range(0,801,200))
    ax.tick_params(length=0,pad=7,colors=GRAY)
    for row in rows:
        if row['code'][1]!=direction:
            continue
        left = row['code'][0]=='L'
        color = TEAL if left else BLUE
        x = int(row['pm'])/10-9 + (-.195 if left else .195)
        y = float(row['mean_after_1s'])
        if row['group']=='extra':
            ax.plot(x,y,marker='D',color=EXTRA,markeredgecolor='white',ms=8)
            ax.annotate('24번  522.75', (x,y), xytext=(x-.74,y+154),ha='center',
                        arrowprops=dict(arrowstyle='-',color=EXTRA),color=EXTRA,
                        fontproperties=font(9,True))
            continue
        ref = row['group']=='reference'
        ax.bar(x,y,.344,color='white' if ref else color, edgecolor=color,hatch='///' if ref else None)
        ax.text(x,y+(44 if not left and direction=='F' and int(row['pm'])>=110 else 14), f'{y:g}'+('*' if ref else ''), ha='center',
                color=color, fontproperties=font(8.8,True))
fig.text(.046,.105,'* 왼쪽 전진 9%는 152회차 30초 기록의 앞부분에서 구한 참고값이다. 이번 5초 파일은 없다.',
         color=GRAY,fontproperties=font(10))
fig.text(.046,.05,'왼쪽 전진 11%는 32번을 사용했다. 주황색 점은 오른쪽 시험 도중 왼쪽을 선택한 24번의 별도 측정값이다.',
         color=GRAY,fontproperties=font(10))
fig.savefig(HERE/'speed.png')
