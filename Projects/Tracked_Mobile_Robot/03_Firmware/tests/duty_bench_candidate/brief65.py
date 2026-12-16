"""Two-page offline Korean brief for SENSOR-LINK 65. Read CSVs only."""
import base64
import csv
from pathlib import Path
from tempfile import TemporaryDirectory

from compare_speed65 import MAIN, OUT
from verify import web

BLUE = '#086495'
AMBER = '#bf4f18'
NAMES = ['전진 · 연속 감속', '전진 · 매번 재출발', '후진 · 연속 감속', '후진 · 매번 재출발']


def read(name):
    with (OUT / name).open(encoding='utf8', newline='') as f:
        return list(csv.DictReader(f))


def panel(title, speed, summary):
    def x(pm):
        return 47 + (99 - pm) * 353 / 38

    def y(rate):
        return 201 - (rate - 100) * 188 / 550

    svg = ['<svg viewBox="0 0 430 239" width="100%" style="display:block">']
    for rate in (100, 200, 300, 400, 500, 600):
        svg += [f'<path d="M47 {y(rate)}H400" stroke="#dae3eb"/>',
                f'<text text-anchor="end" x="38" y="{y(rate)+5}">{rate}</text>']
    for pm in (99, 90, 80, 70, 61):
        svg += [f'<text x="{x(pm)}" text-anchor="middle" y="226">{pm/10:.1f}%</text>']
    svg += [f'<path d="M{x(75)} 14V201" stroke="#8c9dae" stroke-dasharray="3 4"/>']
    for side, color, dash in [('L', BLUE, 'none'), ('R', AMBER, '7 4')]:
        points = ' '.join(f'{x(d):.1f},{y(float(speed[d][side])):.1f}' for d in range(99, 60, -1))
        svg += [f'<polyline stroke="{color}" points="{points}" fill="none" '
                f'stroke-width="2.6" stroke-linejoin="round" stroke-dasharray="{dash}"/>',
                f'<circle cx="{x(75)}" cy="{y(float(speed[75][side]))}" r="4" '
                f'stroke="white" stroke-width="1" fill="{color}"/>']
    svg.append('</svg>')
    gap = float(summary['median_R_minus_L'])
    count = f"왼쪽 우세 {summary['left_faster']}　동률 {summary['tie']}　오른쪽 우세 {summary['right_faster']}"
    return f"""<div class="plot"><h3>{title}<b class="{'l' if gap<0 else 'r'}">
        {'왼쪽' if gap<0 else '오른쪽'} +{abs(gap):.0f} CPS</b></h3>
        {''.join(svg)}<div class="n">{count}</div></div>"""


STYLE = """
@page {size: 1060px 1420px; margin:0}
*{box-sizing:border-box}
body{margin:0;font:20px/1.57 "Noto Sans CJK KR",sans-serif;color:#132b3f;
     -webkit-print-color-adjust:exact;font-variant-numeric:tabular-nums;word-break:keep-all}
article{height:1419px;position:relative;padding:51px 64px 44px;break-after:page}
article:last-child{break-after:auto}
header,footer,h3,.line,.bar{display:flex;justify-content:space-between;align-items:center}
header,footer{font-size:16px;letter-spacing:.4px;font-weight:600;color:#466378}
header{border-bottom:2px solid #193c55;padding-bottom:14px}
footer{position:absolute;bottom:38px;left:64px;right:64px;border-top:1px solid #bdcdd5;padding-top:12px}
h1{font-size:40px;line-height:1.4;margin:24px 0 11px;letter-spacing:-1.6px}
h2{font-size:25px;margin:20px 0 10px;letter-spacing:-.6px}
h3{font-size:20px;margin:0 0 8px;letter-spacing:-.5px}
h3 b{font-size:18px}
p{margin:5px 0;color:#3a5367;letter-spacing:-.2px}
.key{margin:22px 0 12px;font-size:17px;color:#426178}
.l{color:#086495}.r{color:#b64612}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:15px}
.plot{padding:13px 14px 10px;border:1px solid #cad8e2;border-radius:10px}
.n{text-align:center;font-size:16px;color:#485f71}
svg text{font:15px "Noto Sans CJK KR";fill:#475d71}
table{width:100%;border-collapse:collapse;text-align:right;font-size:19px}
td,th{border-bottom:1px solid #d0dee4;padding:4px 17px}
tr:first-child{background:#e8f1f7}
th:first-child,td:first-child{text-align:left}
aside{background:#ebf5f4;color:#124f52;border-left:5px solid #197577;padding:14px 20px;margin-top:20px;font-size:19px}
small{display:block;font-size:17px;margin-top:12px;color:#445d72;line-height:1.65}
.bar{font-size:18px;margin:11px 0}
.bar>span{width:290px}
.bar>strong{width:145px;text-align:right}
.track{background:#f3f6f8;height:37px;width:490px;position:relative}
.track:after{content:'';position:absolute;width:1px;height:100%;left:50%;background:#426178}
.track div{top:6px;height:25px;position:absolute}
.guide{width:490px;margin:15px 0 8px 294px;font-size:16px;color:#426178}
.rule{border-top:1px solid #c2d2db;margin-top:25px}
"""


