"""Draw the measured topic cadence and the front sector of the stationary C1 run."""
from collections import defaultdict
from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
import numpy as np
from rclpy.serialization import deserialize_message
import rosbag2_py
from rosidl_runtime_py.utilities import get_message

OUT = Path(__file__).resolve().parent / "run03"
topics = ["/wheel/odom", "/imu/data", "/c1_live/scan", "/odom"]
reader = rosbag2_py.SequentialReader()
reader.open(rosbag2_py.StorageOptions(uri=str(OUT / "bag"), storage_id="mcap"),
            rosbag2_py.ConverterOptions("", ""))
types = {t.name: get_message(t.type) for t in reader.get_all_topics_and_types()}
times, front = defaultdict(list), []
while reader.has_next():
    t, b, _ = reader.read_next()
    if t not in topics:
        continue
    m = deserialize_message(b, types[t])
    times[t].append(m.header.stamp.sec + 1e-9 * m.header.stamp.nanosec)
    if t == "/c1_live/scan":
        a = m.angle_min + np.arange(len(m.ranges)) * m.angle_increment
        x = np.array(m.ranges)
        valid = (abs(a) <= np.deg2rad(5) + 1e-6) & (x >= m.range_min) & (x <= m.range_max)
        front.append(float(np.min(x[valid])) if valid.any() else np.nan)

stamp = np.array(times["/c1_live/scan"])
x = stamp - stamp[0]
front = np.array(front)
assert np.isfinite(front).all()
near = np.flatnonzero(front < 0.5)
detail = {"window_deg": [-5, 5], "scan_count": len(x),
          "front_min_m_median": round(float(np.median(front)), 4),
          "scans_with_point_under_0.5m": (near+1).tolist(),
          "span_s": round(float(x[-1]), 4)}
(OUT / "front.json").write_text(json.dumps(detail, indent=2) + "\n")

font = FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
ink, muted = "#102e46", "#49637a"
colors = ["#16766f", "#7153bb", "#ce5726", "#1164ac"]
fig, axes = plt.subplots(2, 1, figsize=(10.5, 6.45), gridspec_kw={"height_ratios": [1, 1.18]})
fig.subplots_adjust(left=.174, right=.951, top=.806, bottom=.154, hspace=.83)
fig.patch.set_facecolor("#f7fafc")
def label(x, y, text, size, color=ink):
    fig.text(x, y, text, fontsize=size, fontproperties=font, color=color)

label(.06, .923, "Wi-Fi 동시 수신   |   센서가 보내는 값과 EKF가 예측하는 값", 20)
label(.061, .865, "01    같은 1초 동안의 ROS 메시지 시각     ·     세로선 하나가 메시지 한 개", 12, muted)
for ax in axes:
    ax.spines[:].set_visible(False)
    ax.tick_params(colors=muted, length=0, pad=7)
    ax.set_facecolor("white")
    ax.grid(axis="x", color="#e4ecf1", linewidth=.8)
    ax.set_axisbelow(True)
for i, t in enumerate(topics):
    tx = np.array(times[t]) - stamp[0] - 10.
    axes[0].vlines(tx[(tx >= 0) & (tx < 1)], 2.7-i, 3.3-i, lw=2.6, color=colors[i])
axes[0].set(xlim=(0, 1), ylim=(-.51, 3.51), yticks=[3,2,1,0])
axes[0].set_yticklabels(["바퀴   10 Hz", "자이로   10 Hz", "LiDAR   10 Hz", "EKF   30 Hz"],
                        fontproperties=font, fontsize=11)
axes[0].set_xticks(np.arange(6)/5, [f"{i} ms" for i in range(0, 1001, 200)])
label(.06, .447, "02    스캔마다 정면 ±5° 안에서 가장 가깝게 잡힌 반사점     ·     거리 (m)", 12, muted)
axes[1].scatter(x, front, s=13, c=np.where(front < 0.5, colors[2], colors[0]), edgecolors="none")
axes[1].set(xlim=(-.25, x[-1]+.25), ylim=(-.15, 4.0), yticks=[0,1,2,3,4])
axes[1].set_xticks(np.arange(0,29,4), [f"{i} s" for i in range(0,29,4)])
label(.06, .044, f"스캔 1~{len(x)}   ·   주황색은 0.5 m 이내 반사점이 있는 {len(near)}개 스캔   ·   시간 기준은 PC 수신 시각", 11, muted)
fig.savefig(OUT / "timing.png", dpi=150)
