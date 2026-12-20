"""Create the comparison from saved states and deduplicated CPS reports."""
import csv
import json
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

HERE = Path(__file__).resolve().parent
ink, gray = '#142E46', '#485F72'
palette = {'LF': '#16619E', 'LR': '#AC5513', 'RF': '#007D71', 'RR': '#B23240'}
labels = {'LF': '왼쪽 전진', 'LR': '왼쪽 후진', 'RF': '오른쪽 전진', 'RR': '오른쪽 후진'}


def font(size=10, bold=False):
    variant = 'Bold' if bold else 'Regular'
    return FontProperties(fname=f'/usr/share/fonts/opentype/noto/NotoSansCJK-{variant}.ttc', size=size)


with (HERE/'samples.csv').open() as stream:
    samples = list(csv.DictReader(stream))
with (HERE/'summary.csv').open() as stream:
    runs = {x['track']+x['direction']: x for x in csv.DictReader(stream)}
fig, (a, b) = plt.subplots(1, 2, figsize=(12, 5.6), dpi=140, gridspec_kw={'width_ratios':[1.75,1]})
fig.subplots_adjust(left=.065, right=.96, top=.71, bottom=.225, wspace=.24)
fig.text(.042,.9,'같은 9% 출력에서 궤도별 속력은 어떻게 달라졌나',color=ink,fontproperties=font(19,True))
fig.text(.044,.83,'SENSOR-LINK 152   /   공중 고정   /   한쪽씩 단독 구동   /   PI 보정 꺼짐',color=gray,fontproperties=font(11))
for ax, title in [(a,'30초를 완료한 세 조건  ·  1초 단위 평균 속력 (CPS)'),
                  (b,'오른쪽 후진  ·  출발점 기준 이동량 (카운트)')]:
    ax.set_title(title, loc='left', fontproperties=font(11,True),color=ink,pad=14)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=6, colors=gray)
    ax.grid(axis='y',color='#DFE7EC')
    ax.set_axisbelow(True)
for key in ('RF', 'LF', 'LR'):
    assert runs[key]['result']=='PASS'
    r = [x for x in samples if x['run']==key]
    y = [mean(abs(int(x['cps_'+key[0]])) for x in r if int(x['ms'])//1000==i) for i in range(30)]
    a.plot([i+.5 for i in range(30)],y,color=palette[key],linewidth=2.4,label=labels[key])
a.set(xlim=(0,30), ylim=(0,550), xticks=range(0,31,5), yticks=range(0,501,100))
a.set_xlabel('구동 시간 (초)',fontproperties=font(),color=gray)
a.legend(loc='lower right',frameon=False,prop=font(10),ncol=3,handlelength=1.5)
assert runs['RR']['result']=='ABORTED'
data = json.loads((HERE/runs['RR']['source']).read_text())
states = [x for _, x in data['states'] if x.get('index')==1]
start = int(runs['RR']['start_stm_ms'])
base = int(next(x['counts'][1] for _, x in data['states'] if x.get('sel')))
points = {x['tick']-start:base-int(x['counts'][1]) for x in states if x['tick']>=start}
b.plot([0,*points],[0,*points.values()],color=palette['RR'],marker='o',lw=2.4,ms=5)
off = int(runs['RR']['first_zero_report_ms'])
b.axvline(off,linestyle='--',lw=1.3,color=gray)
b.text(off+12,6,f'{off} ms\n첫 출력 0 보고',color=ink,fontproperties=font(9.5))
b.set(xlim=(-10,700), ylim=(0,36), xticks=range(0,701,100),yticks=range(0,31,10))
b.set_xlabel('구동 시작 후 시간 (ms)',fontproperties=font(),color=gray)
fig.text(.043,.052,'왼쪽 그래프는 방향과 관계없이 속력의 크기를 표시했다. 오른쪽 그래프는 후진 방향을 양수로 표시했다.',
         color=gray,fontproperties=font(10))
fig.savefig(HERE/'speed.png')
