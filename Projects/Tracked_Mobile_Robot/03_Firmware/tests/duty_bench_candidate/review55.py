"""Check the three proposed paste blocks on the host without writing any firmware."""
from hashlib import sha256
from pathlib import Path
import re
import runpy
import sys
from tempfile import TemporaryDirectory

import verify
import sequence

HERE = Path(__file__).resolve().parent
BASE = '3078d0dda72f917387a062a1e90368fb7e6063e4777e93849f98f74426bdfb42'
PROPOSED = '5890545c2dbcce264a5e1da9ced5dcfa75e70facdd882a8417c85418c033e012'
REGRESSION = ('check_seek', 'verify', 'check_ready', 'check_state_gap', 'check_finish',
              'check_finish_pair', 'check_finish_board', 'check_target', 'check_stop_replay',
              'check_next_screen', 'check_abort_reply')
NEW = ('check_abort_pair', 'check_abort_order')


def proposal(source):
    blocks = re.findall(r'^```c\n(.*?)^```$', (HERE/'SENSOR_LINK_55.md').read_text(), re.M | re.S)
    assert len(blocks) == 3
    body = source.read_bytes()
    if sha256(body).hexdigest() == PROPOSED:
        assert all(body.count(b.encode()) == 1 for b in blocks)
        return body
    assert sha256(body).hexdigest() == BASE, 'Source changed. Recheck the three replacement ranges.'
    lines = body.decode().splitlines(keepends=True)
    for (start, end), block in zip(((4159,4186), (430,548), (288,288)), blocks):
        lines[start-1:end] = [block]
    result = ''.join(lines).encode()
    assert sha256(result).hexdigest() == PROPOSED, 'Paste blocks do not match the reviewed candidate'
    return result


def main():
    if not __debug__:
        raise SystemExit('Assertions required. Run without python -O.')
    original = verify.ESP
    if sys.argv[1:] == ['--saved']:
        assert sha256(original.read_bytes()).hexdigest() == PROPOSED, 'Not the exact reviewed version'
        proposal(original)
        print('Saved ESP32 source matches all three blocks')
        return
    if sys.argv[1:] == ['--all']:
        tests = REGRESSION + NEW
    else:
        tests = sys.argv[1:] or NEW
    assert all(t in REGRESSION + NEW for t in tests)
    with TemporaryDirectory() as tmp:
        candidate = Path(tmp)/original.name
        candidate.write_bytes(proposal(original))
        for f in original.parent.glob('wifi_control_*.[ch]'):
            (candidate.parent/f.name).symlink_to(f)
        print('Host candidate SHA256', PROPOSED, flush=True)
        verify.ESP = sequence.ESP = candidate
        for name in tests:
            print('===', name, flush=True)
            sys.argv = [str(HERE/(name+'.py'))]
            if name == 'verify':
                sys.argv.extend(['--single', '--full'])
            if name == 'check_stop_replay':
                sys.argv.append(str(HERE.parents[2]/'assets/logs/sensor_design/2026-12-16_sensor_link_53'))
            runpy.run_path(sys.argv[0], run_name='__main__')
            print('OK', name, flush=True)


if __name__ == '__main__':
    main()
