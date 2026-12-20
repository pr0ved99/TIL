"""Plot measured encoder speeds and fixed-input PWM comparisons separately."""
import csv
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties

HERE = Path(__file__).resolve().parent
fonts = [FontProperties(fname=f"/usr/share/fonts/opentype/noto/NotoSansCJK-{w}.ttc")
         for w in ("Regular", "Bold")]
ink, muted, teal, amber, rule = "#152F43", "#455F71", "#006C76", "#B94411", "#D8E4E9"
sites, names = ("air", "marble", "carpet"), ("공중", "대리석", "카펫")


def late_rows(name):
    with (HERE / name).open() as f:
        return [p for p in csv.DictReader(f) if p["window"] == "late"]


runs = late_rows("runs.csv")
observed = {p["surface"]: p for p in late_rows("windows.csv")}
cases = {(p["surface"], p["case"]): float(p["delta_pm"]) for p in late_rows("alternatives.csv")}
fig = plt.figure(figsize=(12, 8.4), facecolor="white")


def label(x, y, text, size=11, color=ink, bold=False):
    fig.text(x, y, text, fontsize=size, fontproperties=fonts[bold], color=color)


def axis(bounds, ticks, xmax, xmin=0):
    ax = fig.add_axes(bounds)
    ax.set(xlim=(xmin, xmax), ylim=(-0.6, 2.6), yticks=[], xticks=ticks)
    ax.tick_params(length=0, colors=muted, labelsize=9)
    ax.spines[:].set_visible(False)
    ax.grid(axis="x", color=rule, lw=0.8)
    ax.set_axisbelow(True)
    return ax


label(.055, .947, "TRACKED MOBILE ROBOT     /     SENSOR-LINK 138      •      2026.12.20", 10, muted, True)
label(.055, .881, "카펫에서는 주행 후반에도 목표보다 평균 19.75 CPS 느렸다", 21, ink, True)
label(.055, .831, "양쪽 전진 400 CPS  ·  5초 완료 17건  ·  마지막으로 관측한 3초를 비교했다.", 11, muted)
label(.055, .754, "실측 속도  /  CPS", 14, ink, True)
label(.252, .754, "점은 한 번의 좌우 평균    |    점선은 목표 400", 10, muted)
label(.636, .754, "누적 보정 상한", 12, ink, True)
label(.807, .754, "최종 출력 상한", 12, ink, True)
ax = axis([.17, .513, .375, .195], range(370, 406, 5), 405, 370)
ax.axvline(400, color=ink, linestyle="--", lw=1.2)
for i, (site, name) in enumerate(zip(sites, names)):
    p = observed[site]
    group = [r for r in runs if r["surface"] == site]
    means = [mean(float(t["cps"]) for t in group[k:k+2]) for k in range(0,len(group),2)]
    y = .513 + .195*(2.6-i)/3.2 - .007
    color = amber if i == 2 else teal
    label(.055, y, f"{name}   {len(means)}건", 11, ink, True)
    ax.hlines(2-i, min(means), max(means), color=color, alpha=.5, lw=2)
    ax.scatter(means, [2-i+(k-(len(means)-1)/2)*.087 for k in range(len(means))],
               s=49, color=color, edgecolors="white", linewidths=.75, zorder=3)
    label(.554, y, f"{float(p['cps']):.2f}", 11, color, True)
    for x, key in ((.636, "i_max"), (.807, "pwm_max")):
        count, total = int(p[key]), int(p["n"])
        label(x, y, f"{count} / {total}   ({count/total:.1%})", 10.5, color, i == 2)
label(.055, .445, "누적 보정 상한은 +10‰로 계산해 복원했다. 최종 출력 상한은 PWM 100‰(10%)다. 횟수는 좌우를 따로 셌다.", 10, muted)
label(.055, .372, "PC 재계산  /  기존 출력 대비 평균 PWM 증가량 (‰)", 14, ink, True)
label(.606, .372, "■  기본 출력 +2‰", 10.5, muted, True)
label(.782, .372, "■  누적 상한 +2‰", 10.5, teal, True)
ax = axis([.17, .124, .748, .209], [0,.5,1,1.5,2], 2.23)
for i, (site, name) in enumerate(zip(sites, names)):
    label(.055, .124+.209*(2.6-i)/3.2-.007, name, 11, ink, True)
    for key, offset, color in (("ff+2", .17, muted), ("i+2", -.17, teal)):
        val = cases[site, key]
        ax.barh(2-i+offset, val, height=.25, color=color)
        ax.text(val+.024, 2-i+offset, f"+{val:.2f}", va="center", color=color, fontsize=9, weight="bold")
label(.055, .044, "같은 엔코더 기록을 넣어 계산한 출력이다. 새 설정에서 실제 속도와 멈추는 시점이 어떻게 바뀔지는 실측해야 한다.", 10, muted)
fig.savefig(HERE/"carpet138.pdf", metadata={"CreationDate": None})
fig.savefig(HERE/"carpet138.png", dpi=140)
