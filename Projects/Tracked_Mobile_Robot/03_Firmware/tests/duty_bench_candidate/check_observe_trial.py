"""Offline regression of the one-trial observer. No network access or file updates."""
from contextlib import redirect_stdout
from copy import deepcopy
from datetime import datetime, timedelta
import gzip
from io import StringIO
from ipaddress import IPv4Address
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

import observe_trial as watcher
from track_levels import summarize
from track_stop import stop_rows

DATA = Path(__file__).resolve().parents[3] / 'assets/logs/sensor_design'


def raw(n, name):
    return DATA / f'2026-12-16_sensor_link_{n}' / f'{name}.jsonl.gz'


def read(path):
    with gzip.open(path, 'rt') as stream:
        return list(map(json.loads, stream))


def first_end(rows):
    end = watcher.TrialEnd()
    return next((i for i, (_, t, x) in enumerate(rows) if end(t, x)), None)


def replay(path, folder, mode=None):
    rows = read(path)
    i = first_end(rows)
    assert i is not None, path
    stamp, elapsed, final = rows[i]
    terminal = next(t for _, t, x in rows if x.get('phase') == final['phase'])
    assert 1 <= elapsed - terminal < 1.2
    # Feed only the proposed prefix into the existing independent analysis tools.
    cropped = folder / path.name
    with gzip.open(cropped, 'wt') as out:
        for row in rows[:i+1]:
            out.write(json.dumps(row) + '\n')
    stops = list(stop_rows(path))
    assert stops and stops == list(stop_rows(cropped))
    valid = 0
    if mode:
        levels = list(summarize(path, mode))
        assert levels and levels == list(summarize(cropped, mode))
        valid = sum(r['valid_full_step'] for r in levels)
    print(path.name, final['phase'], stamp[11:23], f'{elapsed-terminal:.3f}s',
          'stop_rows', len(stops), 'levels', valid if mode else '-')
    return valid, len(stops)


def negative_cases(rows):
    start = next(i for i, (_, _, x) in enumerate(rows) if x.get('phase') == 'STOPPING')
    end = first_end(rows)
    data = rows[start-4:end+2]
    assert first_end(data) is not None
    assert first_end([r for r in data if r[-1].get('phase') != 'RUNNING']) is None
    assert first_end([r for r in data if r[-1].get('phase') != 'STOPPING']) is None
    assert first_end(data[:first_end(data)]) is None
    cases = {
        'pv_state': dict(phase='UNCONFIRMED', owner=999, sel=7, session=8, target=2,
                         boot=123, index=99, level=80, fresh=False, lc=10, right=1),
        'STM_UART': dict(stm_connected=False, stm_stale=True, stm_age_ms=250,
                         state='ARMED', encoder_valid=False, left_cps=10, right_pwm=1,
                         boot_id=123, stm_t_ms=100, encoder_t_ms=100, tel_count=7),
    }
    for kind, changes in cases.items():
        for key, value in changes.items():
            modified = deepcopy(data)
            for _, _, x in modified:
                if (kind == 'pv_state' and x.get('phase') == 'ABORTED') or x.get('source') == kind:
                    x[key] = value
            assert first_end(modified) is None, (kind, key)
    for i, (_, _, x) in enumerate(data):
        if x.get('source') == 'STM_UART':
            x['left_count'] = str(i)
    assert first_end(data) is None
    print('No early close: prior result, no STOPPING, short tail, varying counts and',
          sum(map(len, cases.values())), 'changed fields')


def local_read(path, rows):
    a = next(x for _, _, x in rows if x.get('phase') == 'ABORTED')
    b = next(x for _, _, x in reversed(rows) if x.get('source') == 'STM_UART')
    def write(age, tel):
        t = (datetime.now().astimezone() - timedelta(seconds=age)).isoformat()
        path.write_text(' ' * 70000 + '\n' + json.dumps([t, 1, a]) + '\n'
                        + json.dumps([t, 1, tel]) + '\n' + '["partial')
    write(0, b)
    assert 'ABORTED' in watcher.snapshot(path)
    for age, tel in [(1, b), (0, dict(b, boot_id=0)), (0, dict(b, stm_stale=True))]:
        write(age, tel)
        try:
            watcher.snapshot(path)
        except ValueError:
            continue
        raise AssertionError('invalid snapshot')
    print('Local status: complete records only, old data, boot change, stale telemetry')


