#!/usr/bin/python3
"""Offline placement reference for the 13 RevA.3 SMD resistors and capacitors."""
import csv
import hashlib
import re
import xml.etree.ElementTree as ET

import pcbnew

from make_map import BOARD, CAD, HERE, OUT, order_data, require, schematic

# The first entry of each row is the KiCad value. Label positions are in mm in front view.
GROUPS = [
    ('220n', '220 nF', 'C0805C224K5RACTU', '0805', ['C7']),
    ('100n', '100 nF', 'C0805C104K5RACTU', '0805', ['C8', 'C9']),
    ('12k', '12 kΩ', 'TNPW080512K0BEEA', '0805', ['R7', 'R8', 'R12', 'R13']),
    ('47k', '47 kΩ', 'TNPW080547K0BEEA', '0805', ['R11', 'R16']),
    ('4.7k', '4.7 kΩ', 'TNPW12064K70BEEA', '1206', ['R9', 'R14']),
    ('1k', '1 kΩ', 'RNCF2512BKE1K00', '2512', ['R10', 'R15']),
]
LABELS = {'C7': (12.7, 17.1), 'C8': (9.1, 21.7), 'C9': (36.5, 21.6),
          'R7': (15.6, 55.4), 'R8': (18.3, 44.5), 'R12': (33.6, 46.2),
          'R13': (33.6, 40.6), 'R11': (2.9, 37.3), 'R16': (2.9, 43.5),
          'R9': (21.4, 31.4), 'R14': (31.5, 33.6), 'R10': (4, 32.2), 'R15': (24, 21)}


def build():
    require(hashlib.sha256(BOARD.read_bytes()).hexdigest() ==
            '9aa254daee0218714abf1a4882596408571ef29d6c7fdd7bdaaf52f03428411a', 'Use RevA.3 layout')
    board = pcbnew.LoadBoard(str(BOARD))
    nets = schematic()
    cam, mask = order_data()
    with (CAD / 'bom_candidates.csv').open() as stream:
        bom = {row['Reference']: row for row in csv.DictReader(stream)}
    received = (HERE.parent / '2026-12-15_parts_receipt' / 'README.md').read_text()
    # Use the already generated front-side outline and pad shapes as landmarks.
    probe = (OUT / 'RevA3_probe_map.html').read_text()
    source = ET.fromstring('<svg ' + probe.split('<svg ', 1)[1].split('</svg>', 1)[0] + '</svg>')
    picture = [ET.tostring(child, encoding='unicode') for child in source if child.tag != 'g']
    rows, refs = [], set()
    for i, (value, display, part, size, group) in enumerate(GROUPS, 1):
        receipt = re.search(r'\| (\d+) \| ' + part + r' \| (\d+) \| 완료', received)
        require(receipt and int(receipt[2]) >= len(group), part + ' receipt')
        rows.append(f'<button data-group="{i}" aria-pressed="false"><span>{i:02}</span>'
                    f'<div><b>{display}</b> · {size} · {len(group)}개'
                    f'<small>{part}　/　{receipt[1]}</small></div>'
                    f'<strong>{" · ".join(group)}</strong></button>')
        for ref in group:
            fp = board.FindFootprintByReference(ref)
            require(ref not in refs and fp.GetLayer() == pcbnew.F_Cu, ref + ' side')
            refs.add(ref)
            require(fp.GetValue() == value == bom[ref]['Value'], ref + ' value')
            require(bom[ref]['부품 후보'].split()[-1] == part, ref + ' part')
            require(str(fp.GetFPID().GetLibItemName()).startswith(f'{ref[0]}_{size}_'), ref + ' size')
            bounds, rectangles = [], []
            for pad in fp.Pads():
                key, pos = ref + '.' + pad.GetNumber(), pad.GetPosition()
                require(nets[key] == pad.GetNetname() and cam[key] == (nets[key], pos.x, pos.y), key)
                require((pos.x, pos.y) in mask, key + ' opening')
                x, y = (pos.x-101500000)/1e6, (pos.y-55500000)/1e6
                w, h = pcbnew.ToMM(pad.GetSize())
                if pad.GetOrientationDegrees() % 180 == 90:
                    w, h = h, w
                bounds.append((x-w/2, y-h/2, x+w/2, y+h/2))
                rectangles.append(f'<rect x="{x-w/2:g}" y="{y-h/2:g}" width="{w:g}" height="{h:g}" rx=".17"/>')
            require(len(bounds) == 2, ref + ' pad count')
            x0, y0, x1, y1 = [func(row[j] for row in bounds)
                              for j, func in enumerate((min, min, max, max))]
            lx, ly = LABELS[ref]
            picture.append(f'<g data-group="{i}" data-ref="{ref}"><title>{ref} · {display} · {part}</title>'
                           f'<path d="M{lx} {ly} L{(x0+x1)/2:g} {(y0+y1)/2:g}"/>'
                           f'<rect class="outline" x="{x0-.22:g}" y="{y0-.22:g}" '
                           f'width="{x1-x0+.44:g}" height="{y1-y0+.44:g}" rx=".32"/>'
                           + ''.join(rectangles) +
                           f'<rect x="{lx-2.38:g}" y="{ly-1.34:g}" width="4.76" height="2.68" rx=".4"/>'
                           f'<text x="{lx}" y="{ly+.55:g}">{ref}</text></g>')
    require(refs == LABELS.keys() and len(refs) == 13, 'Placement set')
    html = (HERE / 'smd.html.in').read_text().replace('<!--BOARD-->', '\n'.join(picture))
    (OUT / 'RevA3_SMD.html').write_text(html.replace('<!--ROWS-->', '\n'.join(rows)))
    print('13 placements verified against KiCad, BOM and receipts. 26 pad nets, copper and mask match.')


if __name__ == '__main__':
    build()
