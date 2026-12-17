"""A one-page report using only the measured USB counts and host test CSVs."""
import csv
from pathlib import Path

import cairo

HERE=Path(__file__).resolve().parent

def read(name):
    with (HERE/name).open() as f:
        return list(csv.DictReader(f))

rows=read('intervals.csv')
examples=[r for r in read('alignment.csv') if r['goal_cps']=='300' and r['poll_ms']=='16'
          and r['offset_ms'] in ('13','12','11')]
examples.sort(key=lambda r:int(r['last_keep_ms']))
assert len(examples)==3
surface=cairo.PDFSurface(str(HERE/'first_update_78_ko.pdf'),980,760)
surface.set_metadata(cairo.PDF_METADATA_TITLE,'양쪽 모두 출발했는데 왜 멈췄을까?  |  SENSOR-LINK 78')
ctx=cairo.Context(surface)
ink,sub,grid='142F45','476176','D4E0E9'
left,right,good='08659B','C65017','047163'
def paint(c):
    ctx.set_source_rgb(*(v/255 for v in bytes.fromhex(c)))
def box(x,y,w,h,c):
    paint(c)
    ctx.rectangle(x,y,w,h)
    ctx.fill()
def label(x,y,s,size=14,c=ink,bold=False,align=0):
    ctx.select_font_face('Noto Sans CJK KR',cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    start=x-ctx.text_extents(s).x_advance*align
    assert start>=0 and start+ctx.text_extents(s).x_advance<=980, s
    paint(c)
    ctx.move_to(start,y)
    ctx.show_text(s)
def line(x,y,x2,y2,c=grid,w=1):
    paint(c)
    ctx.set_line_width(w)
    ctx.move_to(x,y)
    ctx.line_to(x2,y2)
    ctx.stroke()

box(0,0,980,760,'FFFFFF')
label(40,32,'TRACKED MOBILE ROBOT     /     SENSOR-LINK 78     /     2026.12.17',12,sub,True)
label(38,78,'양쪽 모두 출발했는데 왜 멈췄을까?',30,ink,True)
label(40,112,'첫 출력 변경 시점에 STM32가 수신 데이터를 처리 중이었다. 보호 기능이 출력을 0으로 내렸다.',16)
line(40,134,940,134,ink,1.4)
label(40,166,'01   실물   /   공중 전진  ·  OFF  ·  300 CPS',17,ink,True)
for x,c,title in ((438,left,'왼쪽'),(520,right,'오른쪽')):
    box(x,154,12,12,c)
    label(x+19,165,title,13,c,True)
def Y(v):
    return 362-v*.29
for k in (0,100,200,300,400,500):
    y=Y(k)
    label(75,y+4,str(k),11,sub,False,1)
    line(83,y,593,y)
label(75,199,'CPS',11,sub,True,1)
for i,r in enumerate([r for r in rows if 0<int(r['from_last_still_ms'])<=800]):
    x=115+i*63
    for field,dx,c in [('left_cps',-18,left),('right_cps',1,right)]:
        v=int(r[field])
        box(x+dx,Y(v),17,362-Y(v),c)
        if v:
            label(x+dx+8,Y(v)-5,str(v),10,c,True,.5)
    label(x,383,str(int(r['from_last_still_ms'])/1000),12,sub,False,.5)
label(83,406,'움직임 직전의 마지막 정지 표본부터 지난 시간(초)  ·  막대 하나는 0.1초 평균',12,sub)
box(624,191,316,216,'F0F6FA')
label(646,225,'출발 듀티 9%  →  기본 듀티 6.8% 예정',14,ink,True)
label(646,254,'왼쪽 +156  ·  오른쪽 +137카운트',14)
label(646,281,'첫 출력 변경 직전에 중단  ·  rx_update',14,right,True)
label(646,308,'새 출력 적용 전이라 제어 보고는 0회다.',14)
label(646,346,'ESP32가 해제를 보낸 뒤 300 ms와',14)
label(646,370,'400 ms에 두 번 정지를 확인했다.',14)
label(646,393,'차체의 실제 제동 시간은 측정하지 않았다.',12,sub)
line(40,431,940,431,ink,1.2)
label(40,465,'02   PC 재현   /   유지 명령이 언제 도착했는지에 따라 결과가 달라졌다',17,ink,True)
label(40,493,'가상 수신 작업 주기는 16 ms로 고정하고 시작 시점만 옮겼다. 막대는 첫 출력 변경 시점에 도착한 바이트 수다.',14,sub)
for i,r in enumerate(examples):
    t=int(r['first_update_ms'])-int(r['last_keep_ms'])
    n=int(r['received_at_first_update'])
    total=int(r['keep_bytes'])
    ok=r['phase']=='PASS'
    col=good if ok else right
    y=531+i*44
    label(42,y+6,f'변경 {t} ms 전에 전송',14,ink,True)
    for j in range(total):
        box(235+j*11,y-9,9,18,col if j<n else 'E0E8EE')
    label(603,y+6,f'{n} / {total} 바이트',14,col,True)
    label(755,y+6,'완료  ·  보고 47회' if ok else '중단  ·  보고 0회',14,col,True)
line(40,652,940,652)
label(40,681,'PC에서는 300과 320 CPS 모두 같은 결과였다. 이 예시의 시간과 바이트 수는 실물에서 측정한 값이 아니다.',14,ink,True)
label(40,708,'실물에서 어떤 명령이 남았는지는 알 수 없다. 320 CPS 실측과 P·PI 비교는 보류했다.',14,sub)
label(40,739,'근거    STM32 USB 엔코더   /   ESP32 종료 기록   /   Chrome 결과   /   PC 모의시험',11,sub)
surface.finish()
