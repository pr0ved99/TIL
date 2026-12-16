"""One-page Korean summary of individual lifted-track tests, from report54 CSVs."""
import base64
import csv
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from report54 import BOARD
from verify import web


def read(name):
    with (BOARD / (name + '.csv')).open() as data:
        return list(csv.DictReader(data))


def plot(name, mode, title):
    data = sorted((abs(int(r['duty_pm'])) / 10, int(r['left_tail_cps']), int(r['right_tail_cps']))
                  for r in read(name + '_pairs') if r['mode'] == mode)
    assert data and all(4 <= d <= 10 and 0 <= min(l, r) <= max(l, r) <= 700 for d, l, r in data)

    def x(d):
        return 39 + (d - 4) * 51

    def y(v):
        return 147 - v * 0.19

    lines = ['<svg viewBox="0 0 365 174">']
    for v in (0, 200, 400, 600):
        lines.append(f'<path stroke="#cbd7df" d="M39 {y(v)} H345"/>'
                     f'<text x="31" y="{y(v)+4}" text-anchor="end">{v}</text>')
    for d in range(4, 11):
        lines.append(f'<text x="{x(d)}" y="165" text-anchor="middle">{d}</text>')
    for col, color in ((1, '#077069'), (2, '#b04c21')):
        pts = ' '.join(f'{x(row[0])},{y(row[col])}' for row in data)
        lines.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="1.9"/>')
        for row in data:
            lines.append(f'<circle cx="{x(row[0])}" cy="{y(row[col])}" r="2.25" fill="{color}"/>')
    delta = [r - l for _, l, r in data]
    n = sum(v < 0 for v in delta)
    diff = f"{median(delta):+.0f}" if median(delta) else "0"
    return (f'<section><b>{title}</b>{"".join(lines)}</svg>'
            f'<p>왼쪽이 더 빠른 단계　{n}/{len(data)}　·　차이 중앙값　{diff} CPS</p></section>')


def main():
    rows = read('summary')
    assert len(rows) == 8
    tests = {('forward' if int(row['last_full_pm']) > 0 else 'reverse', row['mode'], row['side']): row
             for row in rows}
    assert len(tests) == 8
    table = []
    charts = []
    reasons = {'stopped': '회전 멎음', 'motion_unknown': '회전 미확인', 'no_start': '출발 실패'}
    for name, direction in [('forward', '전진'), ('reverse', '후진')]:
        for mode, label in [('DOWN', '회전 유지'), ('RDOWN', '정지 후 재출발')]:
            l, r = [tests[name, mode, s] for s in ('left', 'right')]
            left, right = [abs(int(row['last_full_pm'])) / 10 for row in (l, r)]
            cells = ''.join(f'<td>{abs(int(row["last_request_pm"]))/10:.1f}% {reasons[row["reason"]]}</td>'
                            for row in (l, r))
            table.append(f'<tr><td>{direction}　{label}</td><td>{left:.1f}%</td><td>{right:.1f}%</td>'
                         f'<td>{right-left:+.1f}%p</td>{cells}</tr>')
            charts.append(plot(name, mode, f'{direction}　{label}'))
    html = """<!doctype html><html lang="ko"><meta charset="utf-8"><style>
    @page{size:A4;margin:0}
    *{box-sizing:border-box}body{margin:0;padding:36px 40px;color:#172f43;background:#fff;
    font:14px/1.5 "Noto Sans CJK KR",sans-serif;word-break:keep-all;font-variant-numeric:tabular-nums}
    header,footer,.key{display:flex;justify-content:space-between;align-items:center}
    header{font-size:13px;letter-spacing:.7px;font-weight:700;color:#077069}
    h1{font-size:29px;letter-spacing:-1.1px;margin:13px 0 4px}h2{font-size:18px;margin:0}
    p{margin:0;color:#425568}table{margin:16px 0 10px;width:100%;border-collapse:collapse}
    th,td{text-align:right;padding:7px 8px;border-bottom:1px solid #d2dce2}
    th{color:white;background:#1b374e;font-size:13px}th:first-child,td:first-child{text-align:left}
    td:nth-child(2),.l{color:#077069;font-weight:bold}td:nth-child(3),.r{color:#b04c21;font-weight:bold}
    tr:nth-child(2n){background:#f2f6f8}.key{margin:21px 0 4px}
    main{display:grid;grid-template-columns:1fr 1fr;gap:13px 20px;margin:15px 0}
    section{border-top:2px solid #aabcc7;padding-top:7px}
    svg{display:block;width:100%;font-size:12px;fill:#516275}section p{font-size:12px;text-align:center}
    article{font-size:13px;padding:13px 16px;background:#edf6f4;border-left:4px solid #077069}
    footer{font-size:12px;color:#536778;margin-top:13px}
    </style><header>SENSOR-LINK　54　/　실물 기록<span>2026. 12. 16　·　공중 단독 구동</span></header>
    <h1>어느 듀티까지 1초 동안 돌았을까?</h1>
    <p>10%에서 시작해 한 번에 0.1%p씩 낮췄다. 연속 감속과 매번 멈춘 뒤 재출발한 결과를 따로 읽는다.</p>
    <table><thead><tr><th>방향과 방식</th><th>왼쪽</th><th>오른쪽</th><th>우 − 좌</th>
    <th>왼쪽 다음 단계</th><th>오른쪽 다음 단계</th></tr></thead><tbody>""" + ''.join(table)
    html += """</tbody></table><p>표는 각 궤도가 1초를 채우고 끝까지 회전한 마지막 듀티를 보여 준다. 중단 지점 아래는 측정하지 않았다.</p>
    <div class="key"><h2>같은 듀티에서의 엔코더 속도</h2><b class="l">● 왼쪽　<span class="r">● 오른쪽</span></b></div>
    <p>가로축　듀티 크기(%)　　 세로축　초당 카운트(CPS)　　 속도 차이　오른쪽 − 왼쪽</p>
    <main>""" + ''.join(charts) + """</main>
    <article><b>왼쪽과 오른쪽을 따로 돌린 결과다.</b> 양쪽이 모두 1초를 채운 듀티만 그래프에 표시했다.
    점은 각 단계 마지막 0.5초 속도 표본 5개의 중앙값이다. 후진도 회전 방향을 양수로 환산했다.
    공중에서 조건별로 한 번씩 측정했으므로 바닥에서의 최저 속도나 재출발 성공률은 알 수 없다.</article>
    <p style="font-size:12px;margin-top:9px">전진 왼쪽·후진 오른쪽 연속 감속은 화면에 ‘결과 미확인’으로 표시됐다. 표는 보드와 엔코더 기록을 기준으로 했다.</p>
    <footer>Tracked Mobile Robot　/　bench04–11<span>각 구간의 마지막 요청과 정지 판정은 원본 기록 참조</span></footer></html>"""
    with TemporaryDirectory() as tmp, web.Chrome(Path(tmp)) as chrome:
        chrome.page(html)
        chrome.evaluate('document.fonts.ready.then(()=>true)')
        data = chrome.call('Page.printToPDF', printBackground=True, preferCSSPageSize=True)
        (BOARD / 'duty_54_board_ko.pdf').write_bytes(base64.b64decode(data['data']))


if __name__ == '__main__':
    main()
