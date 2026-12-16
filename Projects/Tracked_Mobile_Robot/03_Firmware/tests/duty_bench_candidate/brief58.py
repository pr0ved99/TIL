"""One-page Korean explanation of the offline PC tests, from their saved output."""
import base64
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from verify import web

OUT = Path(__file__).resolve().parents[3]/'assets/logs/sensor_design/2026-12-16_sensor_link_58'


def render(data):
    cases = data['simulated_pairs']
    replay = data['synthetic_timing_with_saved_reports']
    assert replay['05-ZERO-4']['skipped'] and not replay['05-ZERO-5']['skipped']
    assert all(replay[f'05-ZERO-{i}']['sample_age_ms']==5 for i in (4,5))
    rows = []
    for k, label in [('ok-UP','정상 완료'), ('stop_ack_lost-RESTART','승인 응답 누락'),
                     ('stop_tel_lost-RESTART','상태 보고 누락')]:
        r = cases[k]
        assert r['phase'] in ('PASS','UNCONFIRMED')
        verdict = '정지 확인' if r['phase']=='PASS' else '정지 미확인'
        cells = []
        for event in ('ack','zero'):
            n=r['timing'][f'write_to_{event}_ms']
            cells.append('<td class="blank">수신 못 함</td>' if n is None else f'<td>{n} ms</td>')
        ms=r['timing']['write_to_end_ms']
        rows.append(f'<tr><td>{label}</td>'+''.join(cells)+f'<td>{ms} ms · {verdict}</td></tr>')
    return """<!doctype html><html lang="ko"><meta charset="utf-8">
    <style>
    @page{size:A4;margin:0}
    *{box-sizing:border-box}body{margin:0;padding:42px 46px;font:16px/1.65 "Noto Sans CJK KR",sans-serif;
    color:#183851;word-break:keep-all;font-variant-numeric:tabular-nums}
    header,footer,.row{display:flex;align-items:center;justify-content:space-between}
    header{font-size:13px;color:#006d62;font-weight:700;border-bottom:2px solid;padding-bottom:10px}
    h1{font-size:30px;line-height:1.4;letter-spacing:-1px;margin:22px 0 7px}
    h2{font-size:20px;margin:23px 0 6px;letter-spacing:-.5px}
    h2 span{color:#086960;margin-right:10px}
    p{margin:6px 0;color:#364f62}
    .row{gap:10px;margin:15px 0}
    .row div{flex:1;background:#eff4f7;font-size:14px;padding:13px 15px}
    .row b{display:block;font-size:16px;margin-bottom:4px}
    .row div:last-child{background:#e2f5ef;color:#09594f}
    table{width:100%;border-collapse:collapse;margin-top:13px;background:#f1f5f8}
    th,td{font-size:15px;text-align:center;padding:9px;border-bottom:2px solid white}
    th{background:#193e57;color:white;font-weight:600}
    th:first-child,td:first-child{text-align:left;padding-left:14px}
    td.blank{background:#fff0dc;color:#8f3b00;font-weight:700}
    aside{margin:21px 0;border-left:4px solid #086960;background:#eef7f5;padding:12px 16px;font-size:15px}
    .note,footer{font-size:13px;color:#536674}
    footer{border-top:1px solid #b1c5cf;padding-top:12px}
    </style>
    <header>TRACKED MOBILE ROBOT　 /　 SENSOR-LINK 58<span>2026. 12. 16　·　PC 모의 시험</span></header>
    <h1>보드 없이 어떻게 시험할 수 있을까?</h1>
    <p>엔코더를 직접 읽는 부분에 저장한 숫자를 넣고, 보드에서 쓰는 판정 코드를 노트북에서 실행한다. 입력 하나만 바꿔 결과가 달라지는지 반복해서 볼 수 있다.</p>
    <div class="row"><div><b>입력 준비</b>저장한 엔코더 값<br>가상 시계와 통신</div>→
    <div><b>PC에서 실행</b>STM32의 시험 로직<br>ESP32의 판정 로직</div>→
    <div><b>결과 비교</b>모터 출력 요청<br>화면 문구와 시각</div></div>
    <h2><span>01</span>출발 전에는 어떤 시각이 중요할까?</h2>
    <p>53회차 05번의 무효 보고를 다시 넣었다. 엔코더를 읽고 보고하기까지의 간격은 두 경우 모두 5 ms다. ESP32가 속도 0 명령을 처리하는 단계에서 ARM 승인 시각만 바꿨다.</p>
    <div class="row"><div><b>승인 후 4 ms에 보고</b>이번 무효 보고를 건너뛴다.<br>아직 출발은 허용하지 않는다.</div>
    <div><b>승인 후 5 ms에 보고</b>무효 보고를 건너뛸 기한이 끝났다.<br>출발 전에 시험을 중단한다.</div></div>
    <p class="note">4 ms와 5 ms는 PC에 넣은 가정이다. 당시 실물의 ARM 승인 시각은 저장되지 않았다.</p>
    <h2><span>02</span>같은 ‘정지 미확인’도 원인이 다르다</h2>
    <p>정지 요청을 보낸 뒤 필요한 두 메시지 중 하나씩 빼 봤다. 아래 시간은 가상 ESP32가 정지 요청을 보낸 순간부터 계산했다.</p>
    <table><thead><tr><th>PC 시험 조건</th><th>정지 승인 응답</th><th>양쪽 속도 0 보고</th><th>최종 판정</th></tr></thead><tbody>""" + ''.join(rows) + """</tbody></table>
    <aside><b>승인 응답</b>은 명령을 받아들였다는 뜻이다. <b>상태 보고</b>에는 출력과 측정 속도가 들어 있다. 둘 중 하나라도 제때 확인하지 못하면 같은 결과가 뜬다. 새 기록 형식으로 어느 쪽이 빠졌는지 구분할 수 있다.</aside>
    <footer>저장 기록 재생과 PC 모의 시험 결과<span>실제 통신 지연과 제동 시간은 별도 측정 필요</span></footer></html>"""


if __name__=='__main__':
    html = render(json.loads((OUT/'simulation.json').read_text()))
    with TemporaryDirectory() as tmp, web.Chrome(Path(tmp)) as browser:
        browser.page(html)
        browser.evaluate('document.fonts.ready.then(()=>true)')
        result = browser.call('Page.printToPDF', printBackground=True, preferCSSPageSize=True)
        (OUT/'how_pc_test_ko.pdf').write_bytes(base64.b64decode(result['data']))
