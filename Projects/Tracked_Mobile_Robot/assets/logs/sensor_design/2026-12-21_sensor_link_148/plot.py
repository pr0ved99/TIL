"""Plot the two air pivot captures using only the archived encoder tables."""
from pathlib import Path
import csv

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

HERE = Path(__file__).resolve().parent
BLUE, GOLD, INK, GRAY, RED = '#00668c', '#b75b12', '#182f44', '#526779', '#b2363d'
FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-'

def font(size, bold=False):
    return FontProperties(fname=FONT + ('Bold' if bold else 'Regular') + '.ttc', size=size)

def points(path, key):
    with path.open() as f:
        return [(int(row[key])/1000, int(row['right_lead'])) for row in csv.DictReader(f)
                if int(row[key]) >= 0]

old = points(HERE.with_name('2026-12-21_sensor_link_147')/'timeline.csv','encoder_ms_from_start')
new = points(HERE/'timeline.csv','encoder_ms')
fig, ax = plt.subplots(figsize=(10.2,5.3), dpi=150)
fig.subplots_adjust(left=.08,right=.96,bottom=.225,top=.765)
fig.text(.057,.895,'오른쪽 궤도가 얼마나 앞섰나',color=INK,fontproperties=font(20,True))
fig.text(.059,.822,'공중 좌회전 A    /    왼쪽 후진 · 오른쪽 전진    /    각 400 CPS 목표    /    출발 출력 9%',color=GRAY,fontproperties=font(11))
ax.set(xlim=(-.02,2.72),ylim=(0,125),xticks=[0,.5,1,1.5,2,2.5],yticks=[0,25,50,75,100])
ax.spines[:].set_visible(False)
ax.tick_params(axis='both',colors=GRAY,length=0,pad=6,labelsize=10)
ax.grid(axis='y',color='#e2e9ee',lw=.8)
ax.axhline(100,linestyle='--',color=RED,lw=1.3)
for series,color in [(old,GOLD),(new,BLUE)]:
    ax.plot(*zip(*series),color=color,lw=2.1,marker='o',ms=3.1)
for x,y,col in [(.355,90,GOLD),(.345,51,BLUE),(2.345,101,BLUE)]:
    ax.plot(x,y,'o',ms=8,color=col,mec='white',mew=1.4)
for x,y,label,col in [(.02,113,'147회차  ·  첫 보정 때 90',GOLD),
                      (.73,106,'중단 기준 100카운트',RED),
                      (1.98,113,'148회차  ·  출력 0일 때 101',BLUE),
                      (.42,36,'148회차  ·  첫 보정 때 51',BLUE)]:
    ax.text(x,y,label,color=col,fontproperties=font(10.7,True))
ax.annotate('',xy=(.345,50),xytext=(.42,40),arrowprops=dict(arrowstyle='-',color=BLUE))
ax.annotate('',xy=(.355,91),xytext=(.26,111),arrowprops=dict(arrowstyle='-',color=GOLD))
ax.annotate('',xy=(2.345,102),xytext=(2.28,111),arrowprops=dict(arrowstyle='-',color=BLUE))
fig.text(.08,.099,'세로축   오른쪽 진행량 − 왼쪽 진행량 (카운트)',fontproperties=font(10.4,True),color=INK)
fig.text(.96,.099,'가로축   출발 후 경과 시간 (초)',ha='right',fontproperties=font(10.4),color=GRAY)
fig.text(.08,.039,'점은 엔코더 보고값이다. 점 사이의 선은 추세를 보여 주며 정확한 출력 차단 시각은 표시하지 않았다.',fontproperties=font(9.5),color=GRAY)
fig.savefig(HERE/'lead.png')
