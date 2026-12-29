"""Show optical motion and the independent STM stop samples on separate axes."""
import json
from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

here = Path(__file__).resolve().parent
info = json.loads((here/'measurements.json').read_text())
v = info['video']['board']
m = np.genfromtxt(here/'motion.csv', delimiter=',', names=True)
t = np.genfromtxt(here/'telemetry.csv', delimiter=',', names=True, dtype=None, encoding='utf8')
ink, grey, red, blue, teal = '#122e49', '#476179', '#b8411d', '#3158bd', '#007668'
mpl.rcParams.update({'font.family':'Noto Sans CJK JP', 'font.size':11, 'text.color':ink,
    'axes.labelcolor':grey, 'xtick.color':grey, 'ytick.color':grey, 'axes.unicode_minus':False,
    'axes.spines.top':False, 'axes.spines.right':False, 'axes.spines.left':False,
    'axes.edgecolor':'#c6d4de'})
fig = plt.figure(figsize=(12.5,6.4), facecolor='white')
fig.text(.055,.932,'TRK183    /    카펫 직진     •     좌우 PWM 9%     •     2초',color=teal,weight='bold')
fig.text(.055,.838, '표시등이 꺼진 첫 장면부터 약 0.93 mm 더 전진했다',fontsize=21, weight='bold')
a = fig.add_axes([.085,.24,.48,.46])
b = fig.add_axes([.66,.24,.285,.46])
for ax in a,b:
    ax.grid(axis='y', color='#dfe8ed')
    ax.tick_params(length=0,pad=7)
    ax.set_axisbelow(True)
a.set_title('영상에서 본 전진량  (mm)', loc='left', weight='bold',pad=17)
a.axvspan(191,192,color='#ffe7d8')
a.axhline(v['final_mm'],color=teal,ls='--',lw=1.3)
a.plot(m['frame'],m['board_mm'],'o-',color=ink,lw=2.2,ms=5)
a.set(xlim=(189.8,201.3),ylim=(40.4,43.95),xticks=[190,191,192,194,196,198,200],xlabel='영상 프레임 번호   ·   한 장당 33.3 ms')
a.scatter([191,192,194], m['board_mm'][[91,92,94]],s=48,c=[red,red,teal],zorder=5)
for i,dx,dy,label,color in [(191,12,-16,'마지막 점등',red),(192,-46,29,'첫 소등',red),(194,9,10,'최대 43.30',teal)]:
    a.annotate(label,(i,m['board_mm'][i-100]),xytext=(dx,dy),textcoords='offset points',color=color,weight='bold')
a.text(201.1,42.87,'최종 42.71',ha='right',color=teal)
b.set_title('STM32가 보고한 속도  (CPS)',loc='left',weight='bold',pad=17)
win=t['relative_off_ms']>0
for axis,label,c,style in [('left','왼쪽',blue,'o-'),('right','오른쪽',red,'x--')]:
    b.plot(t['relative_off_ms'][win],t[axis+'_cps'][win],style,label=label,lw=2,ms=7,color=c)
b.set(xlim=(20,380),ylim=(-20,390),xticks=t['relative_off_ms'][win],yticks=[0,100,200,300],xlabel='출력 종료 후 경과 시간  (ms)')
b.legend(ncol=1,frameon=False,loc='upper right')
b.annotate('0 CPS 두 번', (299,0), xytext=(-36,22), textcoords='offset points',color=teal,weight='bold')
fig.text(.055,.074,'마지막 점등 프레임을 기준으로 하면 최대 전진점까지 1.92 mm다. 영상과 STM32 시계 사이의 지연은 측정하지 않았다.',color=grey)
fig.savefig(here/'straight.png',dpi=125)
