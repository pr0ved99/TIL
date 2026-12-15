"""Print the verified paired-duty curves and a single-page Korean field note."""
import base64
import csv
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from report53 import D, HERE
from verify import web


def plot(points, lo, hi, top, step):
    x = lambda v: 42 + 320 * (v - lo) / (hi - lo)
    y = lambda v: 170 - 152 * v / top
    svg = ['<svg viewBox="0 0 385 207" width="100%">']
    for v in range(0, top + 1, step):
        svg.append(f'<path d="M42 {y(v)} H362" stroke="#d8e1e7"/>'
                   f'<text x="34" y="{y(v)+4}" text-anchor="end">{v}</text>')
    ticks = [53, 60, 70, 80, 90, 98] if lo == 53 else [55, 57, 59, 61, 63, 65]
    for v in ticks:
        svg.append(f'<text x="{x(v)}" y="190" text-anchor="middle">{v}</text>')
    for i, color in ((1, '#006e85'), (2, '#ca5526')):
        coords = ' '.join(f'{x(p[0])},{y(p[i])}' for p in points)
        svg.append(f'<polyline points="{coords}" stroke="{color}" stroke-width="2.2" fill="none"/>')
        for p in points:
            svg.append(f'<circle cx="{x(p[0])}" cy="{y(p[i])}" r="2.35" fill="{color}"/>')
    return ''.join(svg) + '</svg>'


def curve(data, forward):
    points = sorted((abs(d), l, r) for d, l, r in data if (d > 0) == forward)
    lo, hi, top, step = (53, 98, 700, 175) if forward else (55, 65, 300, 75)
    assert [p[0] for p in points] == list(range(lo, hi + 1))
    assert max(max(l, r) for _, l, r in points) <= top
    diffs = [r - l for _, l, r in points]
    faster = sum(d > 0 for d in diffs)
    label = '전진' if forward else '후진'
    return (f'<section><h3>{label}　{lo}–{hi}‰</h3>{plot(points, lo, hi, top, step)}'
            f'<b>오른쪽이 더 빠른 단계　{faster} / {len(diffs)}</b><br>'
            f'오른쪽 − 왼쪽 차이의 중앙값　{median(diffs):+.0f} CPS</section>')


def main():
    with (D / 'equal_duty.csv').open() as f:
        rows = [(int(r['duty_pm']), int(r['left_tail_cps']), int(r['right_tail_cps']))
                for r in csv.DictReader(f) if r['mode'] == 'DOWN' and r['condition'] == 'single']
    with (D / 'left100.csv').open() as f:
        steps = list(csv.DictReader(f))
    assert len(steps) == 54 and steps[-1]['duty_pm'] == '47' and steps[-1]['left_count_delta'] == '2'
    html = """<!doctype html><html lang="ko"><meta charset="utf-8">
<title>궤도별 출발과 회전 유지 | TMR 53</title><style>
@page{size:A4;margin:0}*{box-sizing:border-box}body{font:15px/1.55 'Noto Sans CJK KR',sans-serif;
margin:0;padding:46px 48px;color:#162f45;letter-spacing:-.3px;print-color-adjust:exact}
header,footer,.row{display:flex;justify-content:space-between;align-items:center}
header,footer{font-size:12px;letter-spacing:1px;color:#006e85;font-weight:700}
h1{font-size:34px;letter-spacing:-1px;margin:12px 0 5px}p{margin:6px 0}h2{font-size:19px;margin:25px 0 8px}
h3{font-size:16px;margin:6px 0}table{width:100%;border-collapse:collapse;font-size:15px;text-align:left}
td,th{padding:8px 12px;border-bottom:1px solid #dae2e8}th{background:#16384a;color:white}
small{font-size:13px;display:block;color:#465c6d;margin-top:7px}section{width:48%;font-size:14px}
svg{display:block}text{fill:#40596d;font-size:12px}article{margin-top:22px;background:#edf6f7;padding:16px 20px}
article b{font-size:17px;color:#006171}footer{margin-top:24px;border-top:1px solid #dae2e8;padding-top:12px}
</style><header><span>TMR　 /　 SENSOR-LINK　53</span>2026.12.16　 ·　 공중 고정 시험</header>
<h1>같은 듀티에서 두 궤도는 어떻게 돌았을까?</h1>
<p>후진은 같은 듀티에서 오른쪽이 더 빨랐다. 전진은 듀티에 따라 빠른 쪽이 달라졌다.</p>
<h2>01　회전을 이어간 값과 멈췄다가 출발한 값</h2>
<table><tr><th>시험 방식</th><th>전진 왼쪽</th><th>전진 오른쪽</th><th>후진 왼쪽</th><th>후진 오른쪽</th></tr>
<tr><td>연속 감소</td><td>50 → 49*</td><td>53 → 52</td><td>55 → 54</td><td>53 → 52</td></tr>
<tr><td>재출발 · 65부터</td><td>59 → 58</td><td>60 → 59</td><td>56 → 55</td><td>60 → 59</td></tr>
<tr><td>재출발 · 100부터</td><td>48 → 47</td><td>미측정</td><td>미측정</td><td>미측정</td></tr></table>
<small>단위 ‰　·　마지막으로 1초를 채운 값 → 다음 단계에서 멈추거나 출발하지 못한 값<br>
* 전진 왼쪽 49‰는 마지막 구간의 회전 근거 부족. 전진 연속은 100‰, 후진 연속은 65‰부터 설정했다.</small>
<div class="row"><h2>02　따로 구동한 궤도의 연속 감속 비교</h2>
<b style="color:#006e85;margin-top:18px">● 왼쪽　 <span style="color:#ca5526">● 오른쪽</span></b></div>
<small>가로축　듀티 크기(‰)　　세로축　진행 방향으로 환산한 초당 엔코더 카운트(CPS)</small>
<div class="row">""" + curve(rows, True) + curve(rows, False) + """</div>
<small>두 궤도에서 모두 1초를 채운 단계만 비교했다. 각 점은 마지막 0.5초 동안 받은 속도 5개의 중앙값이다.</small>
<article><b>왜 48‰를 출발 설정으로 바로 쓸 수 없을까?</b>
<p>왼쪽은 정지 위치가 같았던 두 시험에서 65‰와 75‰에도 출발하지 못했다. 이후 100‰부터 매번 멈춰 가며 낮춘 시험에서는 48‰까지 53번 출발했고, 47‰에서 0.5초간 2카운트만 움직였다.</p>
바닥 부하와 미끄러짐, 재출발 성공률을 따로 측정해야 Nav2용 속도 제어에 반영할 수 있다.</article>
<footer><span>원본　02 · 03 · 04b · 05b · 06 · 08 · 13 · 14 · 16</span>1‰ = 0.1%　 /　 상한 10%</footer></html>"""
    with TemporaryDirectory() as tmp, web.Chrome(Path(tmp)) as chrome:
        chrome.page(html)
        chrome.evaluate('document.fonts.ready.then(()=>true)')
        data = chrome.call('Page.printToPDF', printBackground=True, preferCSSPageSize=True)
        dest = HERE.parents[2] / '07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Duty_53_ko.pdf'
        dest.write_bytes(base64.b64decode(data['data']))


if __name__ == '__main__':
    main()
