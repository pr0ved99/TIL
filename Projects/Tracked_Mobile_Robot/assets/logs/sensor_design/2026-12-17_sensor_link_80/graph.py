"""Korean one-page chart generated only from 76 USB measurements."""
import csv
from pathlib import Path
import cairo

HERE=Path(__file__).resolve().parent
def load(name):
    with (HERE/name).open() as f:
        return list(csv.DictReader(f))

traces=load('intervals.csv')
W,H=1020,800
surface=cairo.PDFSurface(str(HERE/'forward_80_ko.pdf'),W,H)
surface.set_metadata(cairo.PDF_METADATA_TITLE,'공중 전진 320 CPS · OFF 완료와 P 조기 중단')
ctx=cairo.Context(surface)
ink,muted='172E45','415B72'
left,right='00659C','C64C17'
grid,paper='DCE4EB','FFFFFF'
def color(c):
    ctx.set_source_rgb(*(v/255 for v in bytes.fromhex(c)))
def box(x,y,w,h,c):
    color(c)
    ctx.rectangle(x,y,w,h)
    ctx.fill()
def label(x,y,t,size=13,c=ink,bold=False,align=0):
    ctx.select_font_face('Noto Sans CJK KR',cairo.FONT_SLANT_NORMAL,
                        cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    extent=ctx.text_extents(t)
    color(c)
    ctx.move_to(x-extent.x_advance*align,y)
    ctx.show_text(t)
def line(x,y,a,b,c=grid,w=1):
    color(c)
    ctx.set_line_width(w)
    ctx.move_to(x,y)
    ctx.line_to(a,b)
    ctx.stroke()
def number(n):
    return f'{float(n):.3f}'.rstrip('0').rstrip('.')

box(0,0,W,H,paper)
label(40,35,'TRACKED MOBILE ROBOT      /      SENSOR-LINK 80      /      2026.12.17',12,muted,True)
label(38,81,'OFF는 5초를 마쳤고, P는 15회 보고 후 멈췄다',28,ink,True)
label(40,116,'공중 전진   /   출발 9%   /   첫 카운트 변화부터 0.1초씩 측정한 속도 (CPS)',14,muted)
def means(data,start,end):
    selected=[v for v in data if start < int(v['from_first_change_ms']) <= end]
    assert len(selected)==(end-start)//100
    return [sum(int(v[key]) for v in selected)/len(selected) for key in ('left_cps','right_cps')]
gaps=[]
for x,col,title in [(695,left,'왼쪽'),(782,right,'오른쪽'),(880,ink,'목표 320')]:
    if col==ink:ctx.set_dash([4,3])
    line(x,111,x+22,111,col,2.3)
    ctx.set_dash([])
    label(x+28,116,title,12,col,True)
line(40,138,980,138,ink,1.3)
for j,(mode,name,info,span) in enumerate([
    ('OFF','OFF   기본 출력','5초 완료   ·   보고 47회',5),
    ('P','P   현재 오차 보정','조기 중단   ·   보고 15회',2)]):
    x0=40+483*j
    label(x0,174,name,17,ink,True)
    label(x0+452,174,info,13,muted,True,1)
    def X(t):return x0+36+t/span*408
    def Y(v):return 405-v*0.34
    box(X(.5),Y(600),X(1.8)-X(.5),Y(0)-Y(600),'EDF5F4')
    for k in (0,100,200,300,400,500,600):
        label(x0+28,Y(k)+4,str(k),11,muted,False,1)
        line(X(0),Y(k),X(span),Y(k))
    for i in range(6):
        t=i*span/5
        line(X(t),Y(600),X(t),Y(0),grid,.6)
        label(X(t),427,number(t)+('초' if i==5 else ''),11,muted,False,.5)
    ctx.set_dash([4,3])
    line(X(0),Y(320),X(span),Y(320),ink,1.3)
    ctx.set_dash([])
    series=[v for v in traces if v['mode']==mode and 0<int(v['from_first_change_ms'])<=span*1000]
    for key,col in [('left_cps',left),('right_cps',right)]:
        color(col)
        ctx.set_line_width(2.2)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        for idx,v in enumerate(series):
            t=int(v['from_first_change_ms'])/1000
            y=Y(int(v[key]))
            (ctx.line_to if idx else ctx.move_to)(X(t-.1),y)
            ctx.line_to(X(t),y)
        ctx.stroke()
    a,b=means(series,500,1800)
    gaps.append(abs(a-b))
    if mode=='OFF':
        l,r=means(series,500,4500)
        caption=f'중간 4초 평균   ·   좌 {l:.0f}   /   우 {r:.0f} CPS'
    else:
        caption='처음 2초 확대   ·   1.8초 구간에서 좌 320 / 우 220 CPS'
    label(x0+20,459,caption,13,ink,True)
box(40,486,940,112,'EDF5F4')
label(60,517,'두 시험에서 같은 구간만 보면   /   음영 표시한 0.5~1.8초',16,ink,True)
label(60,550,f'좌우 평균 속도 차이는 OFF에서 {gaps[0]:.1f} CPS, P에서 {gaps[1]:.1f} CPS였다. 각 시험에서 0.1초 구간 13개를 사용했다.',14,ink)
label(60,577,'P는 끝까지 돌지 못했다. 한 번씩 짧게 관찰한 값으로 보정 효과나 직진 성능을 확정할 수 없다.',14,ink)
label(40,640,'P는 왜 멈췄나',17,ink,True)
label(40,673,'STM32가 새 출력을 적용하려는 순간 처리 중인 수신 데이터가 있어 출력을 껐다. 중단 사유는 rx_update였다.',14)
label(40,701,'PC에서 유지 명령의 일부만 도착하게 했을 때 같은 중단이 나타났다. 실제 명령의 내용과 도착 시점은 기록에 없다.',13,muted)
label(40,728,'두 그래프의 가로축 범위가 다르다. 0초는 USB에서 처음 카운트가 변한 시점이며, 표시한 속도는 각 구간의 평균이다.',12,muted)
line(40,754,980,754)
label(40,780,'실측     forward_usb.txt      /      browser.txt      /      after.jsonl                         PC 재현     replay.csv',11,muted)
label(980,780,'80     /     01',11,muted,True,1)
surface.finish()
