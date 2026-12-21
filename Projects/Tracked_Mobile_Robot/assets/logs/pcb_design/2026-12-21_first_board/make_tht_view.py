#!/usr/bin/python3
"""Create a front/back placement guide from the ordered RevA.3 plated hole file and layout."""
import csv
import hashlib
import math
import re
import zipfile
from decimal import Decimal
from xml.etree import ElementTree as ET

import pcbnew

from make_map import BOARD, CAD, HERE, NAME, ORDER, OUT, order_data, require, schematic

GROUPS = [
    ('12k candidate', '12 kΩ', '전류 필터 · 시험값', ('R1', 'R2')),
    ('10k', '10 kΩ', '온도 센서 분압', ('R3', 'R5')),
    ('1k', '1 kΩ', '온도 신호 입력', ('R4', 'R6')),
    ('100n', '100 nF', 'Vishay K104K15X7RF53H5', ('C1', 'C2', 'C3', 'C4', 'C5', 'C6')),
]


def plated_holes():
    with zipfile.ZipFile(ORDER) as z:
        lines = z.read(NAME + '-PTH.drl').decode().splitlines()
    require('METRIC' in lines and 'G90' in lines, 'Expected metric absolute drill data')
    drills, holes = {}, {}
    tool = None
    for line in lines:
        if m := re.fullmatch(r'(T\d+)C([.\d]+)', line):
            drills[m[1]] = int(Decimal(m[2]) * 1000000)
        elif line in drills:
            tool = line
        elif m := re.fullmatch(r'X(-?[.\d]+)Y(-?[.\d]+)', line):
            holes[int(Decimal(m[1])*1000000), -int(Decimal(m[2])*1000000)] = drills[tool]
    return holes


def build():
    require(hashlib.sha256(BOARD.read_bytes()).hexdigest() ==
            '9aa254daee0218714abf1a4882596408571ef29d6c7fdd7bdaaf52f03428411a', 'Use RevA.3 layout')
    board = pcbnew.LoadBoard(str(BOARD))
    copper, mask = order_data()
    nets, holes = schematic(), plated_holes()
    with (CAD / 'bom_candidates.csv').open() as stream:
        bom = {item['Reference']: item for item in csv.DictReader(stream)}
    guide = (HERE / 'guide.html.in').read_text()
    outline = re.search(r'<path fill="#133f41" [^>]+/>', guide)[0]
    front, back, buttons, seen = [], [], [], set()
    base = [outline]
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.GetDrillSize().x:
                x, y = pcbnew.ToMM(p.GetPosition())
                base.append(f'<circle cx="{x-101.5:g}" cy="{y-55.5:g}" r="{p.GetDrillSize().x/2e6:g}" fill="#eef5f5"/>')
    for i, (value, title, desc, refs) in enumerate(GROUPS, 1):
        buttons.append(f'<button data-set="{i}" aria-pressed="false"><b>0{i}　{title}</b>　{len(refs)}개'
                       f'<strong>{" · ".join(refs)}</strong><small>{desc}</small></button>')
        for ref in refs:
            fp = board.FindFootprintByReference(ref)
            require(bom[ref]['Value'] == value == fp.GetValue() and fp.GetLayer() == pcbnew.F_Cu, ref)
            require(str(fp.GetFPID().GetLibItemName()) in bom[ref]['Footprint_candidate'], ref + ' package')
            if ref.startswith('C'):
                require(desc == bom[ref]['부품 후보'], ref + ' part')
            xy = []
            for pad in fp.Pads():
                key = ref + '.' + pad.GetNumber()
                pos = pad.GetPosition()
                pt = (pos.x, pos.y)
                require(pt not in seen and holes[pt] == pad.GetDrillSize().x == 800000, key + ' drill')
                require(nets[key] == pad.GetNetname() and copper[key] == (nets[key], *pt) and pt in mask, key)
                seen.add(pt)
                xy.append((pos.x/1e6-101.5, pos.y/1e6-55.5))
            require(len(xy) == 2 and math.isclose(math.dist(*xy), 5 if i == 4 else 7.62), ref + ' pitch')
            for side in (front, back):
                (x, y), (u, v) = [(a if side is front else 70-a, b) for a, b in xy]
                side.append(f'<g data-ref="{ref}" data-set="{i}"><title>{ref} · {title}</title>'
                            f'<path d="M{x:g} {y:g} L{u:g} {v:g}"/>'
                            f'<circle cx="{x:g}" cy="{y:g}" r=".89"/><circle cx="{u:g}" cy="{v:g}" r=".89"/>'
                            f'<text x="{(x+u)/2:g}" y="{(y+v)/2+.55:g}">{ref}</text></g>')
    require(len(seen) == 24, 'Expected 24 holes')
    html = (HERE / 'tht.html.in').read_text().replace('<!--GROUPS-->', '\n'.join(buttons))
    body = '\n'.join(base)
    for name, pieces, background in [('FRONT', front, body), ('BACK', back, '<g transform="translate(70 0) scale(-1 1)">'+body+'</g>')]:
        drawing = '<svg viewBox="-0.4 -0.4 70.8 58.3">' + background + '\n'.join(pieces) + '</svg>'
        ET.fromstring(drawing)
        html = html.replace('<!--'+name+'-->', drawing)
    (OUT / 'RevA3_THT.html').write_text(html)
    print('12 positions, 24 holes verified against RevA.3 schematic, layout, BOM, copper, front mask and plated drill.')


if __name__ == '__main__':
    build()
