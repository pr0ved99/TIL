"""Build the two-page Korean lab note directly from saved measurements and AMCL output."""

import gzip
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
import yaml

here = Path(__file__).resolve().parent
src = here.parent / "2026-12-14_sensor_link_19/run02"
navy, gray, teal, coral, mist = "#102C42", "#486677", "#007D72", "#CC4A16", "#DDE7EB"
plt.rcParams.update(
    {
        "font.family": "Noto Sans CJK JP",
        "font.size": 11,
        "text.color": navy,
        "axes.labelcolor": gray,
        "xtick.color": gray,
        "ytick.color": gray,
        "pdf.fonttype": 3,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": mist,
    }
)


def sheet(num, title, sub):
    fig = plt.figure(figsize=(12, 7.65), dpi=138)
    fig.text(
        0.055,
        0.922,
        f"TMR    /    SENSOR-LINK-20          •          2026.12.14                                  {num}    /    02",
        color=teal,
        weight="bold",
    )
    fig.text(0.055, 0.843, title, fontsize=22, weight="bold")
    fig.text(0.055, 0.789, sub, fontsize=12, color=gray)
    return fig


def note(fig, y, title, detail):
    fig.text(0.055, y, title, color=teal, weight="bold", fontsize=13)
    fig.text(0.257, y, detail, fontsize=12)


def save(fig, name, book):
    fig.savefig(here / name)
    book.savefig(fig)
    plt.close(fig)


