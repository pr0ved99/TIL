"""Optional plot of the three reference choices in comparison.csv."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties

HERE = Path(__file__).resolve().parent
with (HERE / "comparison.csv").open() as source:
    rows = list(csv.DictReader(source))
trials = list(dict.fromkeys(r["trial"] for r in rows))
font = FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
ink = "#172c47"
fig, axes = plt.subplots(1, 2, figsize=(10, 4.8), sharex=True)
fig.subplots_adjust(left=.125, right=.969, bottom=.194, top=.67, wspace=.18)
fig.text(.03, .90, "같은 전류 센서 기록도 기준 전압에 따라 다르게 읽힌다", color=ink,
         fontproperties=font, weight="bold", size=17)
fig.text(.03, .830, "공중 단측 전진 9%  ·  구동 중 100ms 평균 49개  ·  단위 mA",
         fontproperties=font, color="#49617c", size=11)
series = [("using_C36_mA", "#24569e", "s", "장착 후 USB 단독 (C-36)"),
          ("delta_mA", "#00766b", "o", "같은 회차 구동 직전"),
          ("using_nominal_mA", "#bd571a", "^", "공칭 1.650 V")]
for i, ax in enumerate(axes):
    ax.set_title(["구동한 쪽", "구동하지 않은 쪽"][i], loc="left", fontproperties=font,
                 color=ink, size=13, weight="bold", pad=10)
    ax.spines[:].set_visible(False)
    ax.set(xlim=(-100, 400), ylim=(3.5, -.55), xticks=range(-100, 401, 100))
    ax.tick_params(length=0, colors=ink, pad=8)
    ax.set_yticks(range(4), trials if i == 0 else [""]*4)
    ax.grid(axis="x", color="#dee7ef", linewidth=.8)
    ax.axvline(0, color="#7891a8", linewidth=1.1)
    for y, trial in enumerate(trials):
        row, = (r for r in rows if r["trial"] == trial and
                (r["channel"] == {"L": "J3", "R": "J4"}[r["side"]]) == (i == 0))
        ax.plot([float(row[s[0]]) for s in series[::2]], [y, y], lw=2, color="#becbd8")
        for key, color, marker, label in series:
            x = float(row[key])
            ax.scatter(x, y, color=color, marker=marker, s=60, zorder=3, label=label if y == 0 else None)
            if key == "delta_mA":
                ax.text(x, y-.20, f"{x:+.1f}", color=color, ha="center", weight="bold", size=10,
                        bbox=dict(facecolor="white", edgecolor="none", pad=0.8))
fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=3, frameon=False,
           bbox_to_anchor=(.5, .012), prop=font, labelcolor=ink)
fig.savefig(HERE / "baselines.png", dpi=150)
