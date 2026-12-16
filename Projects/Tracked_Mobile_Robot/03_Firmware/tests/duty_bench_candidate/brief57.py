"""Render the six-case Korean timing summary from the offline tables only."""
import base64
import csv
from pathlib import Path
from tempfile import TemporaryDirectory

from timing57 import OUT, MISSED
from verify import web


def rows():
    with (OUT/'stop_comparison.csv').open() as src:
        data = {x['run']: x for x in csv.DictReader(src)}
    directions = ['양쪽 후진', '오른쪽 후진', '양쪽 전진', '오른쪽 전진']
    for code, direction in zip(MISSED, directions, strict=True):
        r = data[code]
        cells = []
        for i in range(1, 5):
            l, right = int(r[f'l{i}']), int(r[f'r{i}'])
            tone = 'end' if not (l or right) else 'moving'
            cells.append(f'<td class="{tone}">{l} / {right}</td>')
        assert r['first_zero_number']=='4' and r['stm_to_zero_ms']==r['esp_to_zero_ms']=='300'
        yield f'<tr><td>{code}　{direction}</td>'+''.join(cells)+'</tr>'


def main():
    html = """<!doctype html><html lang="ko"><meta charset="utf-8">
    <style>
    @page {size:A4;margin:0}
    *{box-sizing:border-box}
    body{margin:0;padding:40px 43px;color:#132f44;font:15px/1.6 "Noto Sans CJK KR",sans-serif;
         word-break:keep-all;font-variant-numeric:tabular-nums}
    header,footer,.row{display:flex;align-items:center;justify-content:space-between}
    header{font-size:13px;font-weight:700;color:#086960;border-bottom:2px solid #126e69;padding-bottom:10px}
    h1{font-size:30px;line-height:1.32;letter-spacing:-1px;margin:21px 0 8px}
    h2{font-size:19px;margin:23px 0 5px;letter-spacing:-.5px}
    h2 span{color:#086960;margin-right:10px}
    p{margin:5px 0;color:#364f62}
    .key{display:flex;gap:12px;align-items:center;margin:11px 0}
    .key div{flex:1;padding:13px 14px;background:#eff4f7;color:#375162;font-size:13px}
    .key div b{display:block;color:#183e57;font-size:17px}
    .key div:last-child{background:#e4f4ef}.key div:last-child b{color:#076358}
    .key i{color:#57758a;font-size:21px}
    table{width:100%;border-collapse:collapse;margin-top:12px}
    td,th{padding:9px 11px;border-bottom:2px solid white;text-align:center}
    th{background:#1c4059;color:white;font-size:14px}
    td{font-weight:bold;background:#eff4f7}
    th:first-child,td:first-child{text-align:left}
    .moving{color:#954113;background:#fff2e7}.end{color:#086154;background:#def3eb}
    aside{margin-top:15px;border-left:4px solid #096c61;background:#f0f7f6;padding:13px 18px}
    .note,footer{font-size:13px;color:#536674}
    footer{border-top:1px solid #b1c5cf;padding-top:10px;margin-top:20px}
    </style>
    <header>SENSOR-LINK　57　 /　 PC 재생 분석 <span>2026. 12. 16　·　공중 시험 6건</span></header>
    <h1>출발 전에는 왜 멈췄고, 정지 확인은 왜 늦었나</h1>
    <p>53회차의 왼쪽·오른쪽 궤도 기록을 다시 읽었다. 출발 전 두 건은 새 엔코더 표본을 확인하지 못했고, 정지 미확인 네 건은 양쪽 속도가 함께 0으로 보고되기까지 시간이 걸렸다.</p>
    <h2><span>01</span>출발 전 중단　·　기록 05, 15</h2>
    <div class="key"><div><b>ARM 승인</b>이전 표본 무효화</div><i>→</i>
    <div><b>첫 상태 보고</b>엔코더 무효 · PWM 0</div><i>→</i>
    <div><b>100 ms 뒤 보고</b>새 표본 유효 · 해제 상태</div></div>
    <p>첫 보고 시점에 엔코더 표본은 5 ms 전 값이었다. 정상 출발한 두 기록도 같았다. 코드가 비교하는 기준은 ARM 승인 시각이며, 이 시각은 기록에 없어 어느 조건에서 중단됐는지 확정할 수 없다.</p>
    <h2><span>02</span>정지 미확인　·　첫 DISARMED 보고 이후의 좌 / 우 속도</h2>
    <p class="note">STM32 보고 시각 기준　·　CPS는 초당 엔코더 카운트　·　아래 모든 칸에서 좌우 PWM은 0</p>
    <table><thead><tr><th>기록과 시험 방향</th><th>첫 보고</th><th>+100 ms</th><th>+200 ms</th>
    <th>+300 ms</th></tr></thead><tbody>""" + ''.join(rows()) + """</tbody></table>
    <p class="note">01은 52회차 펌웨어로 측정했다. 11은 오른쪽 출발 실패, 나머지 세 건은 오른쪽 회전 멈춤으로 중단됐다.</p>
    <aside><b>정지 확인 기한은 첫 보고보다 앞선 정지 요청에서 시작한다.</b><br>
    네 건 모두 첫 보고부터 300 ms가 지나야 양쪽 속도가 동시에 0이었다. ESP32가 보고를 받은 시각으로도 간격은 300 ms였다. 기존 코드는 300 ms에 이미 기한이 끝난다.</aside>
    <h2><span>03</span>해석할 때 주의할 점</h2>
    <p>예를 들어 03번은 오른쪽 카운트가 두 번째와 세 번째 보고에서 같았지만 속도는 20에서 10 CPS로 바뀌었다. 누적 카운트는 5 ms마다 읽고 속도는 100 ms 구간으로 계산한다. 표의 300 ms로 실제 제동 시간을 알 수 없다.</p>
    <p><b>54회차 비교 기록 네 건</b>은 첫 보고에서 양쪽 속도가 0이었고 다음 보고에서 오른쪽 속도가 잠깐 잡혔다. ‘정지 확인’은 조건을 만족한 표본이 한 번 있었다는 뜻이다.</p>
    <footer>Tracked Mobile Robot　 /　 원본 53회차 · 비교 54회차<span>로봇 구동 및 펌웨어 변경 없음</span></footer>
    </html>"""
    with TemporaryDirectory() as tmp, web.Chrome(Path(tmp)) as chrome:
        chrome.page(html)
        chrome.evaluate('document.fonts.ready.then(()=>true)')
        data = chrome.call('Page.printToPDF', printBackground=True, preferCSSPageSize=True)
        (OUT/'timing_57_ko.pdf').write_bytes(base64.b64decode(data['data']))


if __name__ == '__main__':
    main()