with PdfPages(here / "TMR_WiFi_AMCL_ko.pdf") as book:
    with gzip.open(src / "status.ndjson.gz") as f:
        raw = list(map(json.loads, f))
    pc = np.array([r["elapsed_ms"] for r in raw])
    k = np.argmax(np.diff(pc))
    section = slice(k - 3, k + 11)
    esp = np.array([r["status"]["uptime_ms"] for r in raw])
    fig = sheet(
        "01",
        "PC에서 상태가 409 ms 동안 보이지 않은 이유",
        "실물 기록   |   조종 해제 9.92초 뒤에 발생했어. 두 줄 모두 직전 상태를 0 ms로 맞춰 간격만 비교해.",
    )
    ax = fig.add_axes([0.175, 0.565, 0.735, 0.151])
    ax.axvspan(0, 408.83, color="#FFF0E5")
    for y, values, color in [(1, esp, teal), (0, pc, navy)]:
        ax.scatter(values[section] - values[k], np.full(14, y), s=47, c=color, zorder=3)
    ax.axvline(250, ls="--", color=coral)
    ax.text(242, 0.44, "위치 중단 기준  250 ms", ha="right", color=coral, weight="bold")
    ax.annotate(
        "7건이 1 ms에 도착",
        xy=(409, 0),
        xytext=(470, 0.38),
        arrowprops=dict(arrowstyle="->", color=gray),
        color=navy,
    )
    ax.set(
        yticks=[0, 1],
        yticklabels=["PC 처리", "ESP 작성"],
        ylim=(-0.42, 1.44),
        xlim=(-195, 670),
        xlabel="직전 상태에서 지난 시간 (ms)",
    )
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=10)
    fig.text(
        0.055,
        0.421,
        "PC 재현   |   기존 상태 연결 두 개 중 먼저 도착한 메시지를 한 번만 사용",
        weight="bold",
        fontsize=14,
    )
    for x, key, label in [
        (0.056, "direct", "기록기만 지연"),
        (0.36, "browser", "조종 창만 지연"),
        (0.66, "both", "두 연결 모두 지연"),
    ]:
        r = json.loads((here / key / "result.json").read_text())
        color = teal if not r["pose_stop"] else coral
        fig.text(x, 0.355, label, color=gray)
        fig.text(
            x, 0.285, f"{r['max_gap_ms']['combined']:.1f} ms", color=color, fontsize=21, weight="bold"
        )
        fig.text(
            x + 0.146, 0.29, "위치 중단" if r["pose_stop"] else "위치 유지", color=color, weight="bold"
        )
    note(
        fig,
        0.181,
        "최대 공백의 의미",
        "한 경로가 정상이라는 가정에서 얻은 값이야. 세 경우 모두 원본 184개가 남았어.",
    )
    note(
        fig,
        0.113,
        "아직 모르는 것",
        "실제 조종 창의 도착 시각과 무선 지연이 생긴 지점은 다음 정지 시험에서 더 좁혀야 해.",
    )
    fig.text(
        0.055,
        0.043,
        "근거    SENSOR-LINK-19 / run02 / status.ndjson.gz     ·     SENSOR-LINK-20 / dual_replay.py",
        fontsize=9,
        color=gray,
    )
    save(fig, "wifi.png", book)

    fig = sheet(
        "02",
        "저장한 지도에서 Nav2가 같은 경로를 찾을까?",
        "주행 기록 재생   |   지도와 스캔, 차체 움직임을 AMCL에 넣었어. SLAM이 계산한 위치는 결과를 비교할 때만 사용했어.",
    )
    grid = src / "grid"
    cfg = yaml.safe_load((grid / "room.yaml").read_text())
    pix = np.array(Image.open(grid / cfg["image"]))[::-1]
    a, b, _ = cfg["origin"]
    h, w = pix.shape
    step = cfg["resolution"]
    ref = np.loadtxt(src / "poses.csv", delimiter=",", skiprows=1)
    ax = fig.add_axes([0.055, 0.305, 0.431, 0.416])
    ax.set_xlim(-b - h * step, -b)
    ax.set_ylim(a, a + w * step)
    ax.set_aspect("equal")
    ax.set_axisbelow(True)
    ax.set_facecolor(mist)
    for i, row in enumerate(pix.T[:, ::-1]):
        for start in range(len(row)):
            if row[start] == 205 or (start and row[start - 1] == row[start]):
                continue
            end = start + 1
            while end < len(row) and row[end] == row[start]:
                end += 1
            ax.add_patch(
                Rectangle(
                    (-b - h * step + start * step, a + i * step),
                    (end - start) * step,
                    step,
                    facecolor=navy if row[start] == 0 else "white",
                    edgecolor="none",
                    antialiased=False,
                )
            )
    ax.set_xticks([])
    ax.set_yticks([])
    ax.plot(-ref[:, 2], ref[:, 1], lw=3.5, color=teal)
    ax.spines[:].set_visible(False)
    cmp = fig.add_axes([0.558, 0.366, 0.383, 0.312])
    for key, color, label in [("realtime", teal, "출발점 일치"), ("offset", coral, "출발점 변경")]:
        r = np.loadtxt(here / key / "amcl.csv", delimiter=",", skiprows=1)
        if key == "realtime":
            ax.plot(-r[:, 2], r[:, 1], lw=1.75, color=coral, ls="--")
        nearest = np.argmin(abs(r[:, 0, None] - ref[:, 0]), axis=1)
        keep = abs(r[:, 0] - ref[nearest, 0]) <= 1e-6
        error = np.linalg.norm(r[keep, 1:3] - ref[nearest[keep], 1:3], axis=1)
        cmp.scatter(r[keep, 0] - ref[0, 0], error * 100, s=14, color=color, alpha=0.83, label=label)
    cmp.grid(axis="y", color=mist)
    cmp.set_axisbelow(True)
    cmp.set(xlabel="기록 경과 (초)", ylabel="SLAM과의 위치 차이 (cm)", ylim=(-0.6, 27))
    cmp.legend(loc="upper right", frameon=False, fontsize=10)
    fig.text(0.091, 0.271, "실선  SLAM 경로", color=teal, weight="bold")
    fig.text(0.247, 0.271, "점선  AMCL 재생 경로", color=coral, weight="bold")
    fig.text(0.585, 0.271, "같은 스캔 시각 160쌍씩 비교", color=gray)
    note(
        fig,
        0.177,
        "출발점이 같을 때",
        "위치 차이 중앙값 2.27 cm, 95백분위 3.95 cm. 방향 차이 중앙값은 1.00°였어.",
    )
    note(
        fig,
        0.11,
        "출발점을 바꾸면",
        "18 cm, 10 cm, 12°를 더하면 초기 차이가 커져. 위치 차이의 95백분위도 20.09 cm로 올라가.",
    )
    fig.text(
        0.055,
        0.043,
        "같은 주행으로 만든 지도와 경로를 비교했어. 절대 정확도와 다른 날의 위치 복원은 별도 확인이 필요해.",
        fontsize=10,
        color=gray,
    )
    save(fig, "amcl.png", book)