def transport(folder, rows):
    """Run the real recorder against a mock socket and the original receive clock."""
    end = first_end(rows)
    start = next(i for i, (_, _, x) in enumerate(rows) if x.get('phase') == 'STOPPING') - 4
    excerpt = deepcopy(rows[start:end+1])
    client = MagicMock()
    ws = client.connect.return_value.__enter__.return_value
    path = folder / 'wire.jsonl'
    for _, _, x in excerpt:
        if x.get('kind') == 'pv_state':
            x['ticket'] = 123
    ws.recv.side_effect = [json.dumps(x) for _, _, x in excerpt]
    with patch.dict(sys.modules, {'websockets.sync.client': client}), patch('observe.time') as clock:
        clock.monotonic.side_effect = [0] + [t for _, t, _ in excerpt for _ in range(2)]
        with redirect_stdout(StringIO()):
            assert watcher.record(IPv4Address('192.168.0.17'), path, 600, until=watcher.TrialEnd())
    client.connect.assert_called_once()
    ws.send.assert_called_once_with('HELLO')
    client.connect.return_value.__exit__.assert_called_once()
    saved = list(map(json.loads, path.read_text().splitlines()))
    assert len(saved) == len(excerpt) and saved[-1][2]['phase'] == 'ABORTED'
    assert all('ticket' not in x for _, _, x in saved) and saved[-1][2]['offered'] is True
    print('Mock transport: one connection, HELLO only, ticket removed, last row saved, closed')


def main():
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        modes = {4:'DOWN', 5:'DOWN', 6:'RDOWN', 7:'RDOWN', 8:'DOWN',
                 9:'RDOWN', 10:'DOWN', 11:'RDOWN'}
        runs = [replay(raw(54, f'board/bench{i:02}'), folder, modes.get(i)) for i in range(2, 12)]
        left = raw(55, 'left_forward/left')
        runs.append(replay(left, folder, 'DOWN'))
        assert sum(x[0] for x in runs) == 379 + 49
        print('Preserved 428 full steps and', sum(x[1] for x in runs), 'stop rows')
        for name in ('run03', 'run11', 'run14'):
            assert first_end(read(raw(53, name))) is None
        assert first_end(read(raw(55, 'board/wait'))) is None
        usb = read(raw(56, 'usb'))
        assert first_end(usb) is None
        states = [x for _, _, x in usb if x.get('kind') == 'pv_state']
        tel = [x for _, _, x in usb if x.get('source') == 'STM_UART']
        assert len(states) == 51 and all(x['phase'] == 'ABORTED' for x in states)
        assert len(tel) == 52 and len({x['tel_count'] for x in tel}) == 31
        assert all(x['reason'] == 'ESTOP_ACTIVE' and watcher.zero(x, (
            'left_pwm', 'right_pwm', 'left_cps', 'right_cps')) for x in tel)
        print('Three UNCONFIRMED records, WAIT and previous ABORTED kept open')
        # 52 predates separate track selection. Supply only the missing target field.
        passed = read(raw(52, 'live'))
        for _, _, x in passed:
            if x.get('kind') == 'pv_state':
                x['target'] = 0
        assert passed[first_end(passed)][-1]['phase'] == 'PASS'
        print('52 PASS replay with target=0 added')
        rows = read(left)
        transport(folder, rows)
        negative_cases(rows)
        local_read(folder/'status.jsonl', rows)
        with patch.object(watcher.subprocess, 'run') as ss, patch.object(watcher, 'record') as record:
            ip = IPv4Address('192.168.0.17')
            ss.return_value.stdout = 'chrome\npython\n'
            try:
                watcher.capture(ip, folder/'not-used', 10)
            except ValueError:
                pass
            else:
                raise AssertionError('no socket slot')
            record.assert_not_called()
            ss.return_value.stdout = 'chrome\n'
            with redirect_stdout(StringIO()):
                watcher.capture(ip, folder/'not-used', 10)
            record.assert_called_once()
        print('Two established connections refused locally, one allowed in mock')


if __name__ == '__main__':
    main()
