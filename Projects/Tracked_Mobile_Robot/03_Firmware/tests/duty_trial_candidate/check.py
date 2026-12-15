"""PC tests for the candidate or the user's saved pair of STM32 files."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
TMR = HERE.parents[2]
CORE = TMR / '03_Firmware/stm32_uart_mvp/Core'
RAW = TMR / 'assets/logs/sensor_design/2026-12-15_sensor_link_38/direct.jsonl.gz'
CASES = [
    ('start 50', 15780, 15794, '15792 1 STOPPED'),
    ('start 60', 16644, 16663, 'CLEAR'),
    ('100 to 50', 17885, 17911, 'CLEAR'),
    ('100 to 40', 18720, 18746, '18732 1 STOPPED'),
]


def signal():
    rows = {}
    with gzip.open(RAW, 'rt') as stream:
        for line in stream:
            status = json.loads(line).get('status')
            if status and status['state'] == 'ARMED':
                tel = status['tel_count']
                reading = tuple(status[key] for key in (
                    'boot_id','encoder_arm_seq','stm_t_ms','left_count','right_count',
                    'left_cps','right_cps','left_pwm','right_pwm'))
                assert status['encoder_valid'] and status['encoder_arm_valid']
                assert not status['stm_stale'] and status['stm_connected']
                assert rows.setdefault(tel,reading)==reading, tel
    return rows


def replay(exe):
    rows = signal()
    for label, start, end, expected in CASES:
        data = []
        first = rows[start]
        for tel in range(start,end+1):
            r = rows[tel]
            assert r[:2] == first[:2] and r[2]-first[2]==(tel-start)*100
            assert r[7] > 0 and r[8] > 0
            data.append(' '.join(map(str, (tel,r[2]-first[2],*r[3:7]))))
        result = subprocess.run([exe,'replay'], input='\n'.join(data)+'\n',
                                capture_output=True,text=True,check=True,timeout=5)
        assert result.stdout.strip()==expected, (label,result.stdout)
        print(f'PASS classifier replay {label}, TEL {start}..{end}: {expected}')


def main():
    if not __debug__:
        raise SystemExit('Use Python without -O')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--saved',action='store_true',help='read Core/Inc and Core/Src')
    args = parser.parse_args()
    source = (CORE/'Src' if args.saved else HERE)/'duty_trial.c'
    header = (CORE/'Inc' if args.saved else HERE)/'duty_trial.h'
    inputs = [source,header,HERE/'test_host.c',HERE/'check.py',RAW]
    before = {p:p.read_bytes() for p in inputs}
    print('PC only:', 'user saved pair' if args.saved else 'candidate', flush=True)
    with tempfile.TemporaryDirectory() as d:
        work = Path(d)
        for p in inputs[:3]:
            (work/p.name).write_bytes(before[p])
        flags = ['gcc','-std=c11','-Wall','-Wextra','-Wconversion','-Werror','-Wpedantic',
                 '-O2','-fsanitize=undefined','-fno-sanitize-recover=all']
        subprocess.run(flags+['-fsyntax-only','duty_trial.c'],cwd=work,check=True,timeout=15)
        exe = work/'check'
        subprocess.run(flags+['test_host.c','-o',exe],cwd=work,check=True,timeout=15)
        subprocess.run([exe],cwd=work,check=True,timeout=10)
        replay(exe)
    for p,data in before.items():
        assert p.read_bytes()==data
        print(hashlib.sha256(data).hexdigest(),p.relative_to(TMR))
    if args.saved:
        for p in [source,header]:
            if p.read_text() != (HERE/p.name).read_text():
                raise SystemExit('Review saved changes in '+p.name)


if __name__=='__main__':
    main()
