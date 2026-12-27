"""C-84 PC-only example. Keep recorded USB bytes intact and alter a short copy in memory."""
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "air_right_c68/usb"
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from monitor_c46 import Monitor, page


def example():
    monitor, rows = Monitor(), []
    times = (SOURCE / "rx.time").read_text().splitlines()[1:-1]
    raw = (SOURCE / "raw.bin").read_bytes().splitlines(True)
    for timing, line in zip(times, raw, strict=True):
        if line.startswith(b"TEMP_AVG,"):
            seq = int(line.split(b",")[1].split(b"=")[1])
            if seq in (20, 30, 40):
                line = re.sub(rb"pc2_x100=\d+", b"pc2_x100=409207", line)
            if seq in (60, 70, 80):
                continue
        row = monitor.usb(timing.split()[0], line)
        if row:
            rows.append(row)
            if len(rows) == 90:
                break
    assert [r["seq"] for r in rows] == list(range(1, 91))
    assert [r["seq"] for r in rows if "temp_ms" in r] == [10, 20, 30, 40, 50, 90]
    assert all(rows[i]["j5_status"] == "outside_rt_table" and rows[i]["j6_status"] == "ok"
               for i in (19, 29, 39))
    assert monitor.issues == 3 and monitor.problem == "missing temperature"
    html = page(rows).replace("궤도 로봇 · 센서 모니터", "C-84 · 온도 이상과 복구 모의")
    html = html.replace("저장 기록 · C-84", "C-84 · PC 모의").replace("sensor-c46.csv", "simulation-c84.csv")
    html = html.replace("<main>", """<main>
<article style="margin-bottom:14px">
 <h2>온도 갱신 중단과 복구 모의</h2>
 <p>C-68의 첫 90개 USB 표본에서 J5 평균 3개를 바꾸고 양쪽 평균 3쌍을 생략했어. 아래 버튼으로 각 시점의 온도 칸과 그래프를 비교해 봐.</p>
 <div class="tools" style="margin-top:10px">
 <button onclick="jump(9)">10 · 정상</button><button onclick="jump(19)">20 · J5 범위 밖</button>
 <button onclick="jump(39)">40 · J5만 3초 경과</button><button onclick="jump(49)">50 · J5 복구</button>
 <button onclick="jump(59)">60 · 평균 누락</button><button onclick="jump(79)">80 · 양쪽 3초 경과</button>
 <button onclick="jump(89)">90 · 양쪽 복구</button>
 </div>
</article>""")
    return html.replace("</script>", '$("sensor").selectedIndex=2;jump(39);\n</script>')


if __name__ == "__main__":
    path = HERE / "simulation.html"
    result = example()
    if sys.argv[1:] == ["--write"]:
        path.write_text(result, encoding="utf-8")
    elif sys.argv[1:]:
        sys.exit("usage: python3 -B simulate.py [--write]")
    if path.read_text(encoding="utf-8") != result:
        sys.exit("C-84 simulation.html differs from current example")
    print("C-84 PC simulation verified: 90 USB rows, 3 out-of-range J5, 3 missing averages")
