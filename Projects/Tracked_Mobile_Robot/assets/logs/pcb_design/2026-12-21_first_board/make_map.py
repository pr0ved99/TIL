#!/usr/bin/python3
"""RevA.3 board 1 only. Cross-check the ordered CAM before generating the probe guide."""
import csv
import hashlib
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pcbnew

HERE = Path(__file__).resolve().parent
NAME = 'TMR_Monitor_Shield_RevA'
CAD = HERE.parents[3] / '09_Electrical_Design' / 'KiCAD' / NAME
OUT = CAD / 'exports'
BOARD = CAD / (NAME + '.kicad_pcb')
ORDER = OUT / (NAME + '3_routed_0p50_2026-12-01.zip')
# Black probe, red probe, continuity. These are expectations from inspection sheet 51, section A.
TESTS = [
    ('TP2', 'J7.1', True), ('TP2', 'J8.1', True),
    ('TP2', 'J7.2', False), ('TP2', 'J8.2', False),
    ('TP2', 'TP1', False), ('TP2', 'C8.1', False),
    ('J7.2', 'R7.1', True), ('J8.2', 'R12.1', True),
    ('J7.2', 'J8.2', False), ('TP1', 'J1.16', True), ('C8.1', 'J2.7', True)
]
# Label positions on the front view (mm). Pad centers come from CAD.
LABELS = {'TP1': (15.5, 7.7), 'TP2': (27.5, 17.7),
          'C8.1': (16.2, 31.2), 'J1.16': (13.3, 21.4), 'J2.7': (55.6, 17.1),
          'R7.1': (16.7, 44.8), 'R12.1': (32.8, 45.9),
          'J7.2': (14.1, 60.7), 'J7.1': (21.0, 60.7),
          'J8.2': (29.1, 60.7), 'J8.1': (36.0, 60.7)}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pad_name(ref, pin):
    return ref if ref.startswith('TP') and pin == '1' else ref + '.' + pin


def schematic():
    with tempfile.TemporaryDirectory() as tmp:
        for suffix in ['.kicad_sch', '.kicad_pro']:
            shutil.copy2(CAD / (NAME + suffix), tmp)
        for filename in ['TMR_Monitor.kicad_sym', 'sym-lib-table']:
            shutil.copy2(CAD / filename, tmp)
        subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadxml',
                        '-o', 'nets.xml', NAME + '.kicad_sch'], cwd=tmp, check=True)
        nets = ET.parse(Path(tmp) / 'nets.xml').findall('nets/net')
        return {pad_name(n.get('ref'), n.get('pin')): net.get('name')
                for net in nets for n in net.findall('node')}


def order_data():
    require(hashlib.sha256(ORDER.read_bytes()).hexdigest() ==
            '841e98938b11840e617b60a1de4405b2e109b019f9db38949b346b68f629b055', 'Order ZIP changed')
    with zipfile.ZipFile(ORDER) as z:
        require(z.testzip() is None, 'Order ZIP integrity')
        copper, mask = [z.read(NAME + suffix).decode() for suffix in ('-F_Cu.gtl', '-F_Mask.gts')]
    for layer in (copper, mask):
        require('%FSLAX46Y46*%' in layer and '%MOMM*%' in layer, 'Gerber units')
    # KiCad 10 X2 data for this specific order, nanometres. Gerber Y is positive upwards.
    flash = r'X(-?\d+)Y(-?\d+)D03\*'
    # X2 object attributes persist across flashes until superseded or cleared.
    pads = {}
    key = net = None
    for line in copper.splitlines():
        if line == '%TD*%':
            key = net = None
        elif line.startswith('%TO.P,'):
            ref, pin = line[6:-2].split(',')[:2]
            key = pad_name(ref, pin)
        elif line.startswith('%TO.N,'):
            net = line[6:-2]
        elif key and net and (match := re.fullmatch(flash, line)):
            pads[key] = (net, int(match[1]), -int(match[2]))
    openings = {(int(x), -int(y)) for x, y in re.findall(flash, mask)}
    return pads, openings


def build():
    require(hashlib.sha256(BOARD.read_bytes()).hexdigest() ==
            '9aa254daee0218714abf1a4882596408571ef29d6c7fdd7bdaaf52f03428411a', 'Use RevA.3 layout')
    nets = schematic()
    cam, mask = order_data()
    board = pcbnew.LoadBoard(str(BOARD))
    points, shapes = {}, []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if not pad.IsOnLayer(pcbnew.F_Cu):
                continue
            key = pad_name(fp.GetReference(), pad.GetNumber())
            pos = pad.GetPosition()
            x, y = (pos.x - 101500000) / 1e6, (pos.y - 55500000) / 1e6
            w, h = pcbnew.ToMM(pad.GetSize())
            if pad.GetOrientationDegrees() % 180 == 90:
                w, h = h, w
            r = {pcbnew.PAD_SHAPE_CIRCLE: w/2, pcbnew.PAD_SHAPE_ROUNDRECT: 0.2}.get(pad.GetShape(), 0)
            drill = pcbnew.ToMM(pad.GetDrillSize().x) / 2
            cls = 'ordinary'
            if key in LABELS:
                net = pad.GetNetname()
                require(nets[key] == net and cam[key] == (net, pos.x, pos.y), key + ' net/position')
                require((pos.x, pos.y) in mask, key + ' mask')
                require(key not in points, key + ' duplicate')
                points[key] = (net, x, y)
                cls = 'target'
            shapes.append(f'<rect class="{cls}" x="{x-w/2:g}" y="{y-h/2:g}" width="{w:g}" height="{h:g}" rx="{r:g}"/>')
            if drill:
                shapes.append(f'<circle cx="{x}" cy="{y}" r="{drill:g}" fill="#fff"/>')
    require(points.keys() == LABELS.keys() == {p for a, b, _ in TESTS for p in (a, b)}, 'Probe set')
    rows = []
    for i, (a, b, expect) in enumerate(TESTS, 1):
        require((points[a][0] == points[b][0]) == expect, f'Probe pair {i}')
        label = '도통' if expect else '개방'
        rows.append(f'<button data-a="{a}" data-b="{b}"><span>{i:02}</span><b>{a}</b><b>{b}</b>'
                    f'<strong class="{"yes" if expect else "no"}">{label}</strong></button>')
    for key, (lx, ly) in LABELS.items():
        _, x, y = points[key]
        w = len(key) * 1.09 + 1.37
        shapes.append(f'<g data-pad="{key}"><path d="M{lx} {ly} L{x} {y}"/>'
                      f'<circle cx="{x}" cy="{y}" r="1.13"/>'
                      f'<rect x="{lx-w/2:g}" y="{ly-1.38:g}" width="{w:g}" height="2.76" rx=".5"/>'
                      f'<text x="{lx}" y="{ly+.58:g}">{key}</text></g>')
    html = (HERE / 'guide.html.in').read_text().replace('<!--PADS-->', '\n'.join(shapes))
    (OUT / 'RevA3_probe_map.html').write_text(html.replace('<!--ROWS-->', '\n'.join(rows)))
    with (HERE / 'probe_nets.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['pad', 'net', 'front_x_mm', 'front_y_mm'])
        writer.writerows((key, *points[key]) for key in sorted(points))
    print(f'{len(points)} pads match schematic, layout, F.Cu and F.Mask. {len(rows)} pairs checked.')


if __name__ == '__main__':
    build()
