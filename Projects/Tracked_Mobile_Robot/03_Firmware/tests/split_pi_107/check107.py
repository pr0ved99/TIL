"""Read the 107 instructions or user-saved sources. Host C only, no device I/O."""
import argparse
import hashlib
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
FW = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / 'speed_500_101'))
sys.path.insert(0, str(FW.parent / '05_ROS2_Integration/bench/nav2_first_goal'))
from check101 import Client, Case, base, installed, run
from forward_pair import ForwardPI

PROFILES = [('PI_PAIR', 'J', 320), ('PI_R280', 'K', 280), ('PI_R230', 'L', 230)]


def read_sources(guide):
    """Read only. Never apply edits in either MCU project."""
    expected = {}
    for row in (HERE / 'sources.txt').read_text().splitlines():
        before, after, relative = row.split()
        expected[relative] = after
    if not guide:
        return {FW / name: (FW / name).read_text() for name in expected}
    # Reconstruct from the same input even if a user is midway through editing.
    text = {}
    for row in (HERE / 'sources.txt').read_text().splitlines():
        before, _, name = row.split()
        raw = subprocess.check_output(['git', 'show', 'b3eabf21:./' + name], cwd=FW)
        assert hashlib.sha256(raw).hexdigest() == before
        text[name] = raw.decode().splitlines(keepends=True)
    for block in (HERE / 'README.md').read_text().split('\n### ')[1:]:
        m = re.search(r'\[(\d+)(?:~(\d+))?행\]\(../../([^#]+)#L(\d+)\) (교체|삭제)', block)
        assert m and m[1] == m[4], block[:100]
        code = re.findall(r'```c\n(.*?)```', block, re.S)
        assert len(code) == int(m[5] == '교체')
        text[m[3]][int(m[1])-1:int(m[2] or m[1])] = ''.join(code).splitlines(keepends=True)
    result = {}
    for name, lines in text.items():
        code = ''.join(lines)
        assert hashlib.sha256(code.encode()).hexdigest() == expected[name], name
        result[FW / name] = code
    return result


def build(work, sources):
    files = installed()
    files.update(sources)
    for path, source in sources.items():
        if path.name.startswith('speed_controller.'):
            (work / path.name).write_text(source)
    native_run = subprocess.run

    def compile_host(args, *rest, **kwargs):
        # The older fixture names speed_controller.c directly in its host gcc command.
        original = FW / 'stm32_uart_mvp/Core/Src/speed_controller.c'
        if original in args:
            args = [work / original.name if path == original else path for path in args]
        return native_run(args, *rest, **kwargs)

    with patch.object(subprocess, 'run', compile_host):
        page = base.prev.build(work, files)
    assert "connect-src 'none'" in page and 'WebSocket(' not in page
    assert 'SENSOR-LINK 107' in page
    for path, source in sources.items():
        if path.name != 'wifi_link_main.c':
            assert (work / path.name).read_text() == source
    return page


def check_normal(work, mode, tag, floor, chunk):
    client = Client(Case('steady', 500, chunk=chunk, phase='PASS'), mode)
    lines = client.run(work)
    final = client.states[-1][1]
    assert final['phase'] == 'PASS' and final['index'] == 2 and final['updates'] == 47
    assert (final['goal'], final['goalR'], final['ctl']) == (500, floor, mode)
    assert all(final[key] == 0 for key in ('left', 'right', 'lc', 'rc'))
    writes = base.test.outputs(lines)
    assert writes[0][1:] == (90, 90) and writes[-1][1:] == (0, 0)
    start, end = [int(s.split('t_ms=')[1]) for s in lines if s.startswith('RX ') and 'DUTY_POINT,' in s]
    assert end - start == 5000
    model = ForwardPI()
    reports = [s.split(' ', 2)[2].split(',') for s in lines if s.startswith('RX ') and ',DRIVE,' in s]
    assert len(reports) == 47
    for n, row in enumerate(reports, 1):
        assert row[:5] == [tag, '5', '500', str(n), 'DRIVE']
        x = {key: int(v) for key, v in (s.split('=') for s in row[5:])}
        assert x['rg'] == max(floor, 500 - 15*n)
        t = x['t_ms']
        model.receive(t, t, (500, x['rg']))
        assert model.update(t, (x['lc'], x['rc'])) == (x['lp'], x['rp'])
        assert 0 < x['lp'] <= 100 and 0 < x['rp'] <= 100
    for _, state in client.states:
        if state.get('ctl') == mode:
            assert state['goalR'] == max(floor, 500 - 15 * state['updates'])


def check_faults(work, mode):
    for name, reason in [('release', 'released'), ('no_right', 'no_start'),
                         ('late_stall', 'stopped'), ('reverse', 'reverse'),
                         ('mode_keep', 'stm_rejected'), ('mode_start', 'stm_rejected'),
                         ('mode_drive', 'speed_tag'), ('no_keep', 'ack_timeout'),
                         ('stop_tel_lost', 'stop_timeout')]:
        phase = 'UNCONFIRMED' if name == 'stop_tel_lost' else 'ABORTED'
        client = Client(Case(name, 500, phase=phase), mode)
        lines = client.run(work)
        final = client.states[-1][1]
        assert (final['phase'], final['reason']) == (phase, reason), (mode, name, final)
        writes = base.test.outputs(lines)
        if writes:
            assert writes[-1][1:] == (0, 0)
        if name == 'late_stall':
            assert final['sides'] == 2 and final['updates'] == 40
            assert writes[-1][0] == next(int(l.split()[1]) for l in lines if ',DUTY_ABORT,' in l)
    for goal, start in [(-500, 90), (320, 90), (280, 70), (230, 70), (500, 70), (500, 100)]:
        run(work, 'invalid500', goal, mode, 'IDLE', start)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--guide', action='store_true', help='use the reviewed Markdown blocks')
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit('Assertions required')
    sources = read_sources(args.guide)
    print('Mode:', 'guide' if args.guide else 'saved sources', flush=True)
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        build(work, sources)
        for mode, tag, floor in PROFILES:
            for chunk in (64, 9):
                check_normal(work, mode, tag, floor, chunk)
            check_faults(work, mode)
            print(mode, floor, 'OK: 2 normal runs x 47 reports, 9 fault cases, 6 rejections')
        for goal in (280, 300, 320, -280, -300, -320):
            for mode in ('OFF', 'P', 'PI'):
                run(work, goal=goal, mode=mode)
        run(work)
        print('Existing equal targets: 18 OFF/P/PI runs plus forward PI 500 OK')


if __name__ == '__main__':
    main()
