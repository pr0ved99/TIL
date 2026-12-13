"""Render the two measured stationary scenes and the saved grid. Forward is up."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.font_manager import FontProperties
import numpy as np
from PIL import Image
import yaml

from analyze import HERE, rotation
from forward import analyze

summary, ((a,aw,p),(b,bw,q)) = analyze()
r = summary["stops"]
folder = HERE / "map_forward"
m = json.loads((folder/"result.json").read_text())
cfg = yaml.safe_load((folder/"forward_map.yaml").read_text())
g = np.asarray(Image.open(folder/cfg["image"]))[::-1]
assert g.size == m["pgm_and_map_server_match"]
poses = np.loadtxt(folder/"poses.csv",delimiter=",",skiprows=1)
x,y,_ = cfg["origin"]
h,w = g.shape
step = cfg["resolution"]
mid = np.median(p,axis=0)


def at_start(points):
    return (points-mid[:2]) @ rotation(mid[2])


def view(points):
    return -points[:,1],points[:,0]


navy, teal, orange, grey = "#112e44", "#007971", "#d45419", "#496479"
fig = plt.figure(figsize=(14,7.35),dpi=135,facecolor="white")


def txt(x,y,s,size=12,color=navy,bold=False):
    font=FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-"+("Bold" if bold else "Regular")+".ttc",size=size)
    fig.text(x,y,s,va="top",fontproperties=font,color=color)


txt(.04,.958,"TMR     /     SENSOR-LINK-18      •      RUN 08      /      2026.12.14",11,teal,True)
txt(.04,.9,f"직진 거리 추정      EKF  {100*r['ekf_shift_m']:.1f} cm     ·     LiDAR  {100*r['lidar_only']['shift_m']:.1f} cm",21,navy,True)
txt(.04,.818,"전진 전후에 멈춰 있던 3초씩을 비교했어. 두 장면의 같은 벽이 겹칠수록 점 사이 거리가 작아져.",12,grey)
txt(.736,.818,"●   출발 전",12,teal,True)
txt(.857,.818,"●   정지 후",12,orange,True)
for i,(title,sub) in enumerate([
    ("①  차체 기준으로 겹치기","앞으로 간 만큼 앞쪽 벽이 가까워져."),
    ("②  EKF로 이동과 회전 반영","출발 위치를 기준으로 벽이 다시 겹쳐."),
    ("③  SLAM Toolbox 부분 지도","진한 칸은 장애물, 회색은 미관측 영역이야.")]):
    left = .04 + .314*i
    txt(left,.727,title,14,navy,True)
    txt(left,.674,sub,10.7,grey)
    ax = fig.add_axes([left,.225,.292,.395])
    ax.set_aspect("equal",adjustable="box")
    ax.set_facecolor("#f4f7fa")
    ax.spines[:].set_visible(False)
    ax.set_axisbelow(True)
    if i<2:
        ax.grid(color="#d9e3e9",linewidth=.75)
        for pts,c in zip(((a,b),(at_start(aw),at_start(bw)))[i],(teal,orange)):
            ax.scatter(*view(pts),c=c,s=3,alpha=.45,edgecolors="none")
        if i==1:
            ax.scatter(*view(at_start(q[:,:2])),s=33,color=orange,marker="^",zorder=4)
        ax.scatter(0,0,s=29,color=teal,marker="^",zorder=5)
        stats = r[("body","odom")[i]]
        txt(left,.197,f"점 사이 거리 중앙값    {stats['median_cm']:.2f} cm",12,teal,True)
        txt(left,.149,f"90백분위    {stats['p90_cm']:.2f} cm     ·     격자 한 칸  1 m",10.5,grey)
    else:
        ax.imshow(np.select([g==0,g==205],[0,1],2).T[:,::-1],origin="lower",interpolation="nearest",
                  cmap=ListedColormap([navy,"#dce5ec","white"]),extent=(-y-h*step,-y,x,x+w*step))
        ax.plot(-poses[:,2],poses[:,1],color=orange,marker=".",markersize=5,linewidth=2)
        ax.plot(-poses[0,2],poses[0,1],color=teal,marker="o",markersize=4)
        txt(left,.197,f"Nav2 재로딩    {g.size:,}셀 일치",12,teal,True)
        txt(left,.149,f"스캔 {m['scans']}개 재생     ·     지도 한 칸  {step*100:.0f} cm",10.5,grey)
    ax.set_xticks(range(-3,4))
    ax.set_yticks(range(-2,4))
    ax.set_xlim(-2.75,2.26)
    ax.set_ylim(-1.12,2.48)
    ax.tick_params(labelbottom=False,labelleft=False,length=0)
txt(.04,.074,"위쪽이 전진 방향이야. 점 사이 거리는 서로 가장 가까운 반사점까지 양방향으로 계산했어. 실제 이동 거리는 따로 재지 않았어.",11,grey)
fig.savefig(HERE/"forward.png")
