"""Compare both pairs of audited 60 cm simulations. Read local traces only."""
import json
import math

from analyze_nav2_session import HERE, TRAVEL, comparison


def curve(folder, row, color, dashed):
    world = json.loads((folder/"world.json").read_text())
    start = json.loads((folder/"session.json").read_text())["accepted_ns"]/1e9
    mm = 0.
    points = []
    for prev, now in zip(world, world[1:]):
        mm += 1000 * math.dist(prev[1:3], now[1:3])
        seconds = now[0] - start
        if 0 <= seconds <= 18 and (not points or seconds >= points[-1][0] + .05):
            points.append((seconds, mm))
    path = " ".join(f"{64+t*46:.2f},{302-y*.42:.2f}" for t,y in points)
    x = 64 + row["off_ms"]*.046
    y = 302 - row["distance_mm"]*.42
    dash = ' stroke-dasharray="8 4"' if dashed else ""
    return (f'<polyline points="{path}" stroke="{color}" fill="none" stroke-width="3"{dash}/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{color}"/>'
            f'<text x="{x+9:.1f}" y="{y + (23 if dashed else -12):.1f}" fill="{color}">{row["off_ms"]/1000:.3f}초</text>')


def panel(sub, title):
    old = comparison(HERE/sub)["distance"]
    new = comparison(TRAVEL/sub, travel=True)["travel"]
    layers, rows = [], []
    for mm in (0, 150, 300, 450, 600):
        y = 302 - mm*.42
        layers.append(f'<path d="M64 {y} H892" stroke="#d8e1eb"/>'
                      f'<text x="52" y="{y+5}" text-anchor="end">{mm}</text>')
    for t in range(0, 19, 3):
        layers.append(f'<text x="{64+t*46}" y="329" text-anchor="middle">{t}초</text>')
    for path, row, color, label in (
        (HERE/sub/"distance", old, "#ae511e", "수정 전"),
        (TRAVEL/sub/"travel", new, "#007268", "수정 후"),
    ):
        layers.append(curve(path, row, color, row is old))
        left, right = row["counts"]
        rows.append(f'<tr><th style="color:{color}">{label}</th><td>{left:,} / {right:,}</td>'
                    f'<td>{row["distance_mm"]:.1f} mm</td><td>{row["world"]["mm"]:.1f} mm</td>'
                    f'<td>{row["reason"]}</td><td>{row["owner_free_ms"]/1000:.3f}초</td></tr>')
    return f"""<section id="p{sub or 'main'}"><h2>{title} <small>목표 승인 후 경과 시간</small></h2>
<div><svg viewBox="0 0 930 346" role="img" aria-label="수정 전후 Gazebo 이동 거리와 STM32 출력 종료 시각">
<text x="20" y="23">이동 거리 (mm)</text>{''.join(layers)}</svg></div>
<div><table><thead><tr><th>구분</th><th>왼쪽 / 오른쪽 카운트</th><th>이동 거리</th>
<th>목표까지 오차</th><th>종료 사유</th><th>제어권 해제</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div></section>"""


def render():
    return """<!doctype html><html lang="ko"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Nav2 60 cm 목표 주행 비교</title>
<style>
*{box-sizing:border-box}body{margin:auto;padding:3vw;max-width:1070px;background:#f0f5f8;
color:#16314b;font:16px/1.6 system-ui,sans-serif;word-break:keep-all}
header{color:#007268;font-weight:700}h1{font-size:clamp(23px,3.5vw,34px);margin:.25em 0}
input{position:absolute;opacity:0}label{display:inline-block;background:#dce6ef;
font-weight:650;cursor:pointer;border-radius:7px;padding:7px 19px;margin:0 .25em .7em 0}
input:checked+label{background:#16314b;color:white}input:focus-visible+label{outline:3px solid #007268}
section{display:none;background:white;padding:2.4%;border:1px solid #d2deea;border-radius:13px}
#main:checked~#pmain,#again:checked~#precheck{display:block}
h2{font-size:21px;margin:0 0 .5em}small,footer{color:#506880;font-size:14px;font-weight:400}
div{overflow:auto}svg{display:block;width:100%;min-width:630px;fill:#4a627b;font-size:15px}
table{width:100%;white-space:nowrap;border-collapse:collapse;text-align:right;font-variant-numeric:tabular-nums}
th,td{padding:.6em;border-bottom:1px solid #dde6ed}th:first-child{text-align:left}
footer{margin-top:1em}a{color:#155684}
</style><header>ROOM-02　/　Nav2 · DV1　/　PC 모의 주행</header>
<h1>60 cm 목표에서 달라진 정지 지점</h1>
<p>수정 전에는 왼쪽 2,101카운트에서 멈췄다. ROS 2 지면 주행에서 거리 제한을 해제한 뒤 두 번 모두 목표 반경 30 mm 안에 도착했다.</p>
<input id="main" type="radio" name="trial" checked><label for="main">첫 기록</label>
<input id="again" type="radio" name="trial"><label for="again">재확인</label>
""" + panel("", "첫 기록") + panel("recheck", "재확인") + """
<footer>주황 점선은 수정 전, 청록 실선은 수정 후다. 점은 STM32의 출력 종료 시각을 나타낸다.
이동 거리는 Gazebo 궤적의 누계이고 목표 오차는 최종 위치와 목표 사이의 직선거리다.
그래프는 각 기록이 끝나는 시점 또는 18초까지 표시한다.
<a href="../2027-01-02_nav2_session/compare.html">기존 중단 기록 보기</a></footer></html>
"""


if __name__ == "__main__":
    (TRAVEL/"compare.html").write_text(render())
