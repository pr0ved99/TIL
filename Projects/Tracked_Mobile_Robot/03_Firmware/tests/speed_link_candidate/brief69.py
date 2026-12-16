"""One-page Korean explanation, generated locally from the test CSV files."""
from base64 import b64decode
import csv
from pathlib import Path
from tempfile import TemporaryDirectory

from check_p69 import OUT
from brief65 import STYLE, web


def read(name):
    with (OUT / name).open(encoding='utf8', newline='') as f:
        return list(csv.DictReader(f))


def page():
    updates = [r for r in read('updates.csv') if r['goal_cps'] == '320']
    cases = read('cases.csv')
    good = [r for r in cases if r['verdict'] == 'PASS' and r['requested_cps']]
    trace, = [r for r in good if r['case'] == 'change' and r['direction'] == '1']
    changes = read('reopen.csv')
    rows = ''
    for i, label in [(0,'왼쪽만 느림'), (2,'속도가 바뀌는 중'), (3,'오른쪽이 느림'), (6,'마지막 보정')]:
        r = updates[i]
        rows += f"""<tr><td>{r['since_start_ms']} ms</td><td>{label}</td><td>{r['lc']} / {r['rc']}</td>
        <td class="l"><b>{int(r['left_pm'])/10:.1f}%</b></td>
        <td class="r"><b>{int(r['right_pm'])/10:.1f}%</b></td></tr>"""
    return f"""<!doctype html><html lang="ko"><meta charset="utf-8"><title>목표 속도와 좌우 출력 확인</title>
    <style>{STYLE}
    h2{{margin-top:30px}}td,th{{padding:9px 11px}}td:nth-child(2),th:nth-child(2){{text-align:left}}
    p{{line-height:1.62}} .grid{{margin:16px 0}} .plot{{padding:16px 22px}}
    .plot strong{{font-size:28px}} .plot span{{float:right;padding-top:9px}}
    </style><article><header><span>TRACKED MOBILE ROBOT　 /　 SENSOR-LINK 69</span>
    <span>2026. 12. 17　 ·　 PC 모의 시험</span></header>
    <h1>같은 속도를 요청했는데 왜 좌우 출력이 다를까?</h1>
    <p>ESP32가 양쪽 목표를 초당 320카운트(CPS)로 보내면 STM32가 각 궤도의 속도 차이만큼 출력을 조절한다. 보정할 때마다 속도와 적용한 출력을 돌려주면 ESP32가 같은 시점의 상태 보고와 대조한다.</p>
    <h2>1　전진 시험 한 번을 따라가 보기</h2>
    <table><tr><th>출발 후</th><th>상태</th><th>좌 / 우 CPS</th><th>왼쪽 출력</th><th>오른쪽 출력</th></tr>
    <tr><td>0 ms</td><td>고정 출력으로 출발</td><td>—</td><td class="l">7.0%</td><td class="r">7.0%</td></tr>
    {rows}
    <tr><td>1,000 ms</td><td>출력 해제</td><td>—</td><td class="l">0%</td><td class="r">0%</td></tr></table>
    <small>STM32의 모의 시각을 기준으로 주요 순간만 골랐다. 속도는 PC에서 넣은 가상 엔코더 값이다.</small>
    <aside>670 ms에 왼쪽은 목표보다 40 CPS 빠르고 오른쪽은 60 CPS 느리다. 그래서 기준 출력 약 7.0%에서 왼쪽은 0.4%p 내리고 오른쪽은 0.6%p 올렸다.</aside>
    <h2>2　출력과 시험 결과를 어떻게 확인했나?</h2>
    <p>이 예시에서 ESP32는 DISARM 전송 {trace['stop_ack_ms']} ms 뒤 응답을 받았다. {trace['off_ms']} ms와 {trace['pair_ms']} ms에 양쪽 출력과 속도가 0이고 엔코더 카운트도 같아 완료로 판정했다. 응답을 빼면 정지 미확인으로 남았다.</p>
    <div class="grid"><div class="plot"><span>목표 속도 시험 완료</span><strong class="l">{len(good)}건</strong></div>
    <div class="plot"><span>출력·속도 보고 일치</span><strong class="r">{sum(int(r['updates']) for r in good)}쌍</strong></div></div>
    <h2>3　다음 시험으로 넘어가도 값이 남지 않았나?</h2>
    <p>재부팅 없이 목표를 바꾸거나 고정 듀티와 속도 제어를 전환한 {len(changes)}개 조합 모두 새 회차의 출력과 결과를 확인했다. 실제 모터가 목표 속도를 따라가는지는 실물 측정이 필요하다.</p>
    <footer><span>근거　 /　 updates.csv　 ·　 cases.csv　 ·　 reopen.csv　 ·　 example.log</span><span>01　 /　 01</span></footer>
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
        (OUT / 'speed_p_69_ko.pdf').write_bytes(b64decode(data['data']))
