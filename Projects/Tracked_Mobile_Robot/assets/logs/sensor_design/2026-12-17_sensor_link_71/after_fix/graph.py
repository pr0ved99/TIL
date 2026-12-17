"""Rebuild a one-page Korean comparison from measured encoder count intervals."""
from pathlib import Path
import csv
import cairo
from math import pi

HERE=Path(__file__).resolve().parent
def load(stem):
    with (HERE/(stem+'.csv')).open() as f:
        return list(csv.DictReader(f))
summary=load('summary')
samples=load('intervals')
summary=[x for x in summary if x['direction']=='forward']
directions=[('forward','전진')]
assert len(directions)*3 == len(summary) and directions
width,height=940,292+228*len(directions)
pdf=cairo.PDFSurface(str(HERE/'speed_comparison_ko.pdf'),width,height)
pdf.set_metadata(cairo.PDF_METADATA_TITLE,'전진 목표 300 CPS와 실제 궤도 속도')
ctx=cairo.Context(pdf)
ink='142842'
muted='455D79'
left='0B718B'
right='B44D18'
light='E3EBF2'
def color(hexcode):
    ctx.set_source_rgb(*(x/255 for x in bytes.fromhex(hexcode)))
def label(x,y,t,s=12,c=ink,bold=False,align='left'):
    ctx.select_font_face('Noto Sans CJK KR',cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(s)
    color(c)
    w=ctx.text_extents(t).x_advance
    ctx.move_to(x-({'left':0,'center':.5,'right':1}[align]*w),y)
    ctx.show_text(t)
def box(x,y,w,h,c):
    color(c)
    ctx.rectangle(x,y,w,h)
    ctx.fill()
def line(x,y,x2,y2,c=light,size=1):
    color(c)
    ctx.set_line_width(size)
    ctx.move_to(x,y)
    ctx.line_to(x2,y2)
    ctx.stroke()
box(0,0,width,height,'FFFFFF')
box(0,0,width,6,left)
label(40,37,'TRACKED MOBILE ROBOT    /    SENSOR-LINK 71',11,left,True)
label(900,37,'2026.12.17     |     공중 시험     |     각 조건 1회',11,muted,False,'right')
label(38,81,'속도 보정에 따라 양쪽 궤도는 목표에 얼마나 가까워졌을까?',25,ink,True)
label(40,110,'목표는 양쪽 모두 300 CPS다. 각 선은 약 0.1초 단위로 측정한 궤도 속도를 나타낸다.',13,muted)
for x,c,t in [(664,left,'왼쪽'),(749,right,'오른쪽'),(842,muted,'목표')]:
    if t=='목표':ctx.set_dash([3,3])
    line(x,106,x+18,106,c,2)
    ctx.set_dash([])
    label(x+24,110,t,11,c,True)
for index,(key,title) in enumerate(directions):
    top = 133+228*index
    box(40,top,860,26,'EEF4F8')
    label(52,top+18,title+'   /   속도 크기  (CPS)',12,ink,True)
    label(888,top+18,'첫 움직임 표본 이후 약 0.4~0.9초',11,muted,False,'right')
    for col,mode in enumerate(['OFF','P','PI']):
        x=40+292*col
        y=top+58
        rows = [r for r in samples if r['direction']==key and r['mode']==mode]
        totals, = [r for r in summary if r['direction']==key and r['mode']==mode]
        label(x+5,y-9,('OFF  기본 출력','P  현재 오차','PI  현재 오차와 누적 오차')[col],13,ink,True)
        px=lambda i: x+43+52*i
        py=lambda cps:y+10+(360-cps)*0.59
        for v in [360,300,240,180]:
            if v==300:ctx.set_dash([3,3])
            line(x+34,py(v),x+268,py(v),muted if v==300 else light)
            ctx.set_dash([])
            label(x+27,py(v)+4,str(v),10,muted,False,'right')
        for side,c in [('left',left),('right',right)]:
            vs = [abs(float(r[side+'_cps'])) for r in rows]
            assert len(vs)==5 and all(170<v<370 for v in vs)
            for i in range(1,5):
                line(px(i-1),py(vs[i-1]),px(i),py(vs[i]),c,2.2)
            for i,v in enumerate(vs):
                color(c)
                if side=='right':ctx.rectangle(px(i)-3,py(v)-3,6,6)
                else:ctx.arc(px(i),py(v),3.4,0,2*pi)
                ctx.fill()
        label(x+4,y+141,'왼쪽 평균  %.1f'%abs(float(totals['left_cps'])),12,left,True)
        label(x+267,y+141,'오른쪽 평균  %.1f'%abs(float(totals['right_cps'])),12,right,True,'right')
        label(x+4,y+162,'목표 대비 평균 절대 오차',11,muted)
        label(x+267,y+162,'%.1f CPS'%float(totals['mae_cps']),13,ink,True,'right')
bottom=height-126
line(40,bottom,900,bottom)
label(40,bottom+29,'측정값 읽는 법',14,ink,True)
label(40,bottom+52,'한 점은 약 0.1초 동안 엔코더 값이 변한 양을 초당 카운트(CPS)로 환산한 값이다. 왼쪽부터 시간순이다.',12,ink)
label(40,bottom+74,'양쪽의 목표 대비 차이를 절댓값으로 바꾸고 구간 길이에 따라 평균했다. 값이 작을수록 목표에 가깝다.',12,ink)
label(40,bottom+98,'출발 직후와 정지 구간을 제외했다. 바닥에서의 이동 속도, 직진 거리와 목표 도착 오차는 별도 측정이 필요하다.',11,muted)
ctx.show_page()
pdf.finish()
