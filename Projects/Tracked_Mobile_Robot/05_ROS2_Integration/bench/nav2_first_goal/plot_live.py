"""One-page comparison of actual simulation poses and offline speed targets."""
import csv
import json
from pathlib import Path
import sys

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
import numpy as np

FONT = FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
INK, MUTE = "#112D46", "#415970"
TEAL, ORANGE, BLUE = "#007C75", "#BF4A1B", "#2959AD"
mpl.rcParams.update({"pdf.fonttype":3, "axes.unicode_minus":False, "axes.spines.top":False,
                     "axes.spines.right":False, "axes.edgecolor":"#C5D2DA",
                     "xtick.color":MUTE, "ytick.color":MUTE, "font.size":10})


def render(root):
    def get(filename):
        return json.loads((root / filename).read_text())
    run = get("arrive/ros/run.json")
    summary = get("summary.json")["arrive"]
    motion = get("arrive/motion.json")
    cancel = get("cancel/motion.json")
    with (root/"arrive/cps.csv").open() as f:
        rows = list(csv.reader(f))[1:]
    ms, _, l, r, sl, sr = np.array(rows,dtype=float).T
    t = ms/1000
    fig = plt.figure(figsize=(12,8.4),facecolor="white")
    def text(x,y,s,size=11,color=INK):
        fig.text(x,y,s,fontproperties=FONT,fontsize=size,color=color,va="center")

    text(.055,.952,"TMR     /     SENSOR-LINK  89      •      ROOM-02      /      PC 시뮬레이션",11,TEAL)
    text(.055,.892,"Nav2가 요청한 좌우 속도는 얼마나 달랐을까?",23)
    text(.055,.84,f"모의 수신기로 보낸 이동 명령 {len(rows)}개 중 {summary['different']}개에서 좌우 목표가 달랐다. "
         "목표 속도는 궤도 치수로 환산한 계산값이다.",12,MUTE)
    ax = fig.add_axes([.08,.60,.52,.18])
    goal = run["goal_xy_deg"][:2]
    for name, color, style in [("arrive",TEAL,"-"),("cancel",ORANGE,"--")]:
        _,x,y,_ = np.array(get(name+"/ros/world.json")).T
        ax.plot(x,y,style,lw=2.4,color=color)
        ax.scatter(x[-1],y[-1],s=55,c=color,zorder=5)
    ax.scatter(*goal,s=140,facecolors="none",edgecolors=INK,linewidths=1.7,zorder=6)
    ax.scatter(x[0],y[0],s=46,c=INK,zorder=5)
    for x0,y0,word,color in [(x[0],y[0]+.045,"출발",INK),(x[-1],y[-1]-.045,"취소 후 정지",ORANGE),
                             (goal[0],goal[1]+.05,"목표",INK)]:
        ax.text(x0,y0,word,ha="center",va="center",fontproperties=FONT,color=color)
    ax.set_xlim(.10,1.22)
    ax.set_ylim(-.045,.22)
    ax.set_aspect("equal",adjustable="box")
    ax.set_yticks([0,.1,.2])
    ax.grid(color="#DFE8EF",lw=.65)
    ax.set_axisbelow(True)
    ax.set_ylabel("Y (m)")
    ax.set_xlabel("X (m)",labelpad=1)
    text(.645,.758,f"도착   |   목표까지 {motion['world_goal_cm']:.2f} cm",15,TEAL)
    text(.645,.714,"가상 차체 중심과 지정한 목표 사이의 거리",10,MUTE)
    text(.645,.657,f"취소   |   늦은 명령 {cancel['delayed_blocked']}개 차단",15,ORANGE)
    text(.645,.613,"별도 주행에서 취소 후 이동 명령이 다시 나오지 않았다.",10,MUTE)
    text(.055,.517,"도착 경로의 좌우 목표 속도",15)
    text(.746,.519,"━   왼쪽",11,TEAL)
    text(.843,.519,"━   오른쪽",11,ORANGE)
    for x0, label, values, limit, ticks, ylim in [
            (.075,"①  Nav2 명령을 CPS로 환산",(l,r),320,[0,320,800,1200],(0,1400)),
            (.565,"②  빠른 쪽을 320 CPS로 제한한 가정",(sl,sr),280,[140,200,280,320],(130,340))]:
        text(x0,.46,label,12)
        ax=fig.add_axes([x0,.248,.38,.177])
        ax.grid(axis="y",color="#DFE8EF",lw=.6)
        ax.axhline(limit,color=BLUE,ls=(0,(4,3)),lw=1.25)
        for ys,color in zip(values,(TEAL,ORANGE)):
            ax.step(t,ys,where="post",lw=1.5,c=color)
        ax.set_yticks(ticks)
        ax.set_ylim(*ylim)
        ax.set_xlim(0,t[-1]+.2)
        ax.set_ylabel("CPS",labelpad=2)
        ax.set_xlabel("첫 전송 후 PC 경과 시간 (초)",fontproperties=FONT,labelpad=2)
    text(.075,.146,f"한쪽이라도 320 CPS 초과     {summary['either_above_320']} / {len(rows)}개",12,BLUE)
    text(.075,.108,f"가장 빠른 쪽의 목표는 약 {summary['peak_cps']:,.0f} CPS였다.",10,MUTE)
    text(.565,.146,f"한쪽이 280 CPS 미만     {summary['scaled_below_280']} / {len(rows)}개",12,BLUE)
    text(.565,.108,f"좌우 비율을 유지하면 느린 쪽은 약 {summary['scaled_min_cps']:.0f} CPS까지 낮아진다.",10,MUTE)
    text(.055,.043,"Gazebo는 원래 Nav2 명령으로 움직였다. ②는 같은 기록에 계산만 적용했다. 실제 모터 속도와 지면에서의 도착 오차는 측정하지 않았다.",10,MUTE)
    fig.savefig(root/"nav2_89_ko.pdf",metadata={"CreationDate":None,"Title":"ROOM-02 | Nav2 좌우 목표 속도"})
    plt.close(fig)


if __name__ == "__main__":
    render(Path(sys.argv[1]))
