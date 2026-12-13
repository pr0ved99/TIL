"""Plot the recorded Wi-Fi run with independent sensor and EKF time axes."""
from pathlib import Path
from collections import defaultdict
import gzip
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.font_manager import FontProperties
import rosbag2_py
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message

from verify import pc_time_ns, stamp

HERE = Path(__file__).resolve().parent
RUN = HERE / "run01"
with gzip.open(RUN/"status.ndjson.gz", "rt") as stream:
    rows = list(map(json.loads, stream))
origin = pc_time_ns(rows[0])
last = pc_time_ns(rows[-1])
reader = rosbag2_py.SequentialReader()
reader.open(rosbag2_py.StorageOptions(uri=str(RUN/"bag"), storage_id="mcap"),
            rosbag2_py.ConverterOptions("", ""))
types = {t.name: get_message(t.type) for t in reader.get_all_topics_and_types()}
values = defaultdict(list)
while reader.has_next():
    topic, raw, _ = reader.read_next()
    if topic not in ("/odom", "/wheel/odom", "/imu/data", "/tmr_motion/estimate"):
        continue
    msg = deserialize_message(raw, types[topic])
    if topic == "/imu/data":
        vx, wz = 0, msg.angular_velocity.z
    else:
        vx, wz = msg.twist.twist.linear.x, msg.twist.twist.angular.z
    values[topic].append(((stamp(msg)-origin)*1e-9, vx, wz, (stamp(msg)-last)*1e-6))
for topic in values:
    values[topic] = np.array(values[topic]).T
ink, muted = "#112b43", "#485d70"
teal, blue, coral = "#07877e", "#2557b9", "#c4512b"
def font(n, bold=False):
    face = "Bold" if bold else "Regular"
    return FontProperties(fname=f"/usr/share/fonts/opentype/noto/NotoSansCJK-{face}.ttc",size=n)
fig = plt.figure(figsize=(12, 8.6), dpi=144, facecolor="#ffffff")
def title(x,y,text,n=13,color=ink,bold=True):
    fig.text(x,y,text,color=color,fontproperties=font(n,bold),va="top")
def axis(y,h,lo,hi):
    a=fig.add_axes([.091,y,.852,h])
    a.spines[:].set_visible(False)
    a.tick_params(axis="both",length=0,pad=7,labelsize=10,colors=muted)
    a.set_xlim(lo,hi)
    a.grid(axis="y",color="#dce6eb")
    a.set_axisbelow(True)
    return a

title(.055,.967,"TMR     /     SENSOR-LINK-17                                       2026.12.14     ·     PC 재생",11,teal)
title(.055,.918,"무선 조종 기록에서 EKF가 받아들인 움직임",20)
title(.055,.863,"12월 13일 조종 기록을 PC에서 원래 속도로 재생했다.  바퀴의 전진 속도와 자이로의 회전 속도를 사용했다.",11,muted,False)
odom = values["/odom"]
for y,idx,desc,source in [(.615,1,"전진과 후진   /   m/s","/wheel/odom"),(.355,2,"좌회전과 우회전   /   rad/s","/imu/data")]:
    a=axis(y,.145,0,45)
    a.axhline(0,color="#a1b5c7",lw=1)
    data=values[source]
    a.plot(data[0],data[idx],color=teal,marker=".",markersize=3.2,lw=.85,label=source)
    a.plot(odom[0],odom[idx],color=blue,lw=1.5,label="EKF   /odom")
    a.set_xticks(np.arange(0,46,5))
    a.set_yticks([-.08,0,.08] if idx==1 else [-.6,0,.6])
    title(.055,y+.201,desc)
    a.legend(loc="lower right",bbox_to_anchor=(1.01,1.01),frameon=False,ncol=2,fontsize=10,labelcolor=ink)
title(.092,.312,"첫 수신 이후 시간 (초)     ·     움직임이 있던 첫 45초를 표시했다. 이후 정지 구간도 검증에 포함했다.",10,muted,False)
title(.055,.256,"데이터가 끊긴 뒤의 마지막 0.5초")
title(.575,.252,"250 ms 기준을 넘긴 내부 예측 8개는 전달하지 않았다.",10,coral)
a=axis(.107,.088,-50,530)
a.grid(False)
a.axvspan(250,530,color="#fff2e9")
a.axvline(250,color=coral,ls="--",lw=1.1)
for level,topic,color in [(1,"/tmr_motion/estimate",muted),(0,"/odom",blue)]:
    stamps=values[topic][3]
    stamps=stamps[stamps>=-50]
    a.scatter(stamps,np.full(len(stamps),level),s=32,c=[coral if t>250 else color for t in stamps])
a.set_ylim(-.65,1.65)
a.set_yticks([0,1],["/odom","EKF"])
a.set_xticks([0,100,200,250,300,400,500])
title(.092,.061,"마지막 센서 표본을 수신한 뒤의 시간 (ms)     ·     점은 각 메시지의 시각이다. 로봇의 물리적 정지 시간은 측정하지 않았다.",10,muted,False)
fig.savefig(HERE/"motion.png")
