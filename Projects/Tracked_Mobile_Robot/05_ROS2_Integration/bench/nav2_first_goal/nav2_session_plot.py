"""Self-contained ROOM-02 action timelines from the audited simulation records."""
import json
import math

from analyze_nav2_session import HERE, comparison

NAMES = {
    "distance": ("거리 제한", "STM32가 먼저 출력을 끄고, PC가 Nav2 목표를 취소했다."),
    "arrive": ("목표 도착", "Nav2가 허용 반경 30 mm 안에 들어와 도착을 보고했다."),
    "cancel": ("도중 취소", "목표 전송 2초 뒤 PC가 취소했다. 지연 입력 3건도 모두 차단했다."),
    "progress": ("진행 실패", "모의 진행 조건을 2초에 50 cm로 설정해 Nav2 오류 105를 재현했다."),
}


def panel(root, name, row):
    data = json.loads((root/name/"session.json").read_text())
    world = json.loads((root/name/"world.json").read_text())
    start = data["accepted_ns"]/1e6
    path, distance = [], 0.
    for prev, current in zip(world, world[1:]):
        distance += math.dist(prev[1:3], current[1:3])*1000
        t = current[0]*1000-start
        if 0 <= t <= 6000:
            path.append((t, distance))
    path.append((6000, distance))
    label, explanation = NAMES[name]
    fault = name == "distance"

    def x(t):
        return 72 + .14*t

    def y(mm):
        return 248 - mm

    svg = []
    for mm in range(0, 201, 50):
        svg.append(f'<path d="M72 {y(mm)}H912" stroke="#dce4ea"/>'
                   f'<text x="58" y="{y(mm)+5}" text-anchor="end">{mm}</text>')
    for second in range(7):
        svg.append(f'<text x="{x(1000*second)}" y="277" text-anchor="middle">{second}초</text>')
    if not fault and name == "arrive":
        svg.append('<rect x="72" y="68" width="840" height="60" fill="#b7e6cf" opacity=".45"/>'
                   '<text x="900" y="91" text-anchor="end">목표 150 ± 30 mm</text>')
    points = " ".join(f"{x(t):.1f},{y(mm):.2f}" for t,mm in path)
    svg.append(f'<polyline fill="none" points="{points}" stroke-width="3.5" stroke="#127a74"/>')
    for key, color, dash in (("off_ms", "#cf531b", ""), ("owner_free_ms", "#4355ba", "6 5")):
        svg.append(f'<path d="M{x(row[key]):.2f} 30V248" stroke="{color}" stroke-width="2" '
                   f'stroke-dasharray="{dash or "none"}"/>')
    events = [(row["cut_ms"], "Nav2 취소 요청" if name in ("cancel", "distance") else "Nav2 결과 수신"),
              (row["off_ms"], "STM32 출력 차단"), (row["stopped_ms"], "STM32 정지 확인"),
              (row["terminal_ms"], "PC 종료 회신 수신"), (row["owner_free_ms"], "제어권 해제 확인")]
    badges = "".join(f'<li>{title}<strong>{t/1000:.3f}초</strong></li>' for t,title in sorted(events))
    return f"""<section class="{name}">
<h2>{label} <small>목표 {row["goal_cm"]} cm · {row["phase"]} / {row["reason"]}</small></h2>
<p>{explanation}</p>
<div class="legend"><b>가상 차체 이동 거리 (mm)</b> <i>출력 차단</i> <em>제어권 해제 확인</em></div>
<svg viewBox="0 0 960 292" role="img" aria-label="{label} 시뮬레이션에서 {distance:.1f} mm 이동">
{''.join(svg)}</svg><ol>{badges}</ol>
<p>ESP32가 받은 마지막 SET은 <b>{row["sets"]}번</b>, STM32가 접수한 순번은 <b>{row["accepted"]}번</b>,
적용한 순번은 <b>{row["applied"]}번</b>이다. 이동 거리는 <b>{distance:.1f} mm</b>다.</p>
<a href="{name}/session.json">통신 기록</a> · <a href="{name}/run.json">Nav2 실행 기록</a></section>"""


def render(root, results):
    tabs = "".join(f'<input type="radio" name="trial" id="{k}" {"checked" if i == 0 else ""}>'
                   f'<label for="{k}">{v[0]}</label>' for i,(k,v) in enumerate(NAMES.items()))
    styles = "".join(f'#{k}:checked ~ .{k} {{display:block}}' for k in NAMES)
    panels = "".join(panel(root, k, results[k]) for k in NAMES)
    return """<!doctype html><html lang="ko"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Nav2 목표와 DV1 제어권</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;padding:4vw 3vw;max-width:1080px;background:#f1f5f8;
font:16px/1.55 system-ui,sans-serif;color:#183149;word-break:keep-all}header{font-weight:700;color:#12736b}
h1{font-size:clamp(23px,4vw,34px);margin:.25em 0 .7em}h2{margin:0;font-size:22px}small{font-size:15px;color:#516476}
input{position:absolute;opacity:0;pointer-events:none}label{display:inline-block;cursor:pointer;border-radius:8px;
font-weight:650;padding:.55em 1.1em;background:#dfe7ee;margin:0 .4em .5em 0}
input:checked+label{background:#173858;color:white}input:focus-visible+label{outline:3px solid #109c95}
section{display:none;background:white;border-radius:15px;padding:2.5%;border:1px solid #d9e2eb}
svg{width:100%;display:block}text{font:15px system-ui;fill:#50637b}.legend{display:flex;gap:16px;flex-wrap:wrap}
.legend b{color:#127a74;margin-right:auto}i,em{font-style:normal;font-weight:650}
i{color:#b34512}em,a{color:#4355ba}ol{padding:0;list-style:none;display:flex;flex-wrap:wrap;gap:6px}
li{flex:1 1 133px;border-radius:8px;padding:10px;background:#f2f6fa;font-size:14px}
strong{display:block;font-size:21px;font-variant-numeric:tabular-nums}footer{margin-top:14px;font-size:14px;color:#50637b}
@media(max-width:640px){label{padding:.5em;font-size:13px}.legend{font-size:12px;gap:6px}small{display:block}text{font-size:23px}}
""" + styles + """</style><header>ROOM-02　/　PC 시뮬레이션</header><h1>Nav2 목표와 DV1 제어권</h1>
""" + tabs + panels + """<footer>시간 기준은 Nav2 목표 승인 후 경과한 모의 시간이다.
이동 거리는 Gazebo의 누적 경로 길이다. 15 cm 목표의 색 띠는 직진할 때의 참고 범위이며 도착 여부는 위치와 방향으로 판정한다.
실물 측정은 포함하지 않았다.</footer></html>
"""


if __name__ == "__main__":
    (HERE/"compare.html").write_text(render(HERE, comparison(HERE)))
