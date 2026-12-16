"""Generate the Korean two-page speed-control brief from local CSVs only."""
from base64 import b64decode
from pathlib import Path
from tempfile import TemporaryDirectory

from brief65 import BLUE, AMBER, STYLE
from speed_p66 import OUT, RUNS, read
from verify import web


def chart(trace, d, gain):
    rows = [r for r in trace if r['direction'] == d and float(r['kp']) == gain
            and int(r['end_ms']) >= 3000]
    x = lambda i: 43 + i * 4.02
    y = lambda cps: 188 - (abs(cps) - 240) * 1.43
    svg = ['<svg viewBox="0 0 434 224" width="100%" height="193">']
    for v in (240, 280, 320, 360):
        svg.append(f'<path stroke="#d5e0eb" d="M43 {y(v)}H405"/>'
                   f'<text text-anchor="end" x="36" y="{y(v)+5}">{v}</text>')
    for i in (0, 30, 60, 90):
        svg.append(f'<path stroke="#d5e0eb" d="M{x(i)} 16V188"/>'
                   f'<text text-anchor="middle" x="{x(i)}" y="211">{i//10}초</text>')
    for s, colour in (('L', BLUE), ('R', AMBER)):
        points = ' '.join(f'{x(i):.1f},{y(float(r[s])):.1f}' for i, r in enumerate(rows))
        dash = 'none' if s == 'L' else '6 3'
        svg.append(f'<polyline stroke="{colour}" fill="none" stroke-width="2.3" '
                   f'stroke-dasharray="{dash}" points="{points}"/>')
    path = f'M43 {y(float(rows[1]["target"]))}'
    for i, row in enumerate(rows[1:], 1):
        path += f' V{y(float(row["target"])):.1f} H{x(i):.1f}'
    svg.append(f'<path d="{path}" stroke="#233343" stroke-dasharray="3 4" stroke-width="2" fill="none"/></svg>')
    title = ('전진' if d == 'F' else '후진') + (' · 기본 출력' if not gain else ' · 기본 출력 + P 보정')
    return f'<div class="plot"><h3>{title}<b>Kp {gain:.2f}</b></h3>{"".join(svg)}</div>'


