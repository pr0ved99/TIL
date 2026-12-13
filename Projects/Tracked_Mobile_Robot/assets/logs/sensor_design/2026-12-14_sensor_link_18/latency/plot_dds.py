"""Show paired PC replay peaks and the difference between publishing and delivery."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties


here = Path(__file__).resolve().parent / "dds"
runs = json.loads((here / "results.json").read_text())
navy, teal, orange, grey = "#15324b", "#007f7b", "#b84413", "#4a6578"
fig = plt.figure(figsize=(10.6, 5.45), facecolor="white", dpi=135)


def font(size, bold=False):
    weight = "Bold" if bold else "Regular"
    return FontProperties(fname=f"/usr/share/fonts/opentype/noto/NotoSansCJK-{weight}.ttc", size=size)


def label(x, y, s, size=11, c=navy, bold=False):
    fig.text(x, y, s, fontproperties=font(size, bold), color=c, va="top")


label(.04, .955, "TMR     /     SENSOR-LINK-18     ·     PC 단독 재생     /     25초씩 3회", 11, teal, True)
label(.04, .885, "PC 내부 통신을 로컬 UDP로 바꾸자 세 번 모두 끝까지 수신했다", 18, navy, True)
label(.04, .786, "같은 상태 417개를 준비하고 약 1초마다 임시 노드를 추가했다. 막대는 회차별 최댓값이다.", 11, grey)
keys = ["def_ch1", "def_ch2", "def_ch3", "udp_ch1", "udp_ch2", "udp_ch3b"]
for col, title in enumerate(["발행 함수에서 보낸 시간", "기록기에 위치가 들어온 간격"]):
    x = (.16, .595)[col]
    label(x, .695, title + "  (ms)", 12, navy, True)
    ax = fig.add_axes([x, .248, .374, .372])
    ax.set_xlim(0, 468)
    ax.set_ylim(-.55, 5.95)
    ax.axis("off")
    for i, key in enumerate(keys):
        row = runs[key]
        value = row["max_odom_receipt_gap_ms"] if col else row["longest_publish"]["duration_ms"]
        y, color = (5.45-i if i<3 else 5-i), (orange if i<3 else teal)
        ax.barh(y, value, height=.49, color=color)
        ax.plot(value, y, marker="o", color=color, markersize=3)
        ax.text(value+10, y, f"{value:.2f}", color=color, va="center", fontproperties=font(10, True))
        if not col:
            ax.text(-12, y, ("기본" if i<3 else "로컬 UDP")+f"   {i%3+1}", ha="right", va="center",
                    color=navy, fontproperties=font(10))
    ax.axvline(0, color="#cad5de", lw=.8)
    ax.axhline(2.72, color="#e1e8ee", lw=1)
label(.04, .191, "기본 설정   261 · 161 · 261개 수신", 12, orange, True)
label(.50, .191, "로컬 UDP   매회 417개 수신, EKF 30 Hz", 12, teal, True)
label(.04, .103, "250 ms 중단 기준은 센서 갱신에 적용된다. 실물 Wi-Fi 구간과 모터 명령 지연은 이 비교에 포함하지 않았다.", 10, grey)
fig.savefig(here / "comparison.png")
