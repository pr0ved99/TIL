"""Plot a local ROOM-02 preview, keeping planned and measured quantities distinct."""
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.colors import ListedColormap
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"room_localization"))
from room_data import Room, require


def plot(folder):
    data = json.loads((folder/"preview.json").read_text())
    room = Room()
    require(data["map_sha256"] == room.digest and data["mode"] == "PC_ONLY"
            and data["status"] == "CANCELED", "expected completed ROOM-02 preview")
    pos, target = data["pose_xy_yaw_deg"][:2], data["goal_xy_yaw_deg"][:2]
    scan, path = np.array(data["scan_xy"]), np.array(data["path_xy"])
    x, y = room.origin
    height, width = np.array(room.grid.shape)*room.step
    times = [s["offset_ns"]/1e6 for s in data["sets"]]
    fields = [dict(kv.split("=") for kv in s["frame"].split(",")[2:]) for s in data["sets"]]
    ink, teal, amber = "#172f47", "#007568", "#b95008"
    plt.rcParams.update({"font.family": "Noto Sans CJK JP", "text.color": ink, "font.size": 11,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": "#b6c5d1", "xtick.color": ink, "ytick.color": ink})
    fig = plt.figure(figsize=(11.6, 6.1), facecolor="white")
    system = data.get("clock") == "system"
    source = "정지 센서 입력  ·  PC 시계" if system else f'{data["bag"]}     ·     PC 재생'
    fig.text(.048, .912, "ROOM-02   /   정지 상태에서 계산한 Nav2 경로와 좌우 목표 속도",
             fontsize=17, weight="bold")
    fig.text(.048, .852, f"{source}     ·     로봇 주행 명령 송신 없음", color="#456079")
    left = fig.add_axes([.044, .159, .392, .641])
    grid = np.select([room.grid == 0, room.grid == 254], [0, 2], default=1)
    left.imshow(grid, origin="lower", interpolation="nearest", extent=(x, x+width, y, y+height),
                cmap=ListedColormap([ink, "#e0e8ef", "#f9fbfd"]))
    left.scatter(*scan.T, c="#00c5b4", s=7, label="C1 반사점", linewidths=0)
    left.plot(*path.T, color=amber, lw=2.6, label="계획 경로")
    for pt, label, color, offset in [(pos, "출발", teal, (-8, 15)), (target, "목표", amber, (9, -24))]:
        left.scatter(*pt, c=color, s=64, edgecolors="white", zorder=4)
        left.annotate(label, pt, xytext=offset, textcoords="offset points", ha="center",
                      bbox=dict(boxstyle="round,pad=.2", fc="white", ec="none", alpha=.95))
    left.axis("off")
    left.legend(frameon=False, loc="upper center", bbox_to_anchor=(.5, -.01), ncol=2)
    fig.text(.475, .743, f'출발점에서 목표점까지 직선 {data["distance_m"]*100:.1f} cm', weight="bold", fontsize=14)
    fig.text(.475, .684, f'경로점 {len(path)}개    ·    속도 명령 {len(times)}개 생성 후 목표 취소', color="#456079")
    right = fig.add_axes([.527, .284, .409, .30])
    for key, label, color, marker in [("l", "왼쪽", teal, "o"), ("r", "오른쪽", amber, "s")]:
        right.plot(times, [int(v[key]) for v in fields], marker=marker, label=label, color=color, ms=5)
    right.legend(frameon=False, ncol=2, loc="upper right", bbox_to_anchor=(1.04, 1.32))
    right.set_ylabel("목표 CPS")
    right.set_xlabel("목표 승인 후 시간 (ms)")
    right.set_xlim(left=0)
    right.grid(axis="y", color="#d9e2e9")
    fig.text(.475, .111, "선은 Nav2 계획이고 그래프는 좌우 궤도에 보낼 목표값이다.", color="#456079")
    fig.text(.475, .063, "실제 주행 거리나 도착 여부는 이 정지 기록으로 판정할 수 없다.", color="#456079")
    fig.savefig(folder/"preview.png", dpi=144)
    plt.close(fig)


if __name__ == "__main__":
    plot(Path(sys.argv[1]))
