"""Verify Markdown in a temporary directory. --saved checks the user's inputs read-only."""
import argparse
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
FW = HERE.parents[1]
ROOT = FW.parent
BASE = '833acf0e'


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def reviewed(saved):
    files = {}
    final = {}
    for row in (HERE/'sources.txt').read_text().splitlines():
        before, after, filename = row.split()
        original = subprocess.check_output(['git', 'show', f'{BASE}:./{filename}'], cwd=FW).decode()
        assert digest(original) == before, filename
        files[filename] = original.splitlines(True)
        final[filename] = after
    sections = (HERE/'README.md').read_text().split('\n### ')[1:]
    assert len(sections) == 12 and len(files) == 6
    top = {k:len(v)+1 for k,v in files.items()}
    for i, part in enumerate(sections, 1):
        m = re.match(r'(\d+)\. \[([^ ]+) (\d+)(?:~(\d+))?행\]\(\.\./\.\./([^#]+)#L(\d+)-L(\d+)\) · (.+)', part)
        assert m and int(m[1]) == i, part[:100]
        name, lo, hi = m[5], int(m[6]), int(m[7])
        assert Path(name).name == m[2] and m[3] == m[6] and (m[4] or m[3]) == m[7]
        assert 0 < lo <= hi < top[name], name
        top[name] = lo
        code, = re.findall(r'^\x60{3}c\n(.*?)^\x60{3}$', part, re.S | re.M)
        entries = part.split('\x60\x60\x60c\n')[0].strip().splitlines()[-4:]
        assert len(entries) == 4 and all(line.startswith(f'- **{label}**') and len(line) > 24
                for line, label in zip(entries, ('역할', '연결', '변경', '교체 범위'))), i
        files[name][lo-1:hi] = code.splitlines(True)
    result = {name:''.join(lines) for name,lines in files.items()}
    for name, source in result.items():
        assert digest(source) == final[name], name
        if saved:
            assert (FW/name).read_text() == source, f'unexpected saved source: {name}'
    print('PASS 12 guide blocks, 6 source digests, mode:', 'saved' if saved else 'temporary', flush=True)
    return result


def run(root, browser):
    tests = root/'03_Firmware/tests'
    for ident in (133, 145):
        cmd = [sys.executable, '-B', tests/f'ground_pi_{ident}/check{ident}.py']
        subprocess.run(cmd + (['--browser'] if browser else []), cwd=root, check=True)
    subprocess.run([sys.executable, '-B', tests/'motor_bench/check150.py'], cwd=root, check=True)


def main():
    if not __debug__:
        raise SystemExit('enable assertions')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--saved', action='store_true')
    parser.add_argument('--browser', action='store_true')
    args = parser.parse_args()
    files = reviewed(args.saved)
    with TemporaryDirectory() as work:
        copy = Path(work)
        for folder in ('03_Firmware/shared', '03_Firmware/stm32_uart_mvp/Core',
                       '03_Firmware/esp32_wifi_link/main', '03_Firmware/tests', '05_ROS2_Integration/bench'):
            shutil.copytree(ROOT/folder, copy/folder, ignore=shutil.ignore_patterns('__pycache__', '*.pyc', 'wifi_link_config.h'))
        for pattern in ('sensor_design/2026-12-14_sensor_link_31/*.py',
                        'sensor_design/2026-12-20_sensor_link_123/output/diagnose.py',
                        'wifi_link/2026-10-20_track_geometry_14t_revision/geometry_model.json'):
            for path in (ROOT/'assets/logs').glob(pattern):
                dest = copy/path.relative_to(ROOT)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, dest)
        for name, source in files.items():
            dest = copy/'03_Firmware'/name
            assert dest.resolve().is_relative_to(copy)
            dest.write_text(source)
        run(copy, args.browser)
        # Variants are written only in the disposable project, even with --saved.
        header = copy/'03_Firmware/shared/ground_pi.h'
        baseline = header.read_text()
        key = '#define GROUND_TURN_START_PM 90'
        assert baseline.count(key) == 1
        for pm in (95, 100):
            header.write_text(baseline.replace(key, f'#define GROUND_TURN_START_PM {pm}'))
            cmd = [sys.executable, '-B', copy/'03_Firmware/tests/ground_pi_169/variant.py', str(pm)]
            subprocess.run(cmd + (['--browser'] if args.browser else []), cwd=copy, check=True)


if __name__ == '__main__':
    main()
