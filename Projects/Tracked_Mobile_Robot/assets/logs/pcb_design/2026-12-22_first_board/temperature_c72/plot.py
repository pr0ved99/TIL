"""Optional comparison plot from the verified C-72 tables."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties

HERE = Path(__file__).resolve().parent
font = FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
ink, muted, blue, green, amber = "#182e47", "#4b637a", "#2362a2", "#06786b", "#be5723"
with (HERE / "resistors.csv").open() as f:
    checks = [r for r in csv.DictReader(f) if r["role"] == "check"]
with (HERE / "motor.csv").open() as f:
    trials = list(csv.DictReader(f))

fig, (a, b) = plt.subplots(2, 1, figsize=(9.3, 6.6))
fig.subplots_adjust(left=.19, right=.94, hspace=.92, bottom=.125, top=.81)
fig.text(.045, .932, "J5 · J6 온도 환산 검토", fontproperties=font, color=ink, size=18)
fig.text(.045, .879, "저항으로 모사한 온도와 실제 모터에 부착한 센서의 기록을 구분했다.",
         fontproperties=font, color=muted, size=11)
for ax in (a, b):
    ax.spines[:].set_visible(False)
    ax.set_ylim(3.5, -.55)
    ax.tick_params(length=0, pad=6, colors=ink)
    ax.grid(axis="x", color="#e1e9ef", linewidth=.9)
    ax.set_axisbelow(True)
    ax.axvline(0, color="#8193a3", linewidth=1)
a.set_title("저항 대입    |    1초 환산값과 모사 온도의 최대 절대 차이 (°C)", fontsize=12,
            fontproperties=font, loc="left", pad=12, color=ink)
a.set_xlim(0, .113)
a.set_yticks(range(4), [f"{int(r['ohm']):,} Ω   {r['channel']}" for r in checks])
for i, r in enumerate(checks):
    lo, hi = [float(r[k + "_max_abs_c"]) for k in ("nominal", "candidate")]
    a.plot([lo, hi], [i, i], color="#b4c6d3", lw=2)
    for val, color, offset, align in ((lo, blue, -.002, "right"), (hi, amber, .002, "left")):
        a.scatter(val, i, color=color, s=50, zorder=3)
        a.text(val+offset, i, f"{val:.3f}", va="center", ha=align, size=10, color=color)
a.text(0, -.39, "●  기존 10 kΩ", color=blue, transform=a.transAxes, fontproperties=font)
a.text(.22, -.39, "●  9.94 kΩ 한 점으로 보정한 후보", color=amber, transform=a.transAxes, fontproperties=font)
b.set_title("공중 전진    |    구동 전후 10초 평균의 차이 (종료 후 − 시작 전, °C)", fontsize=12,
            fontproperties=font, loc="left", pad=12, color=ink)
b.set_xlim(-.011, .023)
b.set_yticks(range(4), [r["trial"] + ("   왼쪽" if r["side"]=="L" else "   오른쪽") for r in trials],
             fontproperties=font)
for i, r in enumerate(trials):
    for pin, color, dy in (("j5", blue, -.175), ("j6", green, .175)):
        val = float(r["post_minus_pre_" + pin + "_c"])
        b.barh(i+dy, val, .2, color=color)
        b.text(val + (.00045 if val>0 else -.00045), i+dy, f"{val:+.4f}", va="center",
               ha="left" if val>0 else "right", size=9, color=color)
b.text(0, -.39, "■  왼쪽 J5", color=blue, transform=b.transAxes, fontproperties=font)
b.text(.2, -.39, "■  오른쪽 J6", color=green, transform=b.transAxes, fontproperties=font)
b.text(.47, -.39, "소수 자릿수는 재계산용이며 센서 정확도는 미확인", color=muted,
       transform=b.transAxes, fontproperties=font, size=9)
fig.savefig(HERE / "comparison.png", dpi=145)
