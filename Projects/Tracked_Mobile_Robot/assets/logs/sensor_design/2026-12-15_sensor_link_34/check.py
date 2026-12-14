"""Hash the PC fixture dependencies and check the deterministic exported tables."""
import csv
import hashlib
import os
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'2026-12-14_sensor_link_31'))
from native import SOURCES, EXTRA, TESTS, HERE as PREV

def save(path,files):
    rows=[]
    for f in sorted(set(files)):
        rows.append(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+os.path.relpath(f,HERE))
    path.write_text('\n'.join(rows)+'\n')


def read(name):
    with (HERE/name).open() as f:
        return list(csv.DictReader(f))


if __name__=='__main__':
    assert __debug__
    ref={int(r['request_abs_mm_s']):r for r in read('../2026-12-14_sensor_link_33/levels.csv')}
    scenarios=read('plan.csv')
    assert len(scenarios)==24
    for s in scenarios:
        level=int(s['request_mm_s'])
        direction='forward' if level>0 else 'reverse'
        assert s['measured_speed']=='NOT_MEASURED'
        for side,key in [('L','left_permille'),('R','right_permille')]:
            assert s[key]==ref[abs(level)][direction+'_'+side+'_permille']
    for name in ('plan.csv','feedback.csv','receiver.csv'):
        assert all(r['source']=='SYNTHETIC' for r in read(name))
    assert all(row['zero_end']=='True' for row in read('stops.csv'))
    print('24 comparisons with the 33rd level table. Simulation labels verified.')
    if '--manifest' in sys.argv:
        save(HERE/'inputs.sha256', SOURCES+EXTRA+[
            TESTS/'test_wifi_control_main_page.js',PREV/'native.py',PREV/'replay.py',PREV/'bridge.py',
            HERE.parent/'2026-12-14_sensor_link_33/levels.csv'])
        save(HERE/'evidence.sha256',[p for p in HERE.iterdir() if p.is_file() and p.name!='evidence.sha256'])
