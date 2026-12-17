"""Render the offline PI replay and distinguish demand from simulated response."""
import csv
from pathlib import Path
import sys

from plot_live import plt, FONT, INK, MUTE, TEAL, ORANGE, BLUE

GRAY = "#637385"
GRID = "#D7E0E7"


def render(root):
    def read(name):
        with (root/name).open(newline="") as f:
            return [r for r in csv.DictReader(f) if r["route"] == "arrive"]

    rows = read("targets.csv")
    pi = [r for r in read("windows.csv") if r["mode"] == "PI"]
    score = read("scores.csv")
    time = [int(r["ms"])/1000 for r in rows]
    stop = next(t for r, t in zip(rows, time) if r["before_stop"] == "0")
    low = min(min(float(r["scaled_L"]), float(r["scaled_R"])) for r in rows)
    fig = plt.figure(figsize=(12, 8.5), facecolor="white")

    def label(x, y, msg, size=11, color=INK, **kw):
        fig.text(x, y, msg, fontproperties=FONT, fontsize=size, color=color, **kw)

    def axes(rect):
        ax = fig.add_axes(rect)
        ax.grid(axis="y", color=GRID, linewidth=0.65)
        ax.set_axisbelow(True)
        ax.tick_params(length=0, pad=6)
        return ax

    label(.065, .945, "SENSOR-LINK  95      /      ROOM-02     ·     PC 명령 재생     /     2026.12.17", 10, TEAL)
    label(.063, .882, "회전할 때는 두 궤도의 목표 속도가 다르다", 23)
    label(.065, .839, "빠른 쪽을 320 CPS에 맞춰 두 목표를 같은 비율로 줄였다. 느린 쪽이 280 CPS 아래로 내려가면 모의 출력을 껐다.", 12, MUTE)
    label(.065, .779, "01    도착 경로의 좌우 목표 속도   (CPS)", 13)
    label(.742, .779, "━  왼쪽 목표", 10, BLUE)
    label(.858, .779, "━  오른쪽 목표", 10, ORANGE)
    top = axes([.084, .53, .86, .215])
    top.set(xlim=(0, 14), ylim=(120, 340), yticks=[140, 200, 240, 280, 320])
    top.axvspan(stop, 14, color="#F2F4F7", zorder=-1)
    top.axhline(280, color=GRAY, linestyle=":", linewidth=1.25)
    for side, color in (("L", BLUE), ("R", ORANGE)):
        top.plot(time, [float(r["scaled_"+side]) for r in rows], color=color, lw=1.75)
    top.axvline(stop, color=INK, linewidth=1.25, linestyle="--")
    top.scatter([stop], [float(next(r["scaled_L"] for r in rows if not int(r["before_stop"])))],
                color=INK, zorder=3, s=23)
    top.text(.20, 260, "기존 메뉴 하한 280", color=GRAY, fontproperties=FONT, fontsize=10)
    top.text(stop+.18, 165, f"{stop:.3f}초에 중단\n이후는 요청값만 표시", color=INK, fontproperties=FONT, fontsize=10)
    top.text(13.95, low-18, f"최저 {low:.1f}", ha="right", color=ORANGE, fontproperties=FONT, fontsize=10)
    label(.084, .465, "시작 후 경과 시간 (초)", 9, MUTE)
    label(.065, .405, "02    두 궤도의 속도 차이   (오른쪽 − 왼쪽, CPS)", 12)
    label(.679, .405, "03    궤도별 평균 절대 오차   (CPS)", 12)
    delta = axes([.084, .175, .54, .18])
    delta.set(xlim=(0, 8), xticks=range(0, 9), ylim=(-50, 55), yticks=[-40,-20,0,20,40])
    delta.axhline(0, color=MUTE, lw=.9)
    x = [int(r["ms"])/1000 for r in pi[1:]]
    for key, data, color, style in (("goal", pi[:-1], INK, "-"), ("measured", pi[1:], TEAL, "--")):
        delta.step(x, [int(r[key+"_R"])-int(r[key+"_L"]) for r in data], where="pre",
                   color=color, linewidth=1.6, linestyle=style)
    label(.084, .112, "경과 시간 (초)", 9, MUTE)
    label(.29, .112, "━  목표 차이", 10)
    label(.426, .112, "┄  PI 모의 응답", 10, TEAL)
    bar = axes([.72, .175, .215, .18])
    bar.set(xlim=(0, 18.9), xticks=[], yticks=[0,1,2], yticklabels=[r["mode"] for r in score])
    bar.invert_yaxis()
    bar.grid(False)
    bar.spines["bottom"].set_visible(False)
    for i, (r, color) in enumerate(zip(score, (GRAY, BLUE, TEAL))):
        val = float(r["mean_abs_error"])
        bar.barh(i, val, height=.48, color=color)
        bar.text(val+.45, i, f"{val:.2f}", color=INK, va="center", fontsize=11)
    label(.689, .112, f'중단 전 100 ms 구간 {score[0]["windows"]}개 비교', 10, MUTE)
    label(.065, .043, "89회차 명령과 66회차 공중 모터 모델을 사용했다. 이미 회전 중인 상태를 가정했고, 실제 차체 이동과 목표 도착은 평가하지 않았다.", 10, MUTE)
    fig.savefig(root/"pair_pi_95_ko.pdf", metadata={"CreationDate":None})
    plt.close(fig)


if __name__ == "__main__":
    render(Path(sys.argv[1]))