def render():
    traces = read(OUT / 'traces.csv')
    nominal = read(OUT / 'nominal.csv')
    sweep = read(OUT / 'sweep.csv')
    plots, details, comparisons = [], [], []
    for d in RUNS:
        for k in (0, 0.1):
            plots.append(chart(traces, d, k))
            row, = [r for r in nominal if r['direction'] == d and float(r['kp']) == k]
            label = ('전진' if d == 'F' else '후진') + (' · 기본 출력' if k == 0 else ' · P 보정')
            details.append(f"""<tr><td>{label}</td><td>{float(row['mae']):.1f}</td>
              <td>{float(row['gap']):.1f}</td><td>{float(row['peak']):.0f}</td>
              <td>{row['hit10']} / 3</td><td>{row['settled10']} / 3</td></tr>""")
    for k in (0.025, 0.05, 0.075, 0.1, 0.15, 0.2, 0.3):
        rows = [r for r in sweep if float(r['kp']) == k]
        def total(key):
            return sum(int(r[key]) for r in rows)
        peak = max(float(r['peak_max']) for r in rows)
        comparisons.append(f"""<tr><td>{k:.3f}</td><td>{total('lower_both')} / 36</td>
           <td>{total('screened')} / 36</td><td>{peak:.0f}</td><td>{total('clipped_cases')} / 36</td></tr>""")
    return f"""<!doctype html><html lang="ko"><meta charset="utf-8">
    <title>같은 목표 속도를 따라가는 좌우 궤도 · SENSOR-LINK 66</title>
    <style>{STYLE}
    svg{{display:block}}.plot{{padding:8px 11px}}.plot h3{{margin:0 5px}}
    .plot h3 b{{color:#536b7d}}table{{font-size:18px}}td,th{{padding:5px 13px}}
    .compare tr:nth-child(4){{background:#ecf6f4}}h1{{font-size:39px}}.rule{{margin-top:21px}}.key{{margin:15px 0 9px}}article:first-of-type h2{{margin-top:12px}}
    </style>
    <article>
    <header><span>TRACKED MOBILE ROBOT　 /　 SENSOR-LINK 66</span><span>PC 시뮬레이션　 ·　 2026. 12. 16</span></header>
    <h1>속도에 맞춰 출력을 조절하니 좌우 차이가 줄었다</h1>
    <p>이미 돌고 있는 양쪽 궤도에 같은 목표 속도를 주고 0.1초마다 엔코더를 읽도록 모의했다. P 제어는 목표보다 느린 쪽의 출력을 올리고 빠른 쪽은 낮춘다. Kp는 그때 오차를 얼마나 반영할지 정하는 값이다.</p>
    <div class="line key"><span>속도 크기　 /　 초당 엔코더 카운트(CPS)</span>
    <span><b>····　목표</b>　　 <b class="l">━━　왼쪽</b>　　 <b class="r">┅┅　오른쪽</b></span></div>
    <div class="grid">{''.join(plots)}</div>
    <small>목표는 300 CPS에서 시작해 320 → 280 → 300 CPS로 바뀐다. 그래프는 첫 변경 이후 9초다.
    모터 시정수 150 ms, 추가 지연 0초를 가정했다. 후진은 크기로 표시했다.</small>
    <h2>기본 모델에서 목표를 세 번 바꾼 결과</h2>
    <table><tr><th>조건</th><th>평균 목표 오차</th><th>평균 좌우 차이</th><th>최대 초과</th><th>첫 진입</th><th>유지</th></tr>
    {''.join(details)}</table>
    <small>속도 세 열의 단위는 CPS다. 두 평균은 절댓값을 사용했다. 두 궤도가 동시에 목표 ±10 CPS에 들면 진입으로 센다. 마지막 0.5초 이상 두 궤도가 계속 범위 안에 있어야 유지로 센다.</small>
    <aside><b>목표에 처음 들어간 뒤에도 다시 벗어났다.</b> Kp 0.10에서 전진과 후진 모두 세 번씩 진입했으나 ±10 CPS를 끝까지 유지한 구간은 없었다. ±20 CPS로 보면 여섯 구간 모두 유지했다.</aside>
    <footer><span>PC 가상 실험　 /　 52·53·54회차 공중 기록으로 만든 모델</span><span>01　 /　 02</span></footer>
    </article><article>
    <header><span>TRACKED MOBILE ROBOT　 /　 SENSOR-LINK 66</span><span>보정 강도와 모델의 한계</span></header>
    <h1>오차를 크게 반영하면 지연에 민감해진다</h1>
    <p>가령 목표가 320 CPS이고 직전에 왼쪽 300, 오른쪽 320 CPS를 읽었다고 하자. Kp 0.10이면 기본 출력에 왼쪽은 2‰를 더하고 오른쪽은 그대로 둔다. 모델에서 반올림한 요청은 좌우 72‰와 70‰다.</p>
    <h2>전진과 후진을 합친 36개 조건에서 비교</h2>
    <p>방향 2가지, 속도 곡선 3가지, 모터 시정수 3가지, 추가 지연 2가지를 조합했다. 같은 조건의 기본 출력과 P 보정을 비교했다.</p>
    <table class="compare" style="margin-top:17px"><tr><th>Kp</th><th>두 오차 감소</th><th>추가 기준 충족</th><th>최대 초과(CPS)</th><th>범위 제한 발생</th></tr>
    {''.join(comparisons)}</table>
    <small>두 오차는 평균 목표 오차와 평균 좌우 차이다. 추가 기준은 두 오차가 모두 줄고, 최대 초과가 커지지 않으며, ±10 CPS 유지 횟수가 줄지 않고, 출력 계산값이 모델 범위인 60~79‰ 안에 든 경우다. 이 기준은 PC 비교용이다.</small>
    <aside><b>Kp 0.075는 36개 조건에서 추가 기준까지 충족했다.</b> 다만 두 방향 모두 ±10 CPS 유지 횟수는 0이었다. Kp 0.30에서는 시정수 50 ms에 0.1초 지연을 넣은 전진 사례에서 최대 120 CPS까지 목표를 지나쳤다.</aside>
    <h2>실제 기록으로 모델을 다시 확인한 결과</h2>
    <p>실제 양쪽 동시 구동 중 7.9→6.0%를 비교했다. 100 ms마다 측정한 좌우 속도 차이의 절댓값은 평균 전진 38.8, 후진 51.8 CPS였다. 당시 로봇에는 듀티만 지정했다.</p>
    <table style="margin-top:14px"><tr><th>일부 듀티를 빼고 예측</th><th>왼쪽 예측 오차</th><th>오른쪽 예측 오차</th><th>비교 표본</th></tr>
    <tr><td>전진</td><td>21.8 CPS</td><td>21.5 CPS</td><td>190개</td></tr>
    <tr><td>후진</td><td>19.7 CPS</td><td>20.9 CPS</td><td>190개</td></tr></table>
    <small>같은 시험에서 짝수·홀수 듀티를 번갈아 제외한 예측이다. 실제 속도 변동을 모델이 충분히 재현하지 못한다. 실물에 적용할 계수, 정지 출발, 바닥 주행 성능은 아직 결정할 수 없다.</small>
    <footer><span>계수 단위　 /　 ‰ per CPS　　 자료　 /　 replay.csv · scenarios.csv · sweep.csv</span><span>02　 /　 02</span></footer>
    </article></html>"""


if __name__ == '__main__':
    with TemporaryDirectory() as tmp, web.Chrome(Path(tmp)) as chrome:
        chrome.page(render())
        chrome.evaluate('document.fonts.ready.then(()=>true)')
        fits = chrome.evaluate('''[...document.querySelectorAll("article")].every(a => {
            const footer = a.querySelector("footer");
            return footer.previousElementSibling.getBoundingClientRect().bottom + 10
                   < footer.getBoundingClientRect().top && a.scrollWidth <= a.clientWidth;
        })''')
        if not fits:
            raise ValueError('Brief exceeds available page area')
        data = chrome.call('Page.printToPDF', printBackground=True, preferCSSPageSize=True)
        (OUT / 'speed_p_66_ko.pdf').write_bytes(b64decode(data['data']))
