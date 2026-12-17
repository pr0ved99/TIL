"""Render a one-page Korean report using the raw timer increments and user observations."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.ticker import StrMethodFormatter

here = Path(__file__).resolve().parent
def records(name):
    with (here/name).open() as f:
        return list(csv.DictReader(f))

fig = plt.figure(figsize=(12, 7.6), facecolor='white')
navy, muted, blue, rust, teal = '#142E47', '#405669', '#145CB9', '#B34518', '#06675B'
def font(size, bold=False):
    wt = 'Bold' if bold else 'Regular'
    return FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-'+wt+'.ttc',size=size)

def note(x, y, text, size, color=navy, bold=False):
    fig.text(x, y, text, color=color, va='center',fontproperties=font(size,bold))

run = records('observed_runs.csv')[-1]
assert run['first_seq']=='2741' and run['last_seq']=='2783'
rows = [r for r in records('intervals.csv') if 2741<=int(r['seq'])<=2783]
assert len(rows)==43 and all(int(r['dt_ms'])==100 for r in rows)
left, right = (float(run[k+'_2s_'+side]) for k,side in [('center','left'),('center','right')])
note(.055,.947,'SENSOR-LINK 94     /     2026.12.17     /     22시 50분 예비 기록',11,teal,True)
note(.055,.876,'양쪽이 함께 전진할 때의 속도와 배터리 전류',23,navy,True)
note(.055,.805,'전진 예비 기록의 가운데 2초 평균',12,muted)
note(.363,.805,f'왼쪽  {left:,.0f} CPS',14,blue,True)
note(.586,.805,f'오른쪽  {right:,.1f} CPS',14,rust,True)
note(.824,.805,f'차이  {left-right:,.1f}',13,navy,True)
ax=fig.add_axes([.116,.415,.823,.312])
ax.axvspan(1.2,3.2,color='#E2F4EE')
for side,color,style in [('left',blue,'-'),('right',rust,'--')]:
    y = [float(r[side+'_cps']) for r in rows]
    ax.stairs(y,[j/10 for j in range(44)],baseline=None,color=color,lw=2.25,linestyle=style)
ax.text(2.2,4840,'평균을 구한 2초',color=teal,ha='center',fontproperties=font(12,True))
ax.set(ylim=(0,10400),xlim=(0,4.3),xticks=[0,1,2,3,4,4.3],yticks=[0,2500,5000,7500,10000])
ax.set_ylabel('CPS',fontproperties=font(10),color=muted)
ax.yaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}'))
ax.tick_params(colors=muted,labelsize=10,length=0,pad=7)
ax.spines[:].set_visible(False)
ax.set_axisbelow(True)
ax.grid(axis='y',color='#CCD8E1',lw=.6)
note(.114,.349,'엔코더 변화 구간의 경과 시간(초)   ·   0.1초별 STM32 카운트 차분   ·   좌우가 동시에 9,230 / 8,740 CPS를 기록한 구간은 1회',10,muted)
note(.055,.275,'LiPo 배터리 +선에서 읽은 전류',15,navy,True)
for x,caption,value in [(.055,'기본 상태','0.33 A'),(.278,'양쪽 출발 시 표시','3 A 미만'),(.505,'양쪽 회전 유지','0.93 A'),(.741,'기본 대비 증가분','+0.60 A')]:
    note(x,.212,caption,11,muted)
    note(x,.162,value,17,teal,True)
note(.055,.091,'전류는 사용자가 계기에서 읽은 값이다. 엔코더와 시각을 맞춘 전류 기록은 없으며 짧은 기동 피크는 미확인이다.',10,muted)
note(.055,.052,'이 기록은 공중 전진에서 관측한 속도다. 실제 인가 듀티, 지상 최고 속도, 연속 허용 전류는 확인하지 않았다.',10,muted)
fig.savefig(here/'forward94.png',dpi=170)
fig.savefig(here/'forward94.pdf',metadata={'CreationDate':None})
