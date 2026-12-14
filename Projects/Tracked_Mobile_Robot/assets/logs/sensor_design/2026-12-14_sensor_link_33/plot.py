"""Small multiples for the VS Code Markdown preview. Shared axes in each panel."""
from html import escape
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
traces={(e['run'],e['block']):e for e in json.loads((HERE/'traces.json').read_text())}
blue='#175aae'
green='#008469'
ink='#142f44'
muted='#4e6578'
doc=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1060 808" width="1060" height="808">',
     '<title>제자리 좌회전과 곡선에서 측정한 좌우 엔코더 속도</title>',
     '<rect width="1060" height="808" rx="16" fill="#f1f5f7"/>',
     '<g font-family="Noto Sans CJK KR, Malgun Gothic, sans-serif">']


def label(x,y,text,size=15,weight=400,color=ink,anchor='start'):
    doc.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
               f'fill="{color}" text-anchor="{anchor}">{escape(text)}</text>')


def graph(x,y,key,title,detail):
    e=traces[key]
    doc.append(f'<rect x="{x}" y="{y}" width="494" height="198" rx="12" fill="white"/>')
    label(x+17,y+30,title,18,700)
    label(x+17,y+55,detail,15,400,muted)
    x0,y0=x+64,y+164
    for v in (0,500,1000):
        yy=y0-v*.083
        label(x+52,yy+5,str(v),13,400,muted,'end')
        doc.append(f'<path d="M{x0} {yy}h401" stroke="#d8e1e7"/>')
    for t in range(5):
        label(x0+88*t,y+186,str(t)+'초',13,400,muted,'middle')
    for side,color in [(1,blue),(2,green)]:
        pts=[(x0+r[0]/1000*88,y0-abs(r[side])*.083) for r in e["cps"]]
        assert all(x0<=a<=x+465 and y+63<=b<=y0 for a,b in pts)
        marks=' '.join(f'{a:.1f},{b:.1f}' for a,b in pts)
        doc.append(f'<polyline points="{marks}" stroke="{color}" stroke-width="2.6" fill="none"/>')
        doc.append(f'<circle cx="{pts[-1][0]:.1f}" cy="{pts[-1][1]:.1f}" r="4" fill="{color}"/>')


label(28,39,'같은 15%에서도 오른쪽 궤도 반응이 달랐어',25,700)
label(28,68,'첫 PWM 보고부터 측정한 엔코더 속도 크기 · 단위 CPS(초당 카운트)',16,400,muted)
label(825,42,'● 왼쪽',17,700,blue)
label(928,42,'● 오른쪽',17,700,green)
for i,args in enumerate([
    (('lift15',1),'공중 · 제자리 좌회전 15%','오른쪽 중앙값 800 CPS'),
    (('G5',1),'초기 지상 · 제자리 좌회전 15%','짧은 기록이 끝날 때까지 양쪽 회전이 이어졌어.'),
    (('floor15',2),'후속 지상 · 제자리 좌회전 15%','오른쪽이 돌기 시작했지만 36개 표본 중 35개가 0이야.'),
    (('turn20',1),'후속 지상 · 제자리 좌회전 20%','오른쪽 중앙값 550 CPS'),
    (('11',4),'공중 · 우회전 곡선 15% / 5%','이미 돌던 오른쪽 출력을 15%에서 5%로 낮췄어.'),
    (('19',31),'바닥 · 우회전 곡선 15% / 5%','오른쪽 누적 카운트가 마지막 2.10초간 그대로였어.')]):
    graph(26+i%2*514,90+i//2*213,*args)
label(28,755,'중앙값과 0인 표본 수는 처음 0.5초를 뺀 값이야. 선이 끝난 뒤의 상태는 그리지 않았어.',16,400,muted)
label(28,782,'곡선은 왼쪽 / 오른쪽 출력 순서야. 초기와 후속 시험의 바닥·장력·전원 조건이 같다고 가정하지 않았어.',15,400,muted)
doc.append('</g></svg>')
(HERE/'speed.svg').write_text('\n'.join(doc)+'\n')
