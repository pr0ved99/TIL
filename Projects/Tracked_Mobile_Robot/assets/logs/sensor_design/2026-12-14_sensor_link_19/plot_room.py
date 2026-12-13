"""Show the saved occupancy grid in the initial forward-up orientation and add the SLAM path."""
import json
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.font_manager import FontProperties
from matplotlib.patheffects import withStroke
from matplotlib.lines import Line2D
import numpy as np
from PIL import Image
import yaml

here = Path(__file__).resolve().parent
out = here/"run02"
grid = out/"grid"
raw = json.loads((out/"result.json").read_text())
r = raw["mapping"]
cfg = yaml.safe_load((grid/"room.yaml").read_text())
image = grid/cfg["image"]
pixels = np.asarray(Image.open(image))[::-1]
a,b,_ = cfg["origin"]
step = cfg["resolution"]
h,w = pixels.shape
assert r["reloaded"]["reloaded_cells"]==w*h
poses = np.loadtxt(out/"poses.csv",skiprows=1,delimiter=",")
x,y = -poses[:,2],poses[:,1]
navy, ink, fade, teal, orange, mist = "#132e43","#25425a","#536e7b","#00857b","#da500a","#d8e3eb"
fig=plt.figure(figsize=(12.8,8.1),dpi=140,facecolor="white")


def txt(x0,y0,s,size=12,color=navy,bold=False):
    font = FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-"+("Bold" if bold else "Regular")+".ttc",size=size)
    fig.text(x0,y0,s,va="top",fontproperties=font,color=color)


txt(.043,.96,"TMR     /     SENSOR-LINK-19     •     2026.12.14",11,teal,True)
txt(.043,.907,"방 안에서 직접 조종하며 만든 첫 실시간 지도",21.5,navy,True)
txt(.044,.838,"위쪽이 출발할 때 로봇의 정면이야. 초록색 선은 SLAM이 추정한 경로야.",12,fade)
ax=fig.add_axes([.043,.201,.653,.595])
ax.set_aspect("equal")
ax.imshow(np.select([pixels==0,pixels==205],[0,1],2).T[:,::-1],origin="lower",interpolation="nearest",
          cmap=ListedColormap([navy,mist,"white"]),extent=(-b-h*step,-b,a,a+w*step))
ax.set_xticks([])
ax.set_yticks([])
ax.spines[:].set_visible(False)
line,=ax.plot(x,y,color=teal,linewidth=2.4,alpha=.93)
line.set_path_effects([withStroke(linewidth=4,foreground="white")])
last=0
for i in range(1,len(x)):
    if np.hypot(x[i]-x[last],y[i]-y[last])>.65:
        dx,dy=x[i]-x[i-1],y[i]-y[i-1]
        ax.arrow(x[i-1],y[i-1],dx,dy,head_length=.085,head_width=.086,linewidth=.1,
                 length_includes_head=True,fc=teal,ec=teal,zorder=4)
        last=i
ax.scatter([x[0],x[-1]],[y[0],y[-1]],c=[teal,orange],edgecolors="white",linewidths=1.5,s=110,zorder=5)
s,t=-b-h*step+.18,a+w*step-.22
ax.plot([s,s+1],[t,t],lw=2,color=ink)
ax.vlines([s,s+1],t-.04,t+.04,color=ink,lw=1.6)
ax.text(s+.5,t+.065,"1 m",ha="center",color=ink,fontsize=10)
txt(.729,.786,"SLAM에 보낸 스캔",11,fade)
txt(.729,.746,f"{r['count']:,}개",20,navy,True)
txt(.729,.664,"주행 허용 시간",11,fade)
txt(.729,.625,f"{raw['armed_seconds']:.0f}초",18,navy,True)
txt(.729,.541,"SLAM 경로 길이",11,fade)
txt(.729,.501,f"약 {r['polyline_m']:.2f} m",18,navy,True)
txt(.729,.417,"격자 범위  ·  한 칸 5 cm",11,fade)
txt(.729,.377,f"{h*step:.2f} × {w*step:.2f} m",17,navy,True)
txt(.729,.296,"Nav2 재로딩 결과",11,fade)
txt(.729,.256,f"{w*h:,}칸 일치",17,teal,True)
for l,colour,label in [(.043,teal,"출발"),(.148,orange,"마지막 SLAM 위치"),(.353,navy,"점유"),(.466,mist,"미관측"),(.606,"white","빈 공간")]:
    fig.add_artist(Line2D([l+.006],[.157],color=colour,marker="o" if l<.3 else "s",markersize=10,
                          markeredgecolor=fade if colour=="white" else colour,transform=fig.transFigure))
    txt(l+.021,.174,label,11,ink,True)
txt(.043,.094,"격자 범위는 저장된 지도 파일의 크기야. 실제 방 치수와 이동 거리는 따로 재지 않았어.",11,fade)
txt(.043,.055,"회색은 아직 확인하지 못한 곳이야. 주황색 점은 지도에 마지막으로 반영된 위치라 실제 정지점과 차이가 날 수 있어.",10.5,fade)
fig.savefig(here/"room.png")
with ZipFile(here/"tmr_room_map.zip","w",ZIP_DEFLATED) as z:
    for file in (grid/"room.yaml",image,out/"reload.json",out/"poses.csv",out/"path_check.json",here/"room.png"):
        z.write(file,file.name)
