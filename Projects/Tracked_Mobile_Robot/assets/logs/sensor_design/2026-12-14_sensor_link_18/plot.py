"""Plot scan overlap using the two stationary windows in analyze.py."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
import numpy as np

from analyze import HERE, analyze, rotation

stats,((a,aw,p),(b,bw,q)) = analyze()
turn=stats["turn"]
mid = np.median(p,axis=0)
def view(points):
    # Display vehicle-forward as up, vehicle-left as screen-left.
    return -points[:,1], points[:,0]

def aligned(points):
    return (points-mid[:2]) @ rotation(mid[2])

navy,teal,orange,muted="#143149","#007e83","#db580f","#436075"
def font(size,b=False):
    return FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-"+("Bold" if b else "Regular")+".ttc",size=size)
fig=plt.figure(figsize=(12,7.95),dpi=144,facecolor="white")
def text(x,y,line,z=12,c=navy,b=False):
    fig.text(x,y,line,va="top",fontproperties=font(z,b),color=c)
text(.052,.96,"TMR    /    SENSOR-LINK-18                2026.12.14     ·     실물 좌회전",11,teal,True)
text(.052,.91,"좌회전 전후의 라이다 반사점은 얼마나 겹쳤을까?",20,navy,True)
text(.052,.845,"회전 직전과 직후의 정지 구간에서 스캔을 각각 30개씩 모았다. 격자 한 칸은 1 m다.",12,muted)
text(.755,.845,"●  회전 전",11,teal,True)
text(.858,.845,"●  회전 후",11,orange,True)
sets=[(a,b),(aligned(aw),aligned(bw))]
xy=np.vstack([s for pair in sets for s in pair])
u,v=view(xy)
width=np.ceil(max(np.ptp(u),np.ptp(v))+.3)
center=((min(u)+max(u))*.5,(min(v)+max(v))*.5)
for j, (pair, frame, label) in enumerate(zip(sets,("body","odom"),("차체를 기준으로 표시","출발점을 기준으로 표시  ·  EKF 적용"))):
    x=.052+.466*j
    text(x,.781,label,13,navy,True)
    ax=fig.add_axes([x,.234,.427,.506])
    ax.set_aspect("equal")
    ax.set_facecolor("#f5f8fa")
    ax.spines[:].set_visible(False)
    ax.grid(color="#d9e3e9",linewidth=.75)
    ax.set_axisbelow(True)
    for direction,midpoint in zip(("x","y"),center):
        ticks=np.arange(-12,13)
        getattr(ax,"set_"+direction+"ticks")(ticks)
        getattr(ax,"set_"+direction+"lim")(midpoint-width/2,midpoint+width/2)
    ax.tick_params(labelbottom=False,labelleft=False,length=0)
    for data,c in zip(pair,(teal,orange)):
        ax.scatter(*view(data),c=c,s=2.8,alpha=.53,edgecolors='none')
    ax.scatter([0],[0],s=40,c=navy,marker="^",zorder=5)
    text(x,.217,f"가까운 점까지 거리 중앙값   {turn[frame]['median_cm']:.1f} cm",13,navy,True)
    text(x,.169,f"90백분위   {turn[frame]['p90_cm']:.1f} cm",11,muted)
text(.052,.103,f"추정 좌회전각     엔코더 기하 계산  {turn['wheel_geometry_deg']:.1f}°       EKF  {turn['ekf_deg']:.1f}°       라이다 독립 정합  {turn['scan_alignment']['yaw_deg']:.1f}°",12,teal,True)
text(.052,.057,"양방향 최근접점 거리는 장면이 겹치는 정도를 나타낸다. 실제 회전각과 지상 이동 거리는 별도로 계측하지 않았다.",10,muted)
fig.savefig(HERE/"turn.png")
