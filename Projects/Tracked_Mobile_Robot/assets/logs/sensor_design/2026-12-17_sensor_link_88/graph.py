"""Draw the air-suspended 320 CPS comparison from extract.py's matched windows."""
from pathlib import Path
import csv
import cairo
D = Path(__file__).resolve().parent
def read(name):
    with (D/name).open() as f:
        return list(csv.DictReader(f))
rows=read('summary.csv')
trace=read('intervals.csv')
W,H=1130,800
pdf=cairo.PDFSurface(str(D/'speed_comparison_ko.pdf'),W,H)
pdf.set_metadata(cairo.PDF_METADATA_TITLE,'전진 320 CPS · OFF, P, PI 실측 비교')
ctx=cairo.Context(pdf)
ink='162F46'
gray='425F74'
rule='CBD8DF'
left,right='0067A0','CC4A16'
accent='006F62'
def color(c):
    ctx.set_source_rgb(*(k/255 for k in bytes.fromhex(c)))
def rect(x,y,w,h,c):
    color(c)
    ctx.rectangle(x,y,w,h)
    ctx.fill()
def text(x,y,t,size=14,c=ink,bold=False,align=0):
    ctx.select_font_face('Noto Sans CJK KR',cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    w=ctx.text_extents(t).x_advance
    assert x-w*align>=0 and x+w*(1-align)<=W,t
    color(c)
    ctx.move_to(x-w*align,y)
    ctx.show_text(t)
def line(x,y,X,Y,c=rule,thick=1):
    color(c)
    ctx.set_line_width(thick)
    ctx.move_to(x,y)
    ctx.line_to(X,Y)
    ctx.stroke()
def fmt(v):
    return f'{float(v):.3f}'.rstrip('0').rstrip('.')
rect(0,0,W,H,'FFFFFF')
rect(40,27,28,4,accent)
text(80,34,'TRACKED MOBILE ROBOT    /    SENSOR-LINK 88',12,accent,True)
text(1090,34,'2026. 12. 17     ·     공중 전진 시험',12,gray,True,1)
text(39,83,'PI를 켜자 좌우 평균 속도 차이가 79.25에서 7.25 CPS로 줄었다',29,ink,True)
text(41,117,'목표 320 CPS   ·   출발 듀티 9%   ·   각 5초 중 가운데 4초 비교   ·   설정별 1회',15,gray)
for x,name,col in [(793,'왼쪽',left),(878,'오른쪽',right),(974,'목표 320',ink)]:
    if col==ink:ctx.set_dash([4,3])
    line(x,112,x+21,112,col,2)
    ctx.set_dash([])
    text(x+28,117,name,14,col,True)
line(40,136,1090,136)
top,bottom=209,400
def y(v):
    return bottom-(v-160)*(bottom-top)/240
for j,(row,detail) in enumerate(zip(rows,['기본 출력','현재 오차 보정','현재 오차와 누적 오차 보정'])):
    x0=80+351*j
    width=303
    mode=row['mode']
    text(x0,174,mode,22,accent if j==2 else ink,True)
    text(x0+59,174,detail,14,gray)
    for mark in (160,240,320,400):
        if mark==320:ctx.set_dash([4,4])
        line(x0,y(mark),x0+width,y(mark),ink if mark==320 else rule,1.25 if mark==320 else .8)
        ctx.set_dash([])
        text(x0-7,y(mark)+4,str(mark),11,ink if mark==320 else gray,mark==320,1)
    for k in range(5):
        x=x0+width*k/4
        text(x,421,f'{0.5+k:.1f}',12,gray,False,.5)
    data=[p for p in trace if p['mode']==mode and 500<int(p['elapsed_ms'])<=4500]
    for key,col in [('left_cps',left),('right_cps',right)]:
        color(col)
        ctx.set_line_width(1.9)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        for i,p in enumerate(data):
            X=x0+(int(p['elapsed_ms'])-500)*width/4000
            X0=X-int(p['dt_ms'])*width/4000
            speed=float(p[key])
            assert 160<=speed<=400
            (ctx.move_to if not i else ctx.line_to)(X0,y(speed))
            ctx.line_to(X,y(speed))
        ctx.stroke()
text(40,449,'세로축은 속도(CPS), 가로축은 첫 엔코더 변화 이후 시간(초)이다. 점선에 가까울수록 목표 속도에 가깝다.',13,gray)
headers=['보정','왼쪽 평균','오른쪽 평균','두 평균의 차이','구간별 좌우 차이¹','목표 속도 오차²']
xs=[57,285,448,625,853,1070]
rect(40,470,1050,37,ink)
for i,h in enumerate(headers):
    text(xs[i],495,h,14,'FFFFFF',True,int(i>0))
for j,row in enumerate(rows):
    yy=507+j*42
    if j==2:rect(40,yy,1050,42,'E9F6F2')
    for i,key in enumerate(['mode','left_mean','right_mean','mean_diff','mean_abs_gap','target_mae']):
        val=row[key] if i==0 else fmt(row[key])
        col=left if i==1 else right if i==2 else accent if j==2 else ink
        text(xs[i],yy+28,val,16,col,i==0 or j==2,int(i>0))
    line(40,yy+42,1090,yy+42)
text(40,664,'¹ 매 구간의 좌우 속도 차이를 절댓값으로 평균했다. PI에서 두 평균의 차이는 7.25 CPS지만, 구간별 차이는 28.25 CPS였다.',14,ink)
text(40,690,'² 각 궤도 속도가 목표 320 CPS에서 벗어난 크기를 평균했다. PI의 목표 속도 오차는 OFF보다 42.0%, P보다 10.8% 작았다.',14,ink)
line(40,713,1090,713)
text(40,740,'STM32 USB 엔코더   ·   P → PI → OFF 순서로 구동   ·   세 번 모두 47회 보고 및 정지 확인   ·   표의 수치는 모두 CPS',13,gray)
text(40,765,'OFF의 USB 한 줄이 빠져 세 조건 모두 2.4~2.6초만 0.2초로 묶고 나머지는 0.1초씩 계산했다. 지면 주행 성능은 별도 검증이 필요하다.',13,gray)
ctx.show_page()
pdf.finish()
