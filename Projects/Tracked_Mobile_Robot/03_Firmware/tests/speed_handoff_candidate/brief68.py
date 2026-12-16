"""One-page summary from the native host fixtures. No robot connection."""
from base64 import b64decode
import csv
from pathlib import Path
from tempfile import TemporaryDirectory

from check_p68 import OUT
from brief65 import STYLE, web


def read(name):
    with (OUT / name).open(encoding='utf8', newline='') as f:
        return list(csv.DictReader(f))


def page():
    selected = [r for r in read('timeline.csv') if r['case'] == 'change'
                and r['direction'] == '1' and r['variant'] == 'candidate']
    labels = ['고정 출력으로 출발', 'P 제어로 전환', '왼쪽만 더 느림', '오른쪽이 더 느려짐', '출력 해제', '정지 확인 후 종료']
    rows = ''
    for r, label in zip(selected[:4] + selected[-2:], labels, strict=True):
        dt = int(r['ms']) - int(selected[0]['ms'])
        rows += f"""<tr><td>{dt:,} ms</td><td>{label}</td>
          <td>{r['cps_left']} / {r['cps_right']}</td>
          <td class="l"><b>{int(r['pm_left'])/10:.1f}%</b></td>
          <td class="r"><b>{int(r['pm_right'])/10:.1f}%</b></td></tr>"""
    cases = read('cases.csv')
    def missing(variant):
        runs = [r for r in cases if r['variant'] == variant and r['case'] in ('normal', 'legacy')]
        return f"{sum(int(r['result_frames']) == 0 for r in runs)} / {len(runs)}"
    return f"""<!doctype html><html lang="ko"><meta charset="utf-8"><title>속도 제어 전환 검사</title>
    <style>{STYLE}
    h2{{margin-top:31px}}td,th{{padding:9px 11px}}td:nth-child(2),th:nth-child(2){{text-align:left}}
    p{{line-height:1.66}} .grid{{margin:16px 0}} .plot{{padding:16px 22px}}
    .plot strong{{font-size:29px}} .plot span{{float:right;padding-top:9px}}
    </style><article><header><span>TRACKED MOBILE ROBOT　 /　 SENSOR-LINK 68</span>
    <span>2026. 12. 17　 ·　 PC 모의 시험</span></header>
    <h1>두 궤도가 돌기 시작하면 언제 출력을 바꿀까?</h1>
    <p>왼쪽과 오른쪽의 목표를 각각 초당 320카운트(CPS)로 정했다. 양쪽 회전을 확인하고 속도 제어로 전환한 뒤, 새로 측정한 100 ms 구간부터 각 궤도의 속도 오차에 따라 출력을 조절한다.</p>
    <h2>1　출발부터 정지까지 한 번의 전진을 따라가 보기</h2>
    <table><tr><th>경과 시간</th><th>상태</th><th>좌 / 우 CPS</th><th>왼쪽 출력</th><th>오른쪽 출력</th></tr>
    {rows}</table>
    <small>출발 요청을 0 ms로 놓고 주요 시점만 표시했다. 400 ms부터 좌우 속도가 바뀌도록 가상 카운트를 넣었다. 실제 모터가 보정에 반응한 결과는 아직 측정하지 않았다.</small>
    <aside>1초는 출발 때부터 센다. 출력을 0으로 만든 시점에는 직전 속도가 남아 있다. 기존 정지 확인과 응답 확인을 마쳐야 시험이 끝난다.</aside>
    <h2>2　멈췄는데도 완료 보고가 빠진 이유</h2>
    <p>통신 유지 요청이 들어왔을 때 미리 계산한 결과가 ‘완료’이면 기존 코드는 보고를 보내기 전에 회차를 닫았다. PC 후보는 남은 명령을 처리한 뒤 완료를 한 번만 확정한다.</p>
    <div class="grid"><div class="plot"><span>기존 코드 · 보고 누락</span><strong class="r">{missing('original')}</strong></div>
    <div class="plot"><span>PC 후보 · 보고 누락</span><strong class="l">{missing('candidate')}</strong></div></div>
    <small>전진과 후진 각 20가지 시작 시점의 비교다. 실제 발생 확률이나 과거 브라우저 오류의 원인은 알 수 없다.</small>
    <h2>3　보드에 적용하기 전에 남은 일</h2>
    <p>ESP32와 STM32가 같은 모드와 목표를 선택했는지, 좌우 출력과 종료 결과를 정확히 주고받는지 PC에서 먼저 확인한다. 출발 7.0%와 Kp 0.10은 모의 시험용이다.</p>
    <footer><span>근거　 /　 timeline.csv　 ·　 cases.csv　 ·　 checks.txt</span><span>01　 /　 01</span></footer>
    </article></html>"""


if __name__ == '__main__':
    with TemporaryDirectory() as tmp, web.Chrome(Path(tmp)) as chrome:
        chrome.page(page())
        chrome.evaluate('document.fonts.ready.then(()=>true)')
        gap = chrome.evaluate('''document.querySelector("footer").getBoundingClientRect().top
            - document.querySelector("footer").previousElementSibling.getBoundingClientRect().bottom''')
        if gap < 10:
            raise ValueError(f'Insufficient footer gap: {gap}')
        data = chrome.call('Page.printToPDF', printBackground=True, preferCSSPageSize=True)
        (OUT / 'speed_p_68_ko.pdf').write_bytes(b64decode(data['data']))
