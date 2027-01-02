"""Compare two stationary captures in the same map using each run's first 12 scans."""
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D
import numpy as np

from check import HERE, SEED, Room, compose, held_points, initialize, sensor_bag


def panel(ax, room, folder, label):
    _, odom, clouds, _, _ = sensor_bag(folder/"bag")
    seed = initialize(room, odom[:SEED], clouds[:SEED])[0][1]
    xy = held_points(odom, clouds, seed)
    close = room.tree.query(xy)[0] <= .1
    cells = np.select([room.grid == 0, room.grid == 254], [0, 2], default=1)
    x, y = room.origin
    h, w = np.array(room.grid.shape)*room.step
    ax.imshow(cells, origin="lower", extent=(x, x+w, y, y+h), interpolation="nearest",
              cmap=ListedColormap([INK, "#e2eaf1", "#fbfcfd"]))
    ax.axhline(0, color="#97a9bd", lw=.9, ls="--")
    ax.text(x+.09, .06, "y = 0", color="#506479", fontsize=9)
    for mask, col in ((close, TEAL), (~close, ORANGE)):
        ax.scatter(*xy[mask].T, color=col, s=3, lw=0)
    px, py, a = compose(seed, odom[SEED])
    ax.plot(px, py, "o", ms=8, color=BLUE)
    ax.arrow(px, py, .28*np.cos(a), .28*np.sin(a), width=.022, head_width=.115, color=BLUE)
    ax.set(xlim=(x, x+w), ylim=(y, y+h+.45))
    ax.axis("off")
    ax.set_title(f"{label}     ·     10 cm 이내 {100*close.mean():.2f}%", fontsize=13, pad=11, weight="bold")
    ax.text(.5, -.07, f"평가 스캔 {len(clouds)-SEED}개    ·    {close.sum():,} / {len(xy):,}점",
            transform=ax.transAxes, ha="center", color="#425f78")


if __name__ == "__main__":
    INK, TEAL, ORANGE, BLUE = "#162f47", "#008879", "#cd4514", "#2855bd"
    plt.rcParams.update({"font.family": "Noto Sans CJK JP", "text.color": INK,
                         "axes.titlecolor": INK, "font.size": 11})
    fig = plt.figure(figsize=(10.5, 7.4), facecolor="white")
    fig.text(.057, .925, "ROOM-02   /   시간대별 라이다 반사점과 지도", fontsize=18, weight="bold")
    fig.text(.057, .874, "처음 12개 스캔으로 위치를 찾은 뒤 남은 반사점에서 가장 가까운 점유 칸 중심까지의 거리를 비교했다.",
             color="#425f78")
    room = Room()
    panel(fig.add_axes([.045, .19, .435, .595]), room, HERE.with_name("2027-01-02_room02_stationary"), "19:31")
    panel(fig.add_axes([.52, .19, .435, .595]), room, HERE, "20:10")
    legend = [(TEAL, "10 cm 이내"), (ORANGE, "10 cm 초과"), (BLUE, "로봇 추정 위치")]
    fig.legend(handles=[Line2D([], [], color=c, marker="o", ls="", label=k) for c, k in legend],
               loc="lower center", bbox_to_anchor=(.5, .028), frameon=False, ncol=3)
    fig.savefig(HERE/"compare.png", dpi=125)
    plt.close(fig)