def bar(label, gap):
    length = 4 * abs(gap)
    offset = 245 - length if gap < 0 else 245
    color, side = (BLUE, '왼쪽') if gap < 0 else (AMBER, '오른쪽')
    return f"""<div class="bar"><span>{label}</span>
        <div class="track"><div style="left:{offset}px;width:{length}px;background:{color}"></div></div>
        <strong style="color:{color}">{side} +{abs(gap):.0f} CPS</strong></div>"""


def report():
    rows = read('pairs.csv')
    stats = {(r['group'], int(r['lo_pm']), int(r['hi_pm'])): r for r in read('summary.csv')}
    front, back = read('cumulative.csv')
    panels, example = [], []
    for k, title in zip(MAIN, NAMES, strict=True):
        speed = {abs(int(p['duty_pm'])): p for p in rows if p['group'] == k}
        panels.append(panel(title, speed, stats[k, 61, 99]))
        p = speed[75]
        example.append(f"""<tr><td>{title}</td><td>{float(p['L']):.0f}</td>
            <td>{float(p['R']):.0f}</td><td>{float(p['R_minus_L']):+.0f}</td></tr>""")
    bars = ''.join(bar(label, float(stats[k, 60, 79]['median_R_minus_L'])) for label, k in [
        ('전진　한쪽씩 · 54회차', '54F'), ('전진　양쪽 함께 · 52회차', 'bothF'),
        ('후진　한쪽씩 · 54회차', '54B'), ('후진　양쪽 함께 · 53회차', 'bothB')])
    return f"""<!doctype html><html lang="ko"><meta charset="utf-8">
    <title>좌우 궤도의 전진·후진 속도 비교</title><style>{STYLE}</style>
    <article>
    <header><span>TRACKED MOBILE ROBOT　 /　 SENSOR-LINK 65</span><span>2026. 12. 16　 ·　 공중 시험 기록 분석</span></header>
    <h1>정지 후 출발하면 대부분 왼쪽이 빨랐다</h1>
    <p>54회차에 한쪽씩 돌린 기록을 같은 듀티 39개에서 비교했다. 매번 정지한 뒤 출발하면 전진은
    37단계, 후진은 36단계에서 왼쪽이 빨랐다. 후진으로 계속 돌 때는 두 궤도의 차이가 작았다.</p>
    <div class="line key"><span>가로　듀티 크기　 /　 세로　초당 엔코더 카운트(CPS)</span>
    <span><b class="l">━━　왼쪽</b>　　　 <b class="r">┅┅　오른쪽</b>　　 ●　7.5%</span></div>
    <div class="grid">{''.join(panels)}</div>
    <small>듀티를 1초 구동할 때마다 0.1%p씩 낮췄다. 각 그래프 위에 표시한 값은 같은 듀티에서 구한 좌우 속도 차이의 중앙값이다. 아래 숫자는 왼쪽이 더 빨랐던 단계, 동률이었던 단계, 오른쪽이 더 빨랐던 단계 수다.</small>
    <h2>듀티 7.5%에서의 속도 <span style="font-size:17px;color:#536779">　단위 CPS</span></h2>
    <table><tr><th>시험 조건</th><th class="l">왼쪽</th><th class="r">오른쪽</th><th>오른쪽 − 왼쪽</th></tr>
    {''.join(example)}</table>
    <footer><span>54회차　 /　 bench04–11　 ·　 한쪽씩 8회, 조건별 1회</span><span>01　 /　 02</span></footer>
    </article><article>
    <header><span>TRACKED MOBILE ROBOT　 /　 SENSOR-LINK 65</span><span>2026. 12. 16　 ·　 결과 해석</span></header>
    <h1>양쪽을 함께 돌린 전진 기록에선 오른쪽이 빨랐다</h1>
    <p>전진 연속 감속 중 듀티가 7.5%일 때 왼쪽은 두 기록 모두 392 CPS였다. 오른쪽은 한쪽씩 돌렸을 때 372 CPS, 양쪽을 함께 돌렸을 때 408 CPS였다.</p>
    <h2>연속 감속 중 어느 쪽이 얼마나 빨랐을까</h2>
    <p>네 기록이 모두 겹치는 6.0~7.9%의 20단계에서 속도 차이의 중앙값을 비교했다.</p>
    <div class="line guide"><b class="l">← 왼쪽이 빠름</b><span>0</span><b class="r">오른쪽이 빠름 →</b></div>
    {bars}
    <small>양쪽을 함께 돌린 약 20초 동안 오른쪽의 누적 회전량이 전진에서 {front['R_minus_L']}카운트({float(front['relative_pct']):.1f}%), 후진에서 {back['R_minus_L']}카운트({float(back['relative_pct']):.1f}%) 더 컸다.
    회차별 배터리 전압, 구동 순서, 마찰 상태를 동일하게 통제하지 않았다.</small>
    <aside><b>고정 보정값은 아직 정하지 않는다.</b> 함께 돌릴 때 오른쪽이 이미 빠르다면 오른쪽 출력을 일괄적으로 올릴 때 차이가 더 커질 수 있다. 지면 주행 속도와 직진 편차는 별도 확인이 필요하다.</aside>
    <h2>각 시험에서 마지막으로 1초를 채운 듀티</h2>
    <table><tr><th>54회차 · 한쪽씩 구동</th><th class="l">왼쪽</th><th class="r">오른쪽</th><th>오른쪽 − 왼쪽</th></tr>
    <tr><td>전진 · 연속 감속</td><td>4.7%</td><td>5.3%</td><td>+0.6%p</td></tr>
    <tr><td>전진 · 매번 재출발</td><td>5.6%</td><td>6.1%</td><td>+0.5%p</td></tr>
    <tr><td>후진 · 연속 감속</td><td>4.8%</td><td>5.4%</td><td>+0.6%p</td></tr>
    <tr><td>후진 · 매번 재출발</td><td>4.9%</td><td>6.1%</td><td>+1.2%p</td></tr></table>
    <small>후진 재출발 6.1~6.5%에서는 53회차의 다섯 단계 모두 오른쪽이, 54회차는 모두 왼쪽이 빨랐다. 각 시험을 시작한 듀티도 6.5%와 10%로 달랐다.</small>
    <div class="rule"></div>
    <h2>비교 기준</h2>
    <p>각 단계의 5번째와 10번째 보고 사이에 늘어난 엔코더 카운트를 실제 경과 시간(약 0.5초)으로 나눴다. 후진도 속도의 크기로 비교했다. 같은 궤도로 여러 듀티를 순서대로 측정했다.</p>
    <p>10%에서는 연속 시험도 정지 상태로 시작하므로 1쪽에서 제외했다. 6.0% 이하에서는 일부 조건만 성공했다. 중단한 단계는 속도 계산에서 제외했다.</p>
    <footer><span>자료　 /　 52 · 53 · 54회차 STM32 엔코더　 ·　 각 수치는 반올림</span><span>02　 /　 02</span></footer>
    </article></html>"""


if __name__ == '__main__':
    with TemporaryDirectory() as tmp, web.Chrome(Path(tmp)) as chrome:
        chrome.page(report())
        chrome.evaluate('document.fonts.ready.then(()=>true)')
        data = chrome.call('Page.printToPDF', printBackground=True, preferCSSPageSize=True)
        (OUT / 'speed_65_ko.pdf').write_bytes(base64.b64decode(data['data']))
