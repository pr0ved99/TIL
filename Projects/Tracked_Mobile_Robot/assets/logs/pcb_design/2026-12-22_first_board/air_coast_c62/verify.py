"""Replay both C-62 USB-only captures without accessing either board."""
from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / '04_PC_Serial_Control/tools'))
from monitor_c46 import diagnostics, replay

if not __debug__:
    sys.exit('Run without -O')
for line in (HERE / 'SHA256SUMS').read_text().splitlines():
    digest, name = line.split()
    assert sha256((HERE / name).read_bytes()).hexdigest() == digest, name


def check(folder, start, end, expected_pair, reports, err):
    path = HERE / folder
    raw = (path / 'raw.bin').read_bytes()
    with gzip.open(path / 'reads.time.gz', 'rt') as chunks:
        assert sum(int(line.split()[1]) for line in chunks) == len(raw)
    # Keep the USB boundary fragments in the raw capture. Only complete rows are joined.
    lines = [line + b'\n' for line in raw.split(b'\n')[:-1]]
    rows, monitor = replay(path)
    assert monitor.issues == 1 and monitor.problem == 'trailing partial USB record'
    assert all(row['issues'] == row['usb_err'] == 0 for row in rows)
    assert [row['seq'] for row in rows] == list(range(start, end + 1))
    assert all(row['k1'] == ('PENDING' if row['seq'] == 1 else 'BOTH_LOW') for row in rows)
    assert all(row['boot'] == 1 and row['ms'] == rows[0]['ms'] + 100*i
               for i, row in enumerate(rows))
    assert not any(line.startswith(b'AIR48,') for line in lines)
    enc = [line for line in lines if line.startswith(b'ENC,')]
    assert enc and all(line.endswith(b'tim3=32768,tim5=2147483648\r\n') for line in enc)
    diag = diagnostics(lines)
    assert all(d['err'] == d['irq'] == d['ore'] == err and d['lost'] == 0 for d in diag)
    if start == 1:
        assert diag[0]['ms'] == 1000 and len(diag) == 66
        assert b'ENC_SELF_TEST,wrap=PASS,millirpm=PASS\r\n' in lines
    gyro = [g[2:] for g in monitor.gyro_records]
    assert gyro and all((b[1] - a[1]) % 256 == 1 and 0 < b[0] - a[0] < 300
                        for a, b in zip(gyro, gyro[1:]))
    known_gyro = set(gyro)
    volt = {(r['seq'], r['ms'], round(1e6*r['j7_v']), round(1e6*r['j8_v']), r['k1'])
            for r in rows}
    web = [json.loads(line) for line in (path / 'status.jsonl').read_text().splitlines()]
    assert len(web) == reports and len({w['boot_id'] for w in web}) == 1
    missing = []
    for w in web:
        assert w['stm_connected'] and not w['stm_stale'] and w['startup_state'] == 'READY'
        assert (w['pair41']['mode'], w['pair41']['state']) == ('AIR048', expected_pair)
        assert (w['state'], w['reason']) == ('FAULT', 'ESTOP_ACTIVE')
        assert w['encoder_valid'] and not w['encoder_arm_valid'] and w['err'] == err
        assert all(int(w[k]) == 0 for k in ('drop', 'left_pwm', 'right_pwm', 'left_count',
                                            'right_count', 'left_cps', 'right_cps'))
        k1 = w['k1']
        assert k1['valid'] and k1['state'] == 'BOTH_LOW'
        if tuple(k1[k] for k in ('seq', 'ms', 'j7_uv', 'j8_uv', 'state')) not in volt:
            missing.append(k1['seq'])
        assert tuple(w['gyro'][k] for k in ('rx_ms', 'seq', 'x_mrad_s', 'y_mrad_s',
                                             'z_mrad_s')) in known_gyro
    # The logger opened in the middle of seq 319 on the already running STM32.
    assert missing == ([319] if folder == 'install' else [])
    print(folder, len(rows), 'ADC,', len(enc), 'encoder,', len(gyro), 'gyro,',
          len(diag), 'diagnostics,', len(web), expected_pair, 'err', err,
          'K1 matched', len(web) - len(missing))
    return web[0]['boot_id']


before = check('install', 320, 2207, 'RESTART', 1257, 0)
after = check('paired', 1, 661, 'MATCH', 419, 1)
assert before != after
