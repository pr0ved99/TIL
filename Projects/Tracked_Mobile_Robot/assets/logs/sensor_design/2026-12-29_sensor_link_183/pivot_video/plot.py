"""Plot camera movement and independently measured final poses."""
import csv
import math
from pathlib import Path
from statistics import median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

HERE = Path(__file__).resolve().parent
with (HERE/"video.csv").open() as f:
    frames = list(csv.DictReader(f))
with (HERE/"summary.csv").open() as f:
    results = list(csv.DictReader(f))

ink, mute, teal, blue = "#122f46", "#485f73", "#007970", "#4350ac"
plt.rcParams.update({"font.family": "Noto Sans CJK JP", "font.size": 11,
                     "text.color": ink, "axes.labelcolor": mute, "xtick.color": mute,
                     "ytick.color": mute, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#c4d2db", "axes.unicode_minus": False})
fig, axes = plt.subplots(2, 2, figsize=(12.2, 7.8), dpi=140)
fig.subplots_adjust(left=.075, right=.97, top=.77, bottom=.15, hspace=.5, wspace=.2)
fig.text(.045, .938, "카펫 우회전   /   구동 시간에 따른 회전각과 중심 이동", weight="bold", size=18)
fig.text(.045, .888, "두 시험 화면에 모두 new_offer가 표시됐다. STM32가 기록한 출력 종료 사유와 시간을 기준으로 나눴다.",
         color=mute, size=11.8)
for j, result in enumerate(results):
    clip = result["clip"]
    x = (.075, .565)[j]
    fig.text(x, .822, ("첫 번째   ·   0.37초   /   apply_late", "두 번째   ·   2.00초   /   time")[j],
             weight="bold", size=14)
    fig.text(x+.385, .823, clip, color=mute, ha="right")
    rows = [r for r in frames if r["clip"] == clip]
    pre = [r for r in rows if r["window"] == "pre"]
    sweep = [r for r in rows if r["window"] == "sweep"]
    def relative(key):
        origin = median(float(r[key]) for r in pre)
        return [float(r[key])-origin for r in sweep]
    angles = [-v for v in relative("yaw_deg")]
    shift = [math.hypot(x, y)*float(result["shift_mm"])/float(result["shift_px"])
             for x, y in zip(relative("right_px"), relative("down_px"))]
    for i, (curve, unit, field, label) in enumerate([
            (angles, "°", "video_deg", "우회전각 (°)"), (shift, " mm", "shift_mm", "중앙 변위 추정 (mm)")]):
        ax = axes[i, j]
        ax.plot([int(r["frame"]) for r in sweep], curve, color=teal, lw=2.2)
        ax.set_ylabel(label)
        ax.set_ylim(-max(curve)*.05, max(curve)*1.21)
        ax.grid(axis="y", color="#e3ebef")
        ax.xaxis.set_major_locator(MaxNLocator(6, integer=True))
        ax.text(.02, .89, f'영상  {abs(float(result[field])):.2f}{unit}', transform=ax.transAxes,
                color=teal, weight="bold")
        if i == 0:
            ax.text(.02, -.23, f'정지 후    엔코더  {-float(result["enc_deg"]):.2f}°       자이로  {-float(result["gyro_deg"]):.2f}°',
                    transform=ax.transAxes, color=blue, weight="bold")
        else:
            ax.set_xlabel("영상 프레임 (30 fps)")
            ax.text(.02, .76, f'엔코더  {float(result["odom_mm"]):.2f} mm', transform=ax.transAxes,
                    color=blue, weight="bold")
fig.text(.045, .025, "곡선은 영상 표본이며 각 축의 눈금은 다르다. 센서는 정지 후 결과만 비교했다. 중앙 변위는 궤도 중심 간격 233 mm를 이용한 근삿값이다.",
         color=mute, size=10.4)
fig.savefig(HERE / "pivot.png")
