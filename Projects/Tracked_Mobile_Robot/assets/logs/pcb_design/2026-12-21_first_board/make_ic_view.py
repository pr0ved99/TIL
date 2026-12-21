#!/usr/bin/python3
"""Draw pin locations in RevA.3 front view, with both enlargements facing the same way."""
from hashlib import sha256
from math import isclose
from xml.etree import ElementTree as ET

import pcbnew

from make_map import BOARD, OUT, order_data, require, schematic


def make_view():
    require(sha256(BOARD.read_bytes()).hexdigest() ==
            '9aa254daee0218714abf1a4882596408571ef29d6c7fdd7bdaaf52f03428411a', 'Use RevA.3 layout')
    nets = schematic()
    cam, mask = order_data()
    board = pcbnew.LoadBoard(str(BOARD))
    # Drawing coordinates and dimensions of each pad in mm, F.Cu view.
    pads = {}
    require(all(board.FindFootprintByReference(r).GetLayer() == pcbnew.B_Cu for r in ('J1', 'J2')), 'Socket side')
    for f in board.GetFootprints():
        ref = f.GetReference()
        if ref not in ('U1', 'U2', 'C7', 'C8'):
            continue
        require(f.GetLayer() == pcbnew.F_Cu, ref)
        for pad in f.Pads():
            i = int(pad.GetNumber())
            key = f'{ref}.{i}'
            pos = pad.GetPosition()
            require(nets[key] == pad.GetNetname() and cam[key] == (nets[key], pos.x, pos.y), key)
            require((pos.x, pos.y) in mask, key + ' opening')
            w, h = pcbnew.ToMM(pad.GetSize())
            if pad.GetOrientationDegrees() % 180 == 90:
                w, h = h, w
            pads[ref, i] = ((pos.x-101500000)/1e6, (pos.y-55500000)/1e6, w, h)
    require(len(pads) == 23, 'Pad count')
    require(all(nets[f'U2.{i}'] == '/GND' for i in range(7, 14)), 'U2 common ground')
    for ref, other in [('U1', 3), ('U2', 7)]:
        require(isclose(pads[ref, 1][0], pads[ref, other][0]), ref)
        require(nets[ref + '.1'] == '/V_SENSE_EN', ref)

    probe = (OUT / 'RevA3_probe_map.html').read_text()
    drawing = ET.fromstring('<svg ' + probe.split('<svg ', 1)[1].split('</svg>', 1)[0] + '</svg>')
    overview = ''.join(ET.tostring(child, encoding='unicode') for child in drawing if child.tag != 'g')
    require(len(drawing.findall('rect')) == sum(p.IsOnLayer(pcbnew.F_Cu) for f in board.GetFootprints() for p in f.Pads()), 'Regenerate probe map')
    content = ['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 835" width="1200" height="835">
<title>RevA.3 1호 기판 부품면에서 본 U1과 U2의 1번 방향</title>
<style>text{font-family:'Noto Sans CJK KR',sans-serif;fill:#173145;font-size:18px}
.title{font-size:31px;font-weight:bold}.bold{font-weight:bold}.big{font-size:22px;font-weight:bold}
.ordinary,.target{fill:#81a4a4}.accent{fill:#097468;font-weight:bold}
</style>
<rect width="1200" height="835" fill="white"/>
<text x="30" y="48" class="title">1호 기판　|　U1 · U2 방향 대조</text>
<text x="1166" y="47" class="accent" text-anchor="end">TMR MONITOR SHIELD　 /　REV A.3</text>
<path d="M30 68 H1170" stroke="#173145" stroke-width="2"/>
<text x="30" y="106" class="big">부품면　·　큰 홈을 위로</text>
<g transform="translate(30 128) scale(6.6)">''',
               overview]
    for ref, i in [('U1', 1), ('U2', 1)]:
        x, y = pads[ref, i][:2]
        content.append(f'<circle cx="{x}" cy="{y}" r="1.3" fill="#ffb447" stroke="#fff" stroke-width=".3"/>')
        tx, ty = (25, 16) if ref == 'U1' else (18.5, 30.9)
        content.append(f'<text x="{tx}" y="{ty}" style="fill:#fff;font-size:3.2px;font-weight:bold">{ref}</text>')
    content.append('''</g>
<text x="30" y="557" class="big">부품 봉투와 대조</text>
<text x="30" y="595">U1　TPS3840PL30DBVR　·　5핀</text>
<text x="30" y="629">U2　TMUX1511PWR　·　14핀</text>
<text x="30" y="663">C7　220 nF　　 C8　100 nF　　 모두 0805</text>
<text x="30" y="707" class="accent">J1 · J2 긴 소켓 두 개는 기판 뒷면에 놓인다.</text>''')
    for name, cap, y0, scale, corner in [('U1', 'C7', 90, 43, '왼쪽 위'), ('U2', 'C8', 400, 39, '오른쪽 아래')]:
        content.append(f'<rect x="522" y="{y0}" width="648" height="{300 if name=="U1" else 333}" rx="12" fill="#edf5f3"/>')
        content.append(f'<text x="550" y="{y0+37}" class="big">{name}　·　1번은 {corner}</text>')
        items = {k: p for k, p in pads.items() if k[0] in (name, cap)}
        cx = (min(p[0] for p in items.values()) + max(p[0] for p in items.values()))/2
        cy = (min(p[1] for p in items.values()) + max(p[1] for p in items.values()))/2
        for (ref, pin), (x, y, w, h) in items.items():
            x = 830 + scale * (x-cx)
            y = y0+164 + scale * (y-cy)
            first = ref == name and pin == 1
            color = '#ffb447' if first else ('#316861' if ref == name else '#83949d')
            content.append(f'<rect x="{x-w*scale/2:.2f}" y="{y-h*scale/2:.2f}" width="{w*scale:.2f}" height="{h*scale:.2f}" rx="3" fill="{color}"/>')
            if ref == name:
                left = pin <= 3 if name == 'U1' else pin >= 8
                tx = x if name == 'U1' else x + (1 if left else -1) * (w * scale/2+20)
                ink = '#173145' if first or name == 'U2' else 'white'
                content.append(f'<text x="{tx:.2f}" y="{y+6:.2f}" text-anchor="middle" style="fill:{ink};font-weight:bold">{pin}</text>')
            elif pin == 1:
                content.append(f'<text x="{x:.2f}" y="{y0+68}" text-anchor="middle" class="bold">{cap}</text>')
        pitch = f"{abs(pads[name, 1][1] - pads[name, 2][1]):.2f}"
        content.append(f'<text x="550" y="{y0+(277 if name=="U1" else 310)}">같은 열의 핀 간격 {pitch} mm　·　주황색이 1번 패드</text>')
    content.append('''<path d="M30 754 H1170" stroke="#9aafbc"/>
<text x="30" y="787" class="bold">기판과 확대도의 방향은 같다. 칩의 1번 표시를 확인할 수 없으면 납땜을 보류한다.</text>
<text x="30" y="816">U2의 7~13번은 설계상 모두 GND에 연결된다. 납이 핀 사이를 잇는지는 확대해서 따로 확인한다.</text>
</svg>''')
    (OUT / 'RevA3_IC_orientation.svg').write_text('\n'.join(content) + '\n')
    print('U1, U2, C7 and C8 verified against 23 copper flashes and mask openings.')


if __name__ == '__main__':
    make_view()
