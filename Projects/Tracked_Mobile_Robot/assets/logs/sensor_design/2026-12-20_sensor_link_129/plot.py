"""Plot the measured feedback one window after each output, with reconstructed clipping."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle

root = Path(__file__).resolve().parent
with (root/'outputs.csv').open() as src:
    rows = [r for r in csv.DictReader(src) if r['surface'] != 'air']
fonts = Path('/usr/share/fonts/opentype/noto')
regular, bold = (FontProperties(fname=fonts/f'NotoSansCJK-{w}.ttc') for w in ('Regular', 'Bold'))
ink, gray = '#153149', '#455f72'
basic, exact, limit = '#edf2f6', '#a5e0d8', '#ad3e18'
fig = plt.figure(figsize=(13, 8.3))
ax = fig.add_axes((0, 0, 1, 1))
ax.axis('off')


def text(x, y, s, size=10, color=ink, heavy=False, align='left'):
    ax.text(x, y, s, fontsize=size, color=color, va='center', ha=align,
            fontproperties=bold if heavy else regular)


def box(x, y, w, h, color):
    ax.add_patch(Rectangle((x, y), w, h, lw=0, facecolor=color))


text(.042,.945,'TRACKED MOBILE ROBOT     /     SENSOR-LINK 129     ·     2026.12.20     /     PI 출력과 다음 속도',10,gray,True)
text(.042,.879,'카펫에서는 보정 102번 중 51번이 10% 상한에 걸렸다',21,ink,True)
text(.042,.814,'색은 해당 시점의 PWM, 숫자는 그 출력을 적용한 다음 100 ms 동안의 엔코더 속도(CPS)다. 목표는 양쪽 모두 500 CPS다.',11)
for x, c, s in [(.042,basic,'10% 미만'),(.221,exact,'계산값이 10%'),(.445,limit,'10% 초과로 계산되어 10%로 제한')]:
    box(x,.748,.022,.024,c)
    text(x+.029,.76,s,10,ink,True)
text(.956,.76,'계산값은 반올림 후 기준',9,gray,False,'right')
left, dx, dy = .175,.046,.036
text(.042,.70,'저장 번호',9,gray,True)
text(.147,.70,'보정',9,gray,True, 'center')
for n in range(17):
    text(left+(n+.5)*dx,.70,str(n+1),9,gray,True,'center')
for i, (surface, name) in enumerate([('marble','대리석'),('carpet','카펫')]):
    for trial in range(3):
        session = 1 + trial + i*3
        for side, symbol in enumerate(('L','R')):
            y = .658 - i*.258 - trial*.078 - side*dy
            if not side:
                text(.042,y-dy/2,f'{name}  {session}',10,ink,True)
            text(.147,y,'좌' if not side else '우',9,gray,True,'center')
            part = [r for r in rows if int(r['session']) == session and r['track'] == symbol]
            for n, row in enumerate(part):
                c = limit if int(row['clipped']) else exact if int(row['applied_pm']) == 100 else basic
                box(left+n*dx,y-.016,dx-.002,.032,c)
                text(left+(n+.5)*dx-.001,y,row['next_cps'] or '—',9.6,
                     'white' if c == limit else ink, c != basic, 'center')
text(.042,.149,'읽는 예',10,ink,True)
text(.135,.149,'카펫 6번 왼쪽의 첫 보정은 11.7%로 계산됐고 10%가 적용됐다. 직전 230 CPS에서 다음 360 CPS로 올랐다.',10)
text(.042,.101,'마지막 열',10,ink,True)
text(.135,.101,'17번째 출력은 집계에 포함했다. 다음 100 ms 보정 기록이 없어 속도 비교에서 제외했다.',10)
text(.042,.05,'자료    128회차 대리석·카펫 각 3건    /    상한 적용 전 계산값은 펌웨어의 PI 식과 저장된 속도로 재구성했다.',9,gray)
fig.savefig(root/'response.png', dpi=130)
fig.savefig(root/'response.pdf', metadata={'CreationDate':None})
