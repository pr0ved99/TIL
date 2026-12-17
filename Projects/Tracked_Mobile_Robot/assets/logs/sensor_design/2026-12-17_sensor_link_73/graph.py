"""Korean one-page chart generated only from 73 USB measurements."""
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
surface=cairo.PDFSurface(str(HERE/'speed_comparison_ko.pdf'),W,H)
surface.set_metadata(cairo.PDF_METADATA_TITLE,'공중 전진 300 CPS · 속도 보정 실측')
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
label(38,30,'TRACKED MOBILE ROBOT     /     SENSOR-LINK 73                                       2026.12.17',11,muted,True)
label(36,69,'목표 300 CPS에서 PI의 평균 절대 오차가 약 65% 줄었다',26,ink,True)
label(38,96,'공중 전진 5초   ·   출발 듀티 7%   ·   OFF 51.125 CPS에서 PI 두 회 평균 18.00 CPS로 감소',14,muted)
for x,col,title in [(632,left,'왼쪽'),(714,right,'오른쪽'),(808,ink,'목표 300')]:
    if col==ink:ctx.set_dash([4,3])
    line(x,91,x+21,91,col,2.3)
    ctx.set_dash([])
    label(x+28,96,title,12,col,True)
box(905,84,15,12,'E7ECF2')
label(925,96,'계산 제외',12,muted)
line(38,112,982,112,ink,1.3)
names=['OFF   기본 출력','P   현재 오차 보정','PI   1차','PI   2차']
for idx,row in enumerate(rows):
    x0=39+idx%2*482
    y0=139+(idx//2)*194
    label(x0,y0,names[idx],16,ink,True)
    label(x0+452,y0,'평균 절대 오차  '+number(row['mae_cps'])+' CPS',12,muted,True,1)
    def X(t):
        return x0+36+float(t)*83
    def Y(v):
        return y0+15+(400-float(v))*0.4
    for t in (0,4.5):
        box(X(t),Y(400),41.5,120,'EDF1F5')
    for k in (100,200,300,400):
        label(x0+29,Y(k)+4,str(k),10,ink if k==300 else muted,k==300,1)
        line(X(0),Y(k),X(5),Y(k))
    for t in range(6):
        line(X(t),Y(400),X(t),Y(100),grid,.6)
        label(X(t),Y(100)+15,str(t) if t!=5 else '5초',10,muted,False,.5)
    ctx.set_dash([5,3])
    line(X(0),Y(300),X(5),Y(300),ink,1.4)
    ctx.set_dash([])
    for key,col in [('left_cps',left),('right_cps',right)]:
        series=[r for r in traces if r['mode']==row['mode']]
        color(col)
        ctx.set_line_width(1.65)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        for i,v in enumerate(series):
            mid=(X(v['from_s'])+X(v['to_s']))/2
            (ctx.line_to if i else ctx.move_to)(mid,Y(v[key]))
        ctx.stroke()

y=508
box(38,y,944,28,ink)
columns=[51,355,522,742,960]
for i,txt in enumerate(['구분   /   단위 CPS','왼쪽 평균','오른쪽 평균','목표 대비 평균 절대 오차','구간별 좌우 차이의 평균 절댓값']):
    label(columns[i],y+19,txt,12,paper,True,int(i>0))
for i,row in enumerate(rows):
    y=536+i*29
    box(38,y,944,29,'F0F8F6' if i>=2 else 'F5F7FA' if i==1 else paper)
    label(51,y+20,names[i],13,ink,True)
    for j,key in enumerate(['mean_left_cps','mean_right_cps','mae_cps','mean_abs_gap_cps']):
        label(columns[j+1],y+20,number(row[key]),13,[left,right,ink,ink][j],True,1)
line(38,652,982,652)
label(38,678,'PI 1차에서 좌우 평균 차이는 1 CPS였지만, 같은 시점의 좌우 차이는 평균 25 CPS였다.',14,ink,True)
notes=[
'속도는 STM32 USB 엔코더 카운트의 초당 변화량이다. 처음 변화가 보인 표본을 0초로 두고 0.5~4.5초를 비교했다.',
'P의 USB 표본 2개가 빠져 네 시험 모두 같은 구간 두 곳만 200 ms로 묶었다. 나머지는 100 ms다. 오차는 구간 길이로 가중했다.',
'완료된 전진 4회만 비교했다. 조기 종료와 강제 기동은 제외했다. 이 결과만으로 지상 속도나 Nav2의 경로 오차를 알 수 없다.']
for i,s in enumerate(notes):
    label(38,703+21*i,s,12,muted)
line(38,762,982,762)
label(38,783,'원본     forward_usb.txt      /      intervals.csv      /      summary.csv',10,muted)
label(982,783,'73     /     01',11,muted,True,1)
surface.finish()
