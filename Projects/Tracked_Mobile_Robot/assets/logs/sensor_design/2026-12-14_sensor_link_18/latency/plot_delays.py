"""Plot the live and isolated PC events on independent time axes."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

here = Path(__file__).resolve().parent
event = json.loads((here/"diagnosis.json").read_text())["run04"]["max_gap"]
probe = json.loads((here/"trials.json").read_text())["obs2"]
spans = event["source_ms_since_start"]
pub = probe["longest_publish"]
navy,teal,orange,grey = "#15324b","#007f7b","#bf4613","#4a6578"

def font(size,bold=False):
    style="Bold" if bold else "Regular"
    return FontProperties(fname=f"/usr/share/fonts/opentype/noto/NotoSansCJK-{style}.ttc",size=size)

fig=plt.figure(figsize=(10.7,6.05),facecolor="white",dpi=129)
def label(x,y,s,n=11,c=navy,b=False):
    fig.text(x,y,s,fontproperties=font(n,b),color=c,va="top")

label(.045,.962,"TMR     /     SENSOR-LINK-18        ·        PC 수신 지연 분석",11,teal,True)
label(.045,.894,"상태 메시지 처리가 멈춘 동안 다른 센서는 계속 갱신됐다",18,navy,True)
label(.045,.796,"실물 기록    ·    00시 50분 45초, 다음 상태 처리까지 309.74 ms",12,navy,True)
label(.045,.364,"PC 단독 재생    ·    로봇과 공유기 없이 다음 상태 처리까지 360.28 ms",12,navy,True)

def timeline(bottom, height, names):
    ax=fig.add_axes([.224,bottom,.723,height])
    ax.set(xlim=(-6,385),ylim=(-.6,len(names)-.4))
    ax.set_yticks(range(len(names)),names,fontproperties=font(10))
    ax.set_xticks([0,50,100,150,200,250,300,350])
    ax.tick_params(length=0,pad=6,labelcolor=grey)
    ax.grid(axis="x",color="#d5e0e8",lw=.8)
    ax.axvline(250,color=orange,ls="--",lw=1.5)
    ax.spines[:].set_visible(False)
    ax.set_axisbelow(True)
    return ax

def span(ax,y,a,b):
    ax.barh(y,b-a,left=a,height=.75,color=navy,zorder=3)
    ax.text((a+b)/2,y,f"{b-a:.2f} ms",ha="center",va="center",fontproperties=font(10,True),color="white")

def dots(ax,y,xs):
    ax.scatter(xs,[y]*len(xs),color=teal,s=47,zorder=4)
    for x in xs:
        if y==0:
            ax.text(x+6,y,f"{x:.0f}",va="center",color=teal,fontproperties=font(9,True))

a=timeline(.492,.257,["상태 처리 시작","EKF 내부 발행","LiDAR 스캔 발행","바퀴 발행 → 기록 수신"])
start=spans["/wheel/odom"][0]
span(a,3,start,start+event["first_row_publications"]["/wheel/odom"]["elapsed_ms"])
dots(a,2,spans["/c1_live/scan"])
dots(a,1,spans["/tmr_motion/estimate"])
dots(a,0,[0,event["duration_ms"]])
b=timeline(.169,.145,["상태 처리 시작","위치 발행 함수 실행"])
span(b,1,pub["start_relative_to_gap_ms"],pub["end_relative_to_gap_ms"])
dots(b,0,[0,probe["max_callback_ms"]])
label(.045,.068,"각 구간의 첫 처리를 0 ms로 맞췄다. 주황색 점선은 PC의 250 ms 기준이며, 위아래 막대의 측정 지점은 서로 다르다.",10,grey)
fig.savefig(here/"timing.png")
