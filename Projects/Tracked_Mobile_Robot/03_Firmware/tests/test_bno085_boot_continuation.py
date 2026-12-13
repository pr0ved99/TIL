"""SENSOR-LINK-09. Test the observed header and synthetic follow-up packets on PC."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

import test_bno085_boot_recovery as boot
from test_wasd_sensor_link import once

EVIDENCE = boot.HERE.parents[1] / 'assets/logs/sensor_design/2026-12-13_sensor_link_09'
FORMAT = 'ready_packet_format'
TIMEOUT = 'first_packet_timeout'


def prepare(work, mode):
    core = boot.make_core(work, 'saved')
    source = core / 'Src/main.c'
    guide = (boot.HERE / 'bno085_boot_continuation_ko.md').read_text()
    block, = re.findall(r'^\x60{3}c\n(.*?)^\x60{3}$', guide, re.M | re.S)
    anchor = '    if (length < 5U || length > sizeof boot_packet || (boot_packet[1] & 0x80U)) {'
    original = source.read_text()
    if mode != 'saved':
        assert hashlib.sha256(original.encode()).hexdigest() == json.loads(
            (EVIDENCE / 'saved.json').read_text())['normalized_main_sha256']
    if mode == 'candidate':
        source.write_text(once(original, anchor, block + anchor))
    if mode != 'before':
        assert boot.guide_lines(block + anchor) in boot.guide_lines(source.read_text())
    return core


def run(work, mode):
    core = prepare(work, mode)
    boot.prepare_stm(work, core, expected_bench=0)
    (work / 'stm.c').write_text(boot.fixture())
    subprocess.run(['cc', '-std=c11', '-Wall', '-Werror', '-I.', 'stm.c', '-o', 'boot'],
                   cwd=work, timeout=15, check=True)
    header = json.loads((EVIDENCE / 'run01/prefix.json').read_text())['bytes']
    assert header == [192, 128, 3, 1]
    before = mode == 'before'
    rows = []

    def case(name, packets, result, reads, resets=0, sets=0, delay=10, scenario='guard'):
        text = subprocess.check_output([work/'boot', scenario, packets, str(delay)], timeout=3, text=True)
        reason, *fields = text.split()
        r, s, gyro, count, ms = map(int, fields)
        assert (reason, count, r, s) == (result, reads, resets, sets), (name, text)
        assert (gyro > 0) == (reason == 'OK'), (name, text)
        if result == TIMEOUT:
            assert ms == 500, (name, text)
        rows.append(dict(case=name, packets=packets, result=reason, resets=r, sets=s,
                         samples=gyro, reads=count, mock_boot_ms=ms))

    for name, packets, outcome, n in [
        ('header_only', 'C', TIMEOUT, 1),
        ('complete_next', 'CN', 'OK', 2),
        ('two_fragments', 'CCN', 'OK', 3),
        ('next_boot', 'CAIR', 'OK', 4),
        ('empty_next', 'CZ', TIMEOUT, 2),
        ('bad_next', 'CM', FORMAT, 2),
        ('read_error_next', 'CE', 'first_read_fail', 2),
    ]:
        if before:
            case(name, packets, FORMAT, 1, scenario='saved_header')
        else:
            case(name, packets, outcome, n, sets=int(outcome == 'OK'), scenario='skip_header')
    case('channel_2', 'KN', FORMAT, 1)
    case('length_277', 'LN', FORMAT, 1)
    case('length_3', 'TN', FORMAT, 1)
    case('after_advert', 'ACIR', FORMAT, 2)
    case('after_reset', 'CAIR', FORMAT, 1, resets=1, delay=900)
    case('normal_24', 'N', 'OK', 1, sets=1)
    for c in json.loads((EVIDENCE / 'saved.json').read_text())['cases']:
        name, packets, delay, status, r, s = next(row for row in boot.CASES if row[0] == c['case'])
        case(name, packets, status, c['reads'], r, s, delay, name)
        assert rows[-1]['samples'] == c['samples'] and rows[-1]['mock_boot_ms'] == c['mock_boot_ms']
    sha = hashlib.sha256((core/'Src/main.c').read_text().encode()).hexdigest()
    return dict(scope='Native PC mocks only. Synthetic payloads and packet ordering.',
                mode=mode, normalized_main_sha256=sha, passed=len(rows), cases=rows)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode', choices=['before', 'candidate', 'saved'])
    args = cli.parse_args()
    if not __debug__:
        raise SystemExit('Assertions must be enabled')
    with tempfile.TemporaryDirectory(prefix='boot-fragment-') as tmp:
        print(json.dumps(run(Path(tmp), args.mode), indent=2))
