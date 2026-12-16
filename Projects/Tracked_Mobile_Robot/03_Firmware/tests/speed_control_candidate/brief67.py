"""One-page local explanation of the host-only rolling speed candidate."""
from base64 import b64decode
from pathlib import Path
from tempfile import TemporaryDirectory

from check_p67 import OUT, ref
from brief65 import STYLE, web


def page():
    demo = [r for r in ref.read(OUT / 'nominal_c.csv')
            if r['direction'] == 'F' and r['end_ms'] == '3100']
    controls = ''.join(f"<tr><td>{'왼쪽' if r['side']=='L' else '오른쪽'}</td>"
                       f"<td>{r['target']}</td><td>{r['prev_cps']}</td><td>{r['error']}</td>"
                       f"<td><b>{r['c_request']}‰</b></td></tr>" for r in demo)
    sample, = [r for r in ref.read(OUT / 'alignment.csv')
               if r['direction'] == '1' and r['phase_ms'] == '50']
    lines = ''
    for i, (name, speed, value, color) in enumerate([
        ('STM32 속도', 'reported_cps', 'via_report_pm', '#086495'),
        ('별도 카운트 계산', 'derived_cps', 'via_count_pm', '#ad4716'),
        ('다음 갱신에 맞춤', 'aligned_cps', 'aligned_request_pm', '#167369')]):
        x, y = 195 + 131*i, 57 + 61*i
        lines += f"""<text x="10" y="{y+24}">{name}</text>
        <rect x="{x}" y="{y}" width="262" height="36" rx="5" fill="{color}"/>
        <text x="{x+131}" y="{y+25}" style="fill:white;font-weight:700" text-anchor="middle">
        {100+i*50}~{200+i*50} ms</text>
        <text x="900" y="{y+24}" style="fill:{color};font-weight:700" text-anchor="end">
        {sample[speed]} CPS → {sample[value]}‰</text>"""
    axis = ''.join(f'<path d="M{195+131*i} 39v192" stroke="#c6d5df" stroke-dasharray="4 3"/>'
                   f'<text x="{195+131*i}" y="27" text-anchor="middle">{100+i*50}</text>'
                   for i in range(5))
    return f"""<!doctype html><html lang="ko"><meta charset="utf-8">
    <title>속도 보정과 엔코더 시각 검증</title>
    <style>{STYLE}svg text{{font-size:19px}}svg{{display:block;margin:18px 0 12px}}
    h2{{margin-top:27px}}td,th{{padding:9px 16px}}p{{line-height:1.65}}</style>
    <article><header><span>TRACKED MOBILE ROBOT　 /　 SENSOR-LINK 67</span>
    <span>2026. 12. 17　 ·　 C 후보 PC 검증</span></header>
    <h1>같은 100 ms라도 측정한 구간이 중요하다</h1>
    <p>한쪽 궤도가 목표보다 느리면 그쪽 출력을 더한다. 속도를 어느 구간에서 재느냐에 따라 보정량이 달라진다. 이 문서의 출력은 PC에서 계산한 요청값이다.</p>
    <h2>1　목표 320 CPS로 바꿀 때의 P 제어</h2>
    <p>기본 듀티 70.376‰에 속도 오차 × 0.10을 더한 뒤 한 번만 반올림한다.</p>
    <table style="margin-top:13px"><tr><th>궤도</th><th>목표 CPS</th><th>직전 CPS</th>
    <th>오차 CPS</th><th>C 계산 결과</th></tr>{controls}</table>
    <small>66회차 모의 전진 기록 기준　 /　 CPS는 초당 엔코더 카운트다. 듀티 72‰는 7.2%다.</small>
    <h2>2　측정 시작이 50 ms 어긋나는 예</h2>
    <p>아래는 200 ms에 속도가 300에서 180 CPS로 떨어지는 가상 상황이다. 목표는 300 CPS로 유지했다. 같은 궤도를 봐도 감속을 얼마나 포함했는지에 따라 결과가 다르다.</p>
    <svg viewBox="0 0 930 237" width="100%">{axis}{lines}</svg>
    <aside><b>두 시계를 맞췄다.</b> 두 엔코더가 함께 속도를 갱신한 시각부터 카운트를 세고, 다음 갱신 때 같은 구간의 속도를 비교한다. 시각 또는 계산값이 맞지 않으면 양쪽 요청을 0으로 만든다.</aside>
    <h2>3　어디까지 확인했나</h2>
    <p>66회차 288조건에서 좌우 요청 69,120개를 대조했다. 69,109개는 제한 전 수식과 일치했고 11개는 100‰ 상한에서 제한됐다. 정지·권한·기한·방향·출력 등을 포함한 C 검사 152건이 통과했다.</p>
    <small>실제 구동 중 재현 여부는 미확인이다. 이 후보는 이미 양쪽이 도는 상태만 다룬다. 실제 보드의 펌웨어와 구동 조건은 유지했다. 60~79‰는 앞선 시뮬레이터에만 사용한 범위다.</small>
    <footer><span>근거　 /　 nominal_c.csv　 ·　 alignment.csv　 ·　 checks.txt</span><span>01　 /　 01</span></footer>
    </article></html>"""


if __name__ == '__main__':
    with TemporaryDirectory() as tmp, web.Chrome(Path(tmp)) as chrome:
        chrome.page(page())
        chrome.evaluate('document.fonts.ready.then(()=>true)')
        if not chrome.evaluate('''document.querySelector("footer").getBoundingClientRect().top
            - document.querySelector("footer").previousElementSibling.getBoundingClientRect().bottom > 10'''):
            raise ValueError('Report overlaps footer')
        data = chrome.call('Page.printToPDF', printBackground=True, preferCSSPageSize=True)
        (OUT / 'speed_p_67_ko.pdf').write_bytes(b64decode(data['data']))
