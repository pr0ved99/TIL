"""Korean one-page chart generated only from 76 USB measurements."""
import csv
from pathlib import Path
import cairo

HERE=Path(__file__).resolve().parent
def load(name):
    with (HERE/name).open() as f:
        return list(csv.DictReader(f))

rows=load('summary.csv')
traces=load('intervals.csv')
W,H=1020,800
surface=cairo.PDFSurface(str(HERE/'start_76_ko.pdf'),W,H)
surface.set_metadata(cairo.PDF_METADATA_TITLE,'출발 9% 실측 · 300 CPS는 어디에 쓰였나')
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
label(40,35,'TRACKED MOBILE ROBOT      /      SENSOR-LINK 76      /      2026.12.17',12,muted,True)
label(38,81,'9%에서 양쪽 모두 출발했고, P 시험은 도중에 멈췄다',28,ink,True)
label(40,116,'공중 전진   /   목표 300 CPS   /   STM32 엔코더의 100 ms 구간별 속도',14,muted)
for x,col,title in [(695,left,'왼쪽'),(782,right,'오른쪽'),(880,ink,'목표 300')]:
    if col==ink:ctx.set_dash([4,3])
    line(x,111,x+22,111,col,2.3)
    ctx.set_dash([])
    label(x+28,116,title,12,col,True)
line(40,138,980,138,ink,1.3)
for j,(mode,name,info,span) in enumerate([
    ('OFF','OFF   기본 출력','5초 완료   ·   보고 47회',5),
    ('P','P   현재 오차 보정','조기 중단   ·   보고 4회',1)]):
    x0=40+483*j
    label(x0,174,name,17,ink,True)
    label(x0+452,174,info,13,muted,True,1)
    def X(t):return x0+36+t/span*408
    def Y(v):return 405-v*0.34
    for k in (0,100,200,300,400,500,600):
        label(x0+28,Y(k)+4,str(k),11,ink if k==300 else muted,k==300,1)
        line(X(0),Y(k),X(span),Y(k))
    for i in range(6):
        t=i*span/5
        line(X(t),Y(600),X(t),Y(0),grid,.6)
        label(X(t),427,number(t)+('초' if i==5 else ''),11,muted,False,.5)
    ctx.set_dash([4,3])
    line(X(0),Y(300),X(span),Y(300),ink,1.3)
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
    caption=['중간 4초 평균   ·   좌 315.25   /   우 242 CPS','처음 1초 확대   ·   약 0.8초 뒤 카운트 변화 종료'][j]
    label(x0+20,459,caption,13,ink,True)
box(40,486,940,112,'EFF5F8')
label(60,516,'출발 듀티와 목표 속도를 구분해서 보자',16,ink,True)
label(60,549,'9%는 멈춘 궤도를 처음 돌릴 때 쓴 출력이다. OFF는 이후 기본 출력으로 전환하고 P는 현재 속도 오차를 반영한다.',14,ink)
label(60,577,'300 CPS는 두 방식의 기준 속도다. P는 5초를 채우지 못해 OFF와 속도 오차를 비교하지 않았다.',14,ink)
label(40,641,'왜 중단됐나',17,ink,True)
label(40,672,'보드에 model_guard가 남았다. 구동을 계속할 조건이 충족되지 않아 중단했고, 이후 정지를 확인했다.',14,ink)
label(40,699,'PC에서 유지 명령을 일부만 받은 상태로 출력 변경을 시도하면 280·300·320 CPS 모두 같은 결과가 났다.',14,ink)
label(40,726,'실물의 세부 원인은 미확정이다. 두 그래프는 첫 변화 표본을 0초로 잡았으며 가로축의 시간 범위가 다르다.',13,muted)
line(40,754,980,754)
label(40,780,'원본     forward_usb.txt      /      after.jsonl      /      pc_guard.csv',11,muted)
label(980,780,'76     /     01',11,muted,True,1)
surface.finish()
