"""Plot on the video clock only. Board travel is an endpoint comparison."""
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from analyze import compare, HERE

r, t, x, y, _ = compare()
v = r['video']
mpl.rcParams.update({'font.family':'Noto Sans CJK JP', 'pdf.fonttype':3,
                     'text.color':'#142d43','axes.edgecolor':'#bfcad3',
                     'xtick.color':'#395166','ytick.color':'#395166','font.size':11})
fig=plt.figure(figsize=(11.5,7.6), facecolor='white')
fig.text(.08,.944,'SENSOR-LINK 142     /     2026.12.21     /     카펫     /     양쪽 400 CPS · 5초',size=11,color='#006c68',weight='bold')
fig.text(.08,.871,'차체가 전진한 거리와 궤도 회전량이 약 15.3 cm로 일치했다',size=20,weight='bold')
fig.text(.08,.813, f"영상 추정  {v['forward_mm']:.1f} mm          엔코더 환산  {r['encoder']['track_mean_mm']:.1f} mm          400 CPS를 처음부터 유지한 경우의 계산값  {r['nominal_constant_speed_mm']:.1f} mm",size=12)
for pos, data, label, color, lim, ticks, caption in [
    ([.093,.476,.849,.25],x,'전진량   (mm)','#007b76',(-9,186),[0,50,100,150], '약 153 mm'),
    ([.093,.214,.849,.173],y,'출발 방향 기준 횡변위   (mm)     + 왼쪽   /   − 오른쪽','#345daf',(-1.5,3.5),[-1,0,1,2,3], '왼쪽 약 1~2 mm')]:
    ax=fig.add_axes(pos)
    ax.spines[['top','right','left']].set_visible(False)
    ax.set(xlim=(0,10.83),ylim=lim,yticks=ticks,xticks=range(11))
    ax.tick_params(length=0,pad=6)
    ax.set_title(label,loc='left',fontsize=11,weight='bold',pad=8)
    ax.grid(axis='y',color='#e1e7ed',linewidth=.85)
    ax.axhline(0,color='#9babb9',lw=.8)
    for n in (v['first_above_frame'],v['settled_band_frame']):
        ax.axvline(n/30,ls=':',color='#728698',lw=1)
    ax.plot(t,data,color=color,lw=2.2)
    ax.text(10.7,(160 if data is x else 2.08),caption,color=color,ha='right',weight='bold')
    if data is x:
        ax.text(2.78,162,'2.67초 움직임 감지',fontsize=10)
        ax.text(7.56,14,'7.67초 이후 최종 위치 부근',ha='right',fontsize=10)
    else:
        ax.set_xlabel('영상 경과 시간 (초)',labelpad=6,color='#395166')
fig.text(.08,.087,'차체 기준점은 영상에서 추적한 기판 부근이다. 출발 방향을 잡는 모서리에 따라 횡변위 추정치가 달라진다.',fontsize=10)
fig.text(.08,.048,'점선은 영상에서 위치 변화가 0.3 mm를 넘은 때와 최종 위치 ±0.3 mm 안에 머문 때다. 보드 정지 결정과 영상의 시각 동기화는 미확인이다.',fontsize=10)
fig.savefig(HERE/'distance142.pdf',metadata={'CreationDate':None})
fig.savefig(HERE/'distance142.png',dpi=132)
