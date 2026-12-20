"""One-page report for the single SENSOR-LINK-116 run. Offline only."""
import csv
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

HERE = Path(__file__).resolve().parent
fonts = Path('/usr/share/fonts/opentype/noto')
regular,bold=[FontProperties(fname=fonts/f'NotoSansCJK-{s}.ttc') for s in ('Regular','Bold')]
ink,muted,grid,blue,orange='#102e42','#49647b','#d9e3ea','#1067ac','#c34c13'
with (HERE/'response.csv').open() as f:
    rows=list(csv.DictReader(f))
stats=json.loads((HERE/'summary.json').read_text())
fig=plt.figure(figsize=(11.7,8.27),facecolor='white')
def note(x,y,msg,size=10,col=ink,heavy=False,**kw):
    fig.text(x,y,msg,fontsize=size,fontproperties=bold if heavy else regular,color=col,**kw)

note(.068,.943,'ROOM-02    /    SENSOR-LINK 116       ·       2026.12.20       ·       공중 전진 5초,  1회',10,muted,True)
note(.067,.886,'목표를 바꾼 뒤 첫 100 ms 구간에서 왼쪽이 더 빨라졌다',20,ink,True)
note(.068,.839,'2.840초에 좌우 목표를 500 / 463 CPS로 바꿨다. 다음 두 구간에서 측정한 속도는 각각 530 / 440,  540 / 450 CPS였다.',10.6)
note(.068,.781,'계단선은 실제로 적용한 목표, 점은 그 뒤 100 ms 동안의 평균 속도다. 점은 구간 가운데에 표시했다.',10,muted)
note(.776,.781,'●  왼쪽',10,blue,True)
note(.87,.781,'●  오른쪽',10,orange,True)
ax=fig.add_axes([.085,.385,.862,.34])
ax.set(xlim=(0,5),ylim=(190,575),xticks=[0,.34,1,2,2.64,3,4,4.74,5],yticks=[230,300,383,450,500,550])
ax.set_xticklabels(['0','0.34','1','2','2.64','3','4','4.74','5 s'])
ax.axvspan(0,.34,fc='#f0f3f5')
ax.axvspan(.34,2.64,fc='#f3f7fb')
ax.text(.14,300,'9% start',ha='center',size=8,rotation=90,color=muted)
for r in rows:
    if r['reason']!='ok':
        ax.axvspan(int(r['start_ms'])/1000,int(r['end_ms'] or 5000)/1000,fc='#e2e6ea',alpha=.8)
ax.grid(axis='y',lw=.6,color=grid)
ax.spines[['right','top','left']].set_visible(False)
ax.spines['bottom'].set_color(grid)
ax.tick_params(length=0,pad=5,labelsize=9,colors=muted)
ax.set_ylabel('CPS',size=10,color=muted)
for side,color in [('L',blue),('R',orange)]:
    x=[int(r['applied_ms'])/1000 for r in rows]+[5]
    y=[int(r['goal_'+side]) for r in rows]
    ax.step(x,y+[y[-1]],where='post',lw=1.8,c=color)
    for r in rows[:-1]:
        mid=(int(r['end_ms'])+int(r['start_ms']))/2000
        ax.scatter(mid,int(r['cps_'+side]),s=28,zorder=4,color=color if r['reason']=='ok' else 'white',
                   edgecolor='white' if r['reason']=='ok' else color,lw=.85)
ax.axvline(2.64,ls='--',lw=1,color=muted)
ax.axvline(2.84,ls=':',lw=1.3,color=ink)
ax.annotate('2.840 s',xy=(2.84,415),xytext=(2.98,338),color=ink,fontsize=9,
            arrowprops=dict(arrowstyle='->',lw=1,color=ink))
ax.annotate('260 CPS',xy=(4.79,260),xytext=(4.28,380),color=orange,fontsize=9,weight='bold',
            arrowprops=dict(arrowstyle='->',lw=1,color=orange))
note(.092,.333,'첫 출력부터 경과 시간',9,muted)
note(.544,.333,'2.640초부터 경로 목표 적용    ·    회색 구간은 오차 계산에서 제외',9,muted)
a=stats['route']
note(.068,.265,'경로 구간 평균 절대 오차',13,ink,True)
note(.068,.213,f"왼쪽  {a['mae_L']:.1f} CPS",13,blue,True)
note(.265,.213,f"오른쪽  {a['mae_R']:.1f} CPS",13,orange,True)
note(.068,.166,'24번 중 21개 구간(2.1초)을 비교했다. 35·42번째는',10)
note(.068,.131,'두 목표가 섞였고 47번째는 다음 속도 보고가 없었다.',10)
note(.545,.265,'오른쪽 목표 230 CPS',13,ink,True)
note(.545,.213,'4.740~4.840초 평균 260 CPS',13,orange,True)
note(.545,.166,'목표보다 30 CPS 빨랐다. 230 CPS를 한 구간만 요청해',10)
note(.545,.131,'이 속도를 계속 유지할 수 있는지는 판단하기 어렵다.',10)
note(.068,.058,'자료    ESP32 보정 보고 47건  ·  STM32 USB 엔코더로 회전 방향과 정지 대조     /     주행 기록에서 가져온 속도 목표를 공중에서 재생했다.',8.8,muted)
fig.savefig(HERE/'tracking.png',dpi=155)
fig.savefig(HERE/'tracking.pdf',metadata={'CreationDate':None,'ModDate':None})
