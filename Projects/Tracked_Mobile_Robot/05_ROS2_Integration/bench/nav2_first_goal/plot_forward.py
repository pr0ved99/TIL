"""Plot route commands and the independent PI hold exercise on separate axes."""
from pathlib import Path
import sys

from matplotlib.font_manager import FontProperties
from plot_live import plt, FONT, TEAL, ORANGE, INK, MUTE, BLUE
from replay_pair_pi import read

BOLD = FontProperties(fname=FONT.get_file().replace("Regular", "Bold"))
GRID = "#d9e2e8"


def render(dest):
    rows = [r for r in read(dest/"targets.csv") if r["case"] == "arrive"]
    trace = [r for r in read(dest/"hold_trace.csv") if r["step"] == "15" and r["target_R"]=="230"]
    times = [int(r["ms"])/1000 for r in rows] + [int(rows[-1]["until"])/1000]
    low = min(rows, key=lambda r: float(r["scaled_R"]))
    assert low["number"]=="169" and low["duration"]=="80"
    fig = plt.figure(figsize=(12, 8.4), facecolor="white")

    def label(x, y, msg, size=11, ink=INK, bold=False, align="left"):
        fig.text(x, y, msg, fontproperties=BOLD if bold else FONT, fontsize=size,
                 color=ink, ha=align, va="center")

    def area(y, height, xlim, ylim, xticks, yticks):
        ax = fig.add_axes([.085, y, .586, height])
        ax.set(xlim=xlim, ylim=ylim, xticks=xticks, yticks=yticks)
        ax.spines["left"].set_visible(False)
        ax.tick_params(length=0, pad=7)
        ax.grid(axis="y", color=GRID, lw=.65)
        ax.set_axisbelow(True)
        return ax

    label(.055, .952, "SENSOR-LINK 103     /     ROOM-02     /     저장된 경로와 PC 모의 계산", 10, TEAL, True)
    label(.053, .889, "왼쪽이 500 CPS로 돌 때 오른쪽은 얼마나 느려져야 할까?", 21, INK, True)
    label(.055, .83, "①  도착 경로의 좌우 목표 속도 (CPS)", 13, INK, True)
    label(.49, .83, "━  왼쪽", 10, TEAL, True)
    label(.585, .83, "━  오른쪽", 10, ORANGE, True)
    ax = area(.565, .216, (0, 13.85), (201, 536), [0, 3, 6, 9, 12, 13.85], [230, 280, 400, 500])
    ax.axhline(280, color=MUTE, lw=1, ls=(0,(4,3)))
    for k, color in [("scaled_L", TEAL), ("scaled_R", ORANGE)]:
        points = [float(r[k]) for r in rows]
        ax.step(times, points+[points[-1]], lw=1.9, color=color, where="post")
    ax.scatter([int(low["ms"])/1000], [float(low["scaled_R"])], s=47, color=ORANGE, zorder=4)
    label(.666, .495, "저장된 명령의 경과 시간 (초)", 10, MUTE, align="right")
    label(.717, .766, "왼쪽 500  /  오른쪽 229.56", 13, ORANGE, True)
    label(.717, .718, "169번째 명령의 목표 속도다.", 11)
    label(.717, .676, "이 명령은 0.08초 동안 유지됐다.", 11)
    label(.717, .612, "오른쪽이 280 CPS 미만인 명령은", 11)
    label(.717, .569, "총 172개 중 8개, 합계 0.630초다.", 11, INK, True)
    label(.055, .448, "②  오른쪽 목표를 500에서 230 CPS로 낮추는 별도 모의시험", 13, INK, True)
    label(.055, .405, "오른쪽 출력 계산값 (%)    ·    0.1초에 15 CPS씩 감속    ·    왼쪽 목표는 500 CPS 유지", 10, MUTE)
    ax = area(.16, .204, (0, 4.65), (5.0, 9.3), [0, 1, 2, 3, 4, 4.6], [5.3, 6, 7, 8, 9])
    ax.axhspan(5.3,6,color="#fdf0e6")
    ax.axhline(6, color=MUTE, ls="--", lw=1.1)
    for kind,color in [("54F",BLUE), ("bothF", ORANGE)]:
        series = [r for r in trace if r["model"]==kind]
        ts = [int(r["ms"])/1000 for r in series]
        outputs = [int(r["next_R"])/10 for r in series]
        ax.plot(ts,outputs, color=color, lw=1.8, marker="o", ms=3.2)
        if kind=="bothF":
            assert series[-1]["in_model"]=="0"
            ax.scatter(ts[-1],outputs[-1],color=color,marker="X",s=90,zorder=5)
    label(.666, .095, "첫 PI 계산 이후 시간 (초)", 10, MUTE, align="right")
    label(.717, .349, "━  양쪽 동시 구동 자료", 12, ORANGE, True)
    label(.717, .304, "1.5초에 오른쪽 출력이 5.7%로", 11)
    label(.717, .264, "측정 범위 6~10%를 벗어나 중단.", 11)
    label(.717, .200, "━  한쪽씩 구동한 자료", 12, BLUE, True)
    label(.717, .157, "5.3~10% 자료로 계산을 마쳤지만", 11)
    label(.717, .116, "동시 구동에서도 유지될지는 미확인.", 11)
    label(.055, .042, "두 그래프는 서로 다른 상황이다. ②는 이미 회전 중인 상태에서 응답 시정수 150 ms, 추가 지연 0 ms를 가정했다.", 10, MUTE)
    fig.savefig(dest/"forward103.pdf")
    fig.savefig(dest/"forward103.png", dpi=115)
    plt.close(fig)


if __name__ == "__main__":
    render(Path(sys.argv[1]))
