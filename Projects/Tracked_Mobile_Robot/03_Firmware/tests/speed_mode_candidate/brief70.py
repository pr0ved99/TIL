"""Make a one-page Korean report from the saved test data, without a network."""
from argparse import ArgumentParser
from base64 import b64decode
import csv
from pathlib import Path
from tempfile import TemporaryDirectory

from stage70 import OUT
from brief65 import STYLE, web


def page(folder):
    def rows(name):
        with (folder/name).open(encoding='utf8',newline='') as f:
            return list(csv.DictReader(f))
    stats={r['mode']:r for r in rows('fixed_summary.csv') if r['delay_ms']=='all'}
    count=int(stats['P']['n'])
    assert list(stats)==['OFF','P','PI'] and count==108
    colors={'OFF':'#607588','P':'#14659a','PI':'#077b6b'}
    exits=rows('exclusions.csv')
    gap=sum(bool(r['PI_exit_ms']) for r in exits)
    pairs=rows('fixed_pairs.csv')
    assert len(pairs)==count
    def bars(field, label):
        values={m:float(v[field]) for m,v in stats.items()}
        series=''
        for m,value in values.items():
            series+=f"""<div class="item"><b>{m}</b><div class="axis">
            <div style="background:{colors[m]};width:{100*value/max(values.values()):.3f}%"></div>
            </div><strong>{value:.2f}</strong></div>"""
        return f'<div class="plot"><h3>{label}<small>CPS</small></h3>{series}</div>'
    gain={m:100*(1-float(stats[m]['mae_cps'])/float(stats['OFF']['mae_cps'])) for m in ('P','PI')}
    records=rows('changes.csv')
    body=''
    for update in ('1','4','7'):
        choices={r['mode']:r for r in records if r['goal_cps']=='320' and r['update']==update}
        assert len(choices)==3 and len({(r['left_cps'],r['right_cps']) for r in choices.values()})==1
        data=choices['OFF']
        body+=f"""<tr><td>{update}회차</td><td>{data['left_cps']} / {data['right_cps']}</td>"""
        for mode,r in choices.items():
            body+=f"""<td style="color:{colors[mode]}">{int(r['left_pm'])/10:.1f} / {int(r['right_pm'])/10:.1f}%</td>"""
        body+='</tr>'
    pi=stats['PI']
    return f"""<!doctype html><html lang="ko"><meta charset="utf-8">
    <title>속도 보정 효과 비교 · PC 모의 시험</title>
    <style>{STYLE}
    h2{{margin-top:27px;margin-bottom:9px}}h3{{font-size:20px}}h3 small{{margin:0}}
    .item{{display:grid;grid-template-columns:50px 1fr 76px;align-items:center;gap:9px;margin:15px 0}}
    .item strong{{text-align:right}}.axis{{background:#eff3f5;height:23px}}.axis div{{height:100%}}
    .plot{{padding:15px 20px 8px}}.grid{{margin-top:16px}}td,th{{padding:8px 14px}}
    .tag{{color:#096f62;font-weight:700}}h1{{margin-top:22px}}
    </style><article>
    <header><span>TRACKED MOBILE ROBOT　 /　 SENSOR-LINK 70</span><span>2026. 12. 17　 ·　 PC 모의 시험</span></header>
    <h1>속도 보정으로 오차가 얼마나 줄었을까?</h1>
    <p>목표를 고정한 {count}조건에서 기본 출력만 쓰는 OFF에 비해 평균 속도 오차가
    <b class="l">P에서 {gain['P']:.1f}%</b>, <b class="tag">PI에서 {gain['PI']:.1f}%</b> 줄었다.
    실제 궤도에서 확인할 첫 비교 대상은 OFF와 P다.</p>
    <h2>1　이미 회전 중인 궤도에서 같은 속도를 유지할 때</h2>
    <div class="grid">{bars('mae_cps','목표와 실제 속도 차이의 평균')}{bars('gap_cps','왼쪽과 오른쪽 속도 차이의 평균')}</div>
    <small>두 그래프 모두 차이의 절댓값을 평균했다. 가로축은 각각 0부터 해당 그래프의 최댓값까지다.
    전후진 2방향 × 목표 3개 × 실측 기반 곡선 3개 × 가정한 반응 시간 3개 × 추가 지연 2개.
    목표는 280·300·320 CPS이며 100 ms마다 7번 비교했다. 출발과 정지는 이 그래프에서 제외했다.</small>
    <h2>2　같은 가상 엔코더 값을 넣으면 출력은 어떻게 달라질까?</h2>
    <p>목표 320 CPS에서 왼쪽이 빠르고 오른쪽이 느리면 보정 방향이 갈린다.
    같은 오차가 이어진 4~7회차에 PI는 누적된 오차까지 반영했다.</p>
    <table><tr><th>보정 보고</th><th>입력 CPS</th><th>OFF 출력</th><th>P 출력</th><th>PI 출력</th></tr>
    {body}</table>
    <small>수치는 왼쪽 / 오른쪽 순서다. 여기서는 같은 입력에 대한 출력 계산만 대조했다.
    위 그래프는 계산된 출력에 따라 모의 속도가 달라진 별도 시험이다.</small>
    <h2>3　지금 실물에 적용한다면</h2>
    <p>고정 목표에서 PI는 P보다 {pi['better_p']}조건에서 좋았고, {pi['same_p']}조건에서 같았으며
    {pi['worse_p']}조건에서 나빴다. 나빠진 두 조건은 모두 전진 280 CPS에 100 ms 지연이 있었다.</p>
    <aside><b>우선 OFF와 P의 실물 응답을 비교한다.</b> 목표를 여러 번 바꾼 별도 모의 시험에서
    PI는 {len(exits)}조건 중 {gap}조건에서 실측 곡선 범위(6.0~7.9%) 밖의 출력을 요청했다.
    해당 구간의 속도는 추정하지 않았다. 지면 주행과 Nav2 도착 성능은 아직 측정하지 않았다.</aside>
    <footer><span>fixed_summary.csv　 /　 changes.csv　 /　 exclusions.csv</span><span>01　 /　 01</span></footer>
    </article></html>"""


def report(folder):
    with TemporaryDirectory() as tmp, web.Chrome(Path(tmp)) as chrome:
        chrome.page(page(folder))
        chrome.evaluate('document.fonts.ready.then(()=>true)')
        gap=chrome.evaluate('''document.querySelector('footer').getBoundingClientRect().top
            - document.querySelector('aside').getBoundingClientRect().bottom''')
        if gap<12:
            raise ValueError(f'Insufficient footer gap: {gap}')
        data=chrome.call('Page.printToPDF',printBackground=True,preferCSSPageSize=True)
        (folder/'speed_modes_70_ko.pdf').write_bytes(b64decode(data['data']))


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--out',type=Path,default=OUT)
    report(parser.parse_args().out)
