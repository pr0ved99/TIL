"""Plot the two encoder speed traces for each saved run and comparison means."""
from pathlib import Path
import csv
import json
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties

here = Path(__file__).resolve().parent
data = json.loads((here/'summary.json').read_text())
with (here/'corrections.csv').open() as src:
    rows = list(csv.DictReader(src))
fonts = [FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-'+w+'.ttc')
         for w in ('Regular', 'Bold')]
ink, muted, blue, orange = '#112F42', '#455F71', '#0465A0', '#BE4B13'
fig = plt.figure(figsize=(12.4, 8.75), facecolor='white')


def label(x, y, text, size=10, color=ink, bold=False):
    fig.text(x, y, text, fontsize=size, color=color, fontproperties=fonts[bold])


label(.05,.952,'TRACKED MOBILE ROBOT    /    SENSOR-LINK 137     •     2026.12.20',10,muted,True)
label(.05,.897,'9건 모두 완료했고, 카펫 평균은 목표보다 27.6 CPS 낮았다',21,ink,True)
label(.05,.852,'양쪽 400 CPS 전진   /   구동 5초   /   그래프는 첫 보정 이후 4.6초   /   점선은 목표 속도',11,muted)
label(.792,.852,'━  왼쪽',11,blue,True)
label(.878,.852,'━  오른쪽',11,orange,True)
for col,(surface,title) in enumerate([('air','공중'),('marble','대리석'),('carpet','카펫')]):
    x = .075 + .313*col
    old = data['summary'][surface]['before']
    new = data['summary'][surface]['after']
    label(x,.785,title+'     '+f"{new['mean_next_cps']:.1f} CPS",15,ink,True)
    label(x,.75,f"이전 {old['mean_next_cps']:.1f}   /   이번 좌 {new['mean_cps'][0]:.1f} · 우 {new['mean_cps'][1]:.1f}",10,muted)
    for i,r in enumerate(a for a in data['runs'] if a['surface']==surface):
        y = .564-.184*i
        block = [b for b in rows if b['surface']==surface and int(b['session'])==r['session']]
        edges = [(int(b['ms'])-int(block[0]['ms']))/1000 for b in block]
        label(x,y+.135,f"{i+1}회     좌 {r['mean_cps'][0]:.1f} · 우 {r['mean_cps'][1]:.1f}",9.5,ink,True)
        ax=fig.add_axes([x,y,.263,.12])
        ax.set(xlim=(0,4.6),ylim=(225,515),xticks=[0,1,2,3,4,4.6],yticks=[250,300,350,400,450,500])
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, colors=muted, labelsize=8, labelbottom=i==2)
        ax.grid(axis='y', color='#DEEAEE', lw=.65)
        ax.axhline(400,linestyle='--',lw=1,color=ink)
        for key,c in [('cps_L',blue),('cps_R',orange)]:
            ax.stairs([int(b[key]) for b in block[1:]],edges,baseline=None,color=c,lw=1.2)
    label(x,.133, f"누적 보정 상한 {new['at_i_max']}회   /   출력 상한 {new['at_pwm_max']}회",10,ink,True)
label(.05,.075,'가로축은 경과 시간(초), 세로축은 엔코더 속도(CPS)다. 이전 평균은 완료한 공중 3건, 대리석 2건, 카펫 3건으로 계산했다.',10,muted)
label(.05,.04,'장소별로 좌우 282개 출력을 검사했다. 누적 보정값은 기록된 속도로 재계산했다. 저장하지 않은 공중 구동은 집계에서 제외했다.',10,muted)
for kind in ('png','pdf'):
    fig.savefig(here/f'speed137.{kind}',dpi=155, metadata={'CreationDate':None} if kind=='pdf' else None)
