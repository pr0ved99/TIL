"""One printable page, using only results from the local test fixture."""
import base64
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from verify import web

PROJECT = Path(__file__).resolve().parents[3]
DATA = PROJECT / 'assets/logs/sensor_design/2026-12-16_sensor_link_54'
DEST = PROJECT / '07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Duty_54_ko.pdf'


def main():
    lines = (DATA / 'seek.txt').read_text().splitlines()
    assert len(lines) == 32 and sum('전 구간 미출발' in row for row in lines) == 2
    assert any('seek_retry' in row and '미출발 3 PASS' in row for row in lines)
    row = next(r for r in lines if r.startswith('left seek_start SEEK '))
    first, motion, missed = map(int, re.search(
        r'first −(\d+)‰ 판정 61 / 61 · 회전 (\d+) · 미출발 (\d+) PASS', row).groups())
    assert (first, motion, missed) == (56, 45, 16)
    cells = ''.join('<i class="%s"></i>' % ('off' if v < first else 'on') for v in range(40,101))
    html = """<!doctype html><html lang="ko"><meta charset="utf-8">
<title>저속 후진에서 첫 회전 찾기 · TMR 54</title><style>
@page{size:A4;margin:0}*{box-sizing:border-box}
body{margin:0;padding:44px 48px;color:#18334a;font:15px/1.58 "Noto Sans CJK KR",sans-serif;letter-spacing:-.28px;print-color-adjust:exact}
header,footer,.keys{display:flex;justify-content:space-between;align-items:center}
header,footer{font-size:13px;color:#356076;font-weight:600}
header{padding-bottom:14px;border-bottom:2px solid #24465c}
h1{font-size:33px;line-height:1.3;letter-spacing:-1.4px;margin:23px 0 10px}
h2{font-size:19px;margin:23px 0 9px}p{margin:7px 0}
em{font-style:normal;color:#006b64;font-weight:700}
section{border-radius:12px;background:#f1f5f9;padding:18px 21px;margin:18px 0}
.strip{display:flex;gap:2px;height:33px;margin:14px 0 4px}
i{flex:1;border-radius:2px}.off{background:#cf8931}.on{background:#008477}
.axis{position:relative;height:30px;font:13px/1.6 "Noto Sans CJK KR"}
.axis b{position:absolute}.axis b:nth-child(2){left:25.5%}.axis b:last-child{right:0}
.keys{font-weight:bold;color:#09665d}.keys span{color:#965707}
table{width:100%;border-collapse:collapse;font-size:14px}
td,th{padding:9px 10px;text-align:left;border-bottom:1px solid #d9e4ed}
th{background:#23455c;color:white;font-weight:500}td:first-child{white-space:nowrap;font-weight:bold}
.note{background:#fff6e8;border-left:4px solid #c58535;padding:13px 17px;margin:19px 0 16px;font-size:14px}
footer{border-top:1px solid #d3e0eb;padding-top:12px;font-size:12px}
</style><body>
<header><span>TMR　/　펌웨어 실습　54</span><span>2026.12.16　·　PC 모의 시험</span></header>
<h1>어느 듀티에서 처음 돌기 시작할까?</h1>
<p>후진을 4%에서 시작한다. 이전 방식은 0.5초 동안 출발하지 못하면 끝났다.<br>
새 탐색 모드에서는 1초 동안 정지한 단계도 기록하고 다음 값으로 넘어간다.</p>
<section>
<div class="keys"><span>미출발 @MISS@단계</span>첫 회전 −@FIRST@‰　·　회전 @MOVE@단계</div>
<div class="strip">@CELLS@</div><div class="axis"><b>−40‰</b><b>−@FIRST@‰</b><b>−100‰</b></div>
<p><b>그래프 읽기</b>　한 칸은 1초다. −56‰부터 가상 엔코더가 움직이도록 설정했다.<br>
부호는 방향을 뜻하고, 듀티의 크기는 4%에서 10%까지 0.1%p씩 커진다.</p>
</section>
<h2>연속과 단계별의 차이</h2>
<table><tr><th>시험 방식</th><th>요청 순서 (‰)</th><th>알고 싶은 것</th></tr>
<tr><td>연속 증가</td><td>−40 → −41 → −42 → …</td><td>출력을 이어서 올릴 때 첫 회전</td></tr>
<tr><td>정지 후 증가</td><td>−40 → 0 → −41 → 0 → …</td><td>매번 멈춘 뒤 다시 출발하는지</td></tr></table>
<p>단계별 모의 시험에서는 −41, −72, −100‰에서만 회전을 생략했다. 화면에는 세 값이 각각 미출발로 남았다. 첫 성공만 보고 이후 단계를 모두 성공으로 처리하면 이 차이를 놓친다.</p>
<h2>STM32는 무엇을 보고 다음 단계를 정할까?</h2>
<table><tr><th>엔코더가 보인 상태</th><th>판정과 동작</th></tr>
<tr><td>1초 내내 유효한 표본, 카운트 고정, 속도 0</td><td>미출발 기록 후 다음 단계로 진행</td></tr>
<tr><td>두 번 연속 100 ms 구간에서 후진 방향 일치</td><td>회전 확인 후 계속 감시</td></tr>
<tr><td>이미 돌던 궤도 정지, 반대쪽 움직임, 표본 이상</td><td>시험 중단 후 정지 확인</td></tr>
<tr><td>61단계 모두 미출발</td><td>끝까지 기록하고 회전 실패로 표시</td></tr></table>
<div class="note"><b>실물 확인은 다음 단계</b>　정지한 엔코더만으로 걸림과 낮은 출력을 구분하기 어렵다.
공중 고정 상태에서 한쪽씩 관찰한다. 이 예시로 바닥 주행의 출발값이나 최소 속도를 정할 수 없다.</div>
<footer><span>근거　check_seek.py　/　seek.txt　/　검증 56</span><span>설치판 53　·　54 빌드 및 실측 대기</span></footer></body></html>"""
    for k, v in [('CELLS',cells), ('FIRST',first), ('MISS',missed), ('MOVE',motion)]:
        html = html.replace('@'+k+'@',str(v))
    with TemporaryDirectory() as tmp, web.Chrome(Path(tmp)) as chrome:
        chrome.page(html)
        chrome.evaluate('document.fonts.ready.then(()=>true)')
        data = chrome.call('Page.printToPDF', printBackground=True, preferCSSPageSize=True)
        DEST.write_bytes(base64.b64decode(data['data']))


if __name__ == '__main__':
    main()
