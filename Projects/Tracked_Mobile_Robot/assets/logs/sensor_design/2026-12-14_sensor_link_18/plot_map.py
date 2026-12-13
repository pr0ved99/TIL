"""Render the saved occupancy values and start/end SLAM poses in map axes."""
from pathlib import Path
import json
import math
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.font_manager import FontProperties
from PIL import Image
import numpy as np
import yaml

root = Path(__file__).resolve().parent
d = root / (sys.argv[1] if len(sys.argv)>1 else "map_filtered")
r = json.loads((d/"result.json").read_text())
cfg = yaml.safe_load((d/"turn_map.yaml").read_text())
grid = np.asarray(Image.open(d/cfg["image"]))[::-1]
poses = np.loadtxt(d/"poses.csv",delimiter=",",skiprows=1)
assert grid.size == r["pgm_and_map_server_match"]
x,y,_ = cfg["origin"]
cell = cfg["resolution"]
h,w = grid.shape
navy, teal, faded, grey, orange = "#142e43","#007474","#52697b","#dbe4ec","#c94b18"
fig=plt.figure(figsize=(10.8,7.65),dpi=144,facecolor="white")
def txt(x,y,s,size=12,color=navy,bold=False):
    font=FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-"+("Bold" if bold else "Regular")+".ttc",size=size)
    fig.text(x,y,s,va="top",fontproperties=font,color=color)
txt(.05,.958,"TMR     /     SENSOR-LINK-18           2026.12.14",11,teal,True)
txt(.05,.905,"무선 조종으로 좌회전하며 관측한 부분 지도",21,navy,True)
txt(.05,.835,"실물 Wi-Fi 기록 재생     ·     C1 스캔 117개     ·     엔코더와 자이로를 합친 EKF 위치     ·     SLAM Toolbox",11,faded)
ax=fig.add_axes([.055,.099,.408,.685])
ax.imshow(np.select([grid==0, grid==205],[0,1],2),cmap=ListedColormap([navy,grey,"#ffffff"]),
          origin="lower",extent=(x,x+cell*w,y,y+cell*h),interpolation="nearest",vmin=0,vmax=2)
for p, color in zip((poses[0], poses[-1]), (teal,orange)):
    a=math.radians(p[3])
    ax.arrow(p[1],p[2],.43*math.cos(a),.43*math.sin(a),width=.022,head_width=.10,
             head_length=.105,length_includes_head=True,color=color,zorder=4)
ax.plot(*poses[0,1:3],"o",markersize=5,color=navy,zorder=5)
ax.set_xticks([-0.5,0,.5,1,1.5,2])
ax.set_xlabel("map  X  (m)",fontsize=9,color=faded)
ax.set_ylabel("map  Y  (m)",fontsize=9,color=faded)
ax.tick_params(labelsize=8,colors=faded,length=0,pad=4)
ax.grid(color=navy,alpha=.09,linewidth=.6)
for s in ax.spines.values():
    s.set_color(grey)
txt(.505,.781,"지도 읽기",15,navy,True)
txt(.505,.72,"■  점유",12,navy,True)
txt(.618,.72,"□  빈 공간",12,faded,True)
txt(.769,.72,"▧  회색은 미관측",12,faded,True)
txt(.505,.657,"→  첫 자세",12,teal,True)
txt(.692,.657,"↗  마지막 자세",12,orange,True)
txt(.505,.596,"화살표는 SLAM이 계산한 처음과 마지막 방향을",11,faded)
txt(.505,.555,"나타낸다. 입력에는 주행 중 직접 조종한 좌회전과",11,faded)
txt(.505,.514,"회전 전후의 정지 구간이 포함됐다.",11,faded)
txt(.505,.418,"한 칸 5 cm   ·   가로 62칸 × 세로 84칸",14,navy,True)
cells = r["cells"]
txt(.505,.361,f"빈 공간 {cells['0']:,}칸     점유 {cells['100']:,}칸     미상 {cells['-1']:,}칸",11,faded)
txt(.505,.288,"Nav2 재로딩 결과   5,208 / 5,208칸 일치",13,teal,True)
label="차체 안쪽 반사점을 제외한 재생 실험" if r.get("masked_returns") else "차체 안쪽 반사점을 포함한 재생 실험"
txt(.505,.193,label+"  ·  직진 제외",11,faded)
txt(.505,.151,"저장된 격자의 범위는 3.10 × 4.20 m다.",11,faded)
fig.savefig(d/"preview.png")

if d.name == "map_filtered":
    fig=plt.figure(figsize=(10.8,6.1),dpi=130,facecolor="white")
    txt(.05,.95,"TMR   /   SENSOR-LINK-18       ·       출발 위치 확대",11,teal,True)
    txt(.05,.88,"로봇 안쪽에 장애물이 그려진 이유",20,navy,True)
    txt(.05,.796,"같은 스캔 117개를 두 번 재생했다. 주황색 선은 출발 자세에서 본 차체 외곽 모델이다.",11,faded)
    times = []
    for i,folder in enumerate(("map_control","map_filtered")):
        base = root / folder
        cfg = yaml.safe_load((base/"turn_map.yaml").read_text())
        x,y,_ = cfg["origin"]
        stats = json.loads((base/"result.json").read_text())
        g = np.asarray(Image.open(base/cfg["image"]))[::-1]
        path = np.loadtxt(base/"poses.csv",delimiter=",",skiprows=1)
        times.append(path[:,0])
        _,px,py,deg = path[0]
        u=math.radians(deg)
        outline = np.array([[1,1],[1,-1],[-1,-1],[-1,1],[1,1]]) * [.135,.134]
        xy = outline @ np.array([[math.cos(u),math.sin(u)],[-math.sin(u),math.cos(u)]]) + [px,py]
        ax=fig.add_axes([.045+i*.476,.20,.434,.457])
        ax.imshow(np.select([g==0, g==205],[0,1],2),cmap=ListedColormap([navy,grey,"#ffffff"]),
                 origin="lower", extent=(x,x+cell*w,y,y+cell*h),interpolation="nearest",vmin=0,vmax=2)
        ax.plot(*xy.T,color=orange,lw=2.6)
        ax.set(xlim=(px-.34,px+.34),ylim=(py-.215,py+.215),xticks=[],yticks=[])
        for v in ax.spines.values():
            v.set_color(grey)
        for vx in np.arange(x,x+cell*w,cell):
            ax.axvline(vx,color=navy,alpha=.08,lw=.6)
        for vy in np.arange(y,y+cell*h,cell):
            ax.axhline(vy,color=navy,alpha=.08,lw=.6)
        txt(.057+i*.476,.725,["원본 스캔","차체 안쪽 반사점 제외"][i],13,navy,True)
        txt(.057+i*.476,.175,f"차체 안에 중심이 있는 점유 셀   {stats['occupied_centres_in_start_footprint']}개",13,teal,True)
    assert np.array_equal(*times)
    txt(.057,.081,"진한 남색은 점유 셀, 흰색은 빈 공간, 회색은 미상이다. 이 처리는 PC 재생에만 적용했다.",10,faded)
    fig.savefig(root/"comparison.png")
