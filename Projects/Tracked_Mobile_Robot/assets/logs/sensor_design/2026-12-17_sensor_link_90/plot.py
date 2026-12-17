"""Plot the four independent, lifted MDD10A observations, with no smoothing."""
import json
from pathlib import Path
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
import numpy as np

here = Path(__file__).resolve().parent
groups = json.loads((here/"summary.json").read_text())
font = FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
ink, muted, left, right = "#112D46", "#415970", "#007C75", "#BF4A1B"
mpl.rcParams.update({"pdf.fonttype":3,"axes.spines.top":False,"axes.spines.right":False,
                     "axes.edgecolor":"#C9D5DB","xtick.color":muted,"ytick.color":muted,
                     "font.size":10,"axes.axisbelow":True})
fig=plt.figure(figsize=(12,8.4),facecolor="white")
def text(x,y,label,size=11,color=ink):
    fig.text(x,y,label,fontproperties=font,fontsize=size,color=color,va="center")

text(.055,.953,"TMR     /     SENSOR-LINK  90      •      MDD10A 수동 버튼     /     2026.12.17",11,left)
text(.055,.894,"공중에서 한쪽씩 돌렸을 때의 엔코더 속도",23)
text(.055,.838,"가운데 2초 평균으로 보면 왼쪽이 전진에서 443 CPS, 후진에서 220.5 CPS 더 빨랐다.",13)
text(.055,.794,"선은 0.1초 단위 속도의 절댓값이고, 옅은 영역은 평균에 쓴 구간이다. 첫 카운트 변화가 담긴 구간부터 시간을 맞췄다.",10.5,muted)
for j, (title, buttons, color) in enumerate([
        ("왼쪽 전진","M1A",left),("오른쪽 전진","M2B",right),
        ("왼쪽 후진","M1B",left),("오른쪽 후진","M2A",right)]):
    x=.096+.469*(j%2)
    y=.511-.311*(j//2)
    m=groups[j]
    text(x-.019,y+.213,f"{title}    {buttons}",13,color)
    mean=f'{m["central_mean_cps"]:,.1f}'.removesuffix('.0')
    text(x+.147,y+.213,f"평균 {mean}    /    최고 {m['max_abs_cps']:,.0f} CPS",11,ink)
    ax=fig.add_axes([x,y,.375,.172])
    t=np.arange(len(m['interval_cps'])+1)*.1
    begin=(m['central_first_seq']-m['start_seq'])*.1
    ax.axvspan(begin,begin+2,color=color,alpha=.09,lw=0)
    ax.stairs(m['interval_cps'], t, color=color, lw=1.8)
    ax.grid(axis='y',color='#DFE8EF',lw=.65)
    ax.set(xlim=(-.05,4.55),ylim=(0,10000),xticks=[0,1,2,3,4],
           yticks=[0,3000,6000,9000],ylabel="CPS")
    ax.set_xlabel("경과 시간 (초)",fontproperties=font, labelpad=1)
text(.055,.096,"Nav2 직진 상한의 이론 환산값은 약 1,156 CPS다. 네 방향 모두 이 값을 넘었지만, 해당 속도를 제어하는 데 필요한 듀티는 아직 모른다.",11)
text(.055,.051,"각 방향 1회씩 독립 측정했다. 버튼 듀티와 누른 시간, 접지 속도, 동시 구동 성능은 이 그래프에서 알 수 없다.",10,muted)
fig.savefig(here/"button_speed_ko.pdf",metadata={"CreationDate":None,"Title":"MDD10A | 공중 엔코더 속도"})
