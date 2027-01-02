"""Plot the recorded 20:10 costs and the two independent sets of masked scan points."""

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, Rectangle
import numpy as np

from check import HERE, Room, close_returns, load

INK, MUTED = "#152f47", "#496477"
TEAL, RED, BLUE = "#008478", "#cb481b", "#274ab4"


def main():
    plt.rcParams.update({"font.family": "Noto Sans CJK JP", "text.color": INK,
                         "axes.titlecolor": INK, "axes.labelcolor": MUTED, "font.size": 10,
                         "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": "#c5d4de"})
    fig = plt.figure(figsize=(12, 6.7), facecolor="white")
    fig.text(.046, .916, "ROOM-02   /   라이다를 반영하자 출발 위치가 막혔다", fontsize=18, weight="bold")
    fig.text(.046, .858, "정지 기록 두 건을 PC에서 재생했다. 경로는 기존 지도에서 계산했고 실제 주행은 없었다.",
             color=MUTED, fontsize=11)
    room = Room()
    old, base = load("2010", "static")
    new, maps = load("2010", "c1")
    px, py, yaw = new["pose_xy_yaw_deg"]
    grid, ref = maps["global"], base["global"]
    added = (grid == 254) & (ref < 254)
    color = np.full(grid.shape, "#eff5f7", dtype="U7")
    color[grid > 0] = "#d8e7ee"
    color[grid >= 253] = "#a8bbc9"
    color[ref == 254] = INK
    color[added] = RED
    rgb = np.zeros((*grid.shape, 3))
    for c in np.unique(color):
        rgb[color == c] = matplotlib.colors.to_rgb(c)
    ax = fig.add_axes([.05, .198, .416, .535])
    ax.set_title("20시 10분   ·   전역 비용 지도", loc="left", fontsize=13, weight="bold", pad=10)
    x, y = room.origin
    h, w = room.step*np.array(room.grid.shape)
    ax.imshow(rgb, origin="lower", extent=(x, x+w, y, y+h), interpolation="nearest")
    ax.plot(*np.array(old["path_xy"]).T, color=TEAL, lw=2.8, ls="--")
    ax.scatter(*old["goal_xy_yaw_deg"][:2], s=60, c=TEAL, edgecolor="white", zorder=4)
    ax.text(.82, .14, "목표", weight="bold")
    ax.scatter(px, py, s=65, c=BLUE, edgecolor="white", zorder=5)
    ax.text(px-.15, py+.29, "출발", weight="bold")
    ax.add_patch(Circle((px, py), .23, ec=BLUE, lw=1.5, fill=False))
    ax.set(xlim=(-.64, 1.71), ylim=(-1.3, .66))
    ax.set_xticks([])
    ax.set_yticks([])
    keys = [Line2D([], [], marker="s", color=RED, ls="", label=f"새 장애물 {added.sum()}칸"),
            Line2D([], [], color=TEAL, ls="--", label="기존 경로"),
            Line2D([], [], marker="o", color=BLUE, fillstyle="none", ls="", label="계획 반경")]
    ax.legend(handles=keys, loc="upper center", bbox_to_anchor=(.5, -.028), ncol=3,
              frameon=False, handlelength=1.4, columnspacing=1.3)
    right = fig.add_axes([.535, .198, .42, .535])
    right.set_title("차체 중심 기준   ·   진행 방향은 위쪽", loc="left", fontsize=13, weight="bold", pad=10)
    right.add_patch(Circle((0, 0), 23, fill=False, ec=BLUE, ls="--", lw=1.6))
    right.add_patch(Rectangle((-13.4, -13.5), 26.8, 27, fc="#e6eff4", ec="#63819b"))
    right.arrow(0, 1.5, 0, 8, width=.45, head_width=2.8, color=INK)
    right.text(0, -3.6, "차체 제외 영역", ha="center", weight="bold")
    right.text(0, -7, "폭 26.8 cm", ha="center", color=MUTED)
    right.text(0, -19, "계획 반경 23 cm", ha="center", color=BLUE)
    for key, shape, col in (("1931", "o", TEAL), ("2010", "x", RED)):
        doc, _ = load(key, "c1")
        points, _ = close_returns(key, doc["accepted_at"]["scan_ns"])
        right.scatter(-100*points[:, 1], 100*points[:, 0], s=25, marker=shape, color=col,
                      alpha=.8, label=key[:2]+"시 "+key[2:]+"분", zorder=5)
    right.annotate("오른쪽 약 16 cm", (16, 7), (22, 17.5), ha="center", color=RED,
                   arrowprops=dict(arrowstyle="->", color=RED, lw=1.4))
    right.set(xlim=(-28, 32), ylim=(-25, 25), aspect="equal")
    right.set_xticks([-20, -10, 0, 10, 20, 30])
    right.set_yticks([-20, -10, 0, 10, 20])
    right.grid(color="#e5ebee", lw=.6)
    right.set_axisbelow(True)
    right.legend(loc="upper center", bbox_to_anchor=(.5, -.052), ncol=2, frameon=False)
    fig.text(.046, .048, "왼쪽은 5 cm 격자 일부다. 오른쪽은 초기 12장을 제외하고 목표 승인까지 잡힌 반경 23 cm 안쪽의 점이다. 단위는 cm다.",
             color=MUTED)
    fig.savefig(HERE/"comparison.png", dpi=132)
    plt.close(fig)


if __name__ == "__main__":
    main()
