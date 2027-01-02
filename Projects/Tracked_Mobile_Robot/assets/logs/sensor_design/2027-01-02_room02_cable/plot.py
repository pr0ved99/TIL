"""Compare the same portion of the global costmaps before accepting the PC goals."""
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Circle
import numpy as np

from verify import BASE, PREVIOUS, Room, read


def draw():
    ink, muted, teal, red = "#15344a", "#496577", "#007664", "#bc441a"
    plt.rcParams.update({"font.family": "Noto Sans CJK JP", "text.color": ink,
                         "font.size": 10, "axes.edgecolor": "#aac1cd", "xtick.color": muted,
                         "ytick.color": muted, "axes.titlecolor": ink})
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.1))
    fig.subplots_adjust(left=.058, right=.976, bottom=.218, top=.765, wspace=.16)
    fig.text(.05, .9, "USB선을 옮긴 뒤 같은 목표까지 경로가 생겼다", weight="bold", fontsize=18)
    fig.text(.05, .835, "ROOM-02  /  정지 기록을 PC에서 재생한 전역 비용 지도   ·   5 cm 격자   ·   차체 중심의 점선 원은 계획 반경 23 cm",
             color=muted, fontsize=11)
    for ax, root, filename, title in zip(
            axes, (PREVIOUS/"2010", BASE), ("aborted.json", "preview.json"),
            ("20시 10분    |    USB선 고정 전", "21시 55분    |    USB선 고정 후")):
        data = read(root/"c1"/filename)
        with np.load(root/"c1/before.npz") as current, np.load(root/"static/before.npz") as base:
            grid, ref = current["global"], base["global"]
        # Keep lethal cells distinct from inflated costs and unknown space.
        category = np.select([(grid == 254) & (ref < 254), grid == 254, grid == 255,
                              grid == 253, grid > 0], [5, 4, 3, 2, 1], default=0)
        room = Room()
        x0, y0 = room.origin
        h, w = np.array(grid.shape)*room.step
        colors = ListedColormap(["#f7fbfc", "#e1edf2", "#b6ccd8", "#e0e2e4", ink, red])
        ax.imshow(category, origin="lower", cmap=colors, interpolation="nearest",
                  vmin=0, vmax=5, extent=(x0, x0+w, y0, y0+h))
        x, y = data["pose_xy_yaw_deg"][:2]
        gx, gy = data["goal_xy_yaw_deg"][:2]
        ax.add_patch(Circle((x, y), .23, ec=ink, fill=False, lw=1.6, ls="--"))
        ax.scatter([x, gx], [y, gy], c=[ink, teal], s=72, ec="white", zorder=4)
        ax.text(x, y+.05, "출발", ha="center", weight="bold")
        ax.text(gx, gy+.05, "목표", ha="center", weight="bold", color=teal)
        if data["path_xy"]:
            ax.plot(*np.array(data["path_xy"]).T, lw=2.6, color=teal)
            ax.text(.55, -.16, f'경로점 {len(data["path_xy"])}개', color=teal, weight="bold")
        else:
            cells = room.origin+(np.argwhere((category == 5))[:, ::-1]+.5)*room.step
            pt, = cells[np.linalg.norm(cells-[x, y], axis=1) < .23]
            ax.annotate("반경 안에 장애물 1칸", pt, (.5, -.16), color=red, weight="bold",
                        arrowprops=dict(arrowstyle="->", color=red, lw=1.6))
        loc = np.floor(([x, y]-room.origin)/room.step).astype(int)
        ax.set_title(f"{title}    ·    출발 비용 {grid[tuple(loc[::-1])]}", loc="left", weight="bold", pad=12)
        ax.set(xlim=(-.16, 1.04), ylim=(-.31, .48), aspect="equal")
    fig.text(.055, .107, "주황색은 라이다가 추가한 장애물 칸, 남색은 기존 장애물 칸, 초록 선은 계산된 경로다. 축 단위는 m다.", color=muted)
    fig.text(.055, .055, "두 경우 모두 장애물 거리 하한을 0 m로 유지했다. 로봇에 속도 명령을 보내지 않았다.", color=muted)
    fig.savefig(BASE/"comparison.png", dpi=125)
    plt.close(fig)


if __name__ == "__main__":
    draw()
