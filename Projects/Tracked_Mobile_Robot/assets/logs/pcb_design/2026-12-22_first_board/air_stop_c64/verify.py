"""Replay the recorded C-64 USB install. No board access or reconstruction of missing data."""
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / '04_PC_Serial_Control/tools'))
from monitor_c46 import GYRO, diagnostics, replay

if not __debug__:
    sys.exit("Run without -O")
for line in (HERE / 'SHA256SUMS').read_text().splitlines():
    digest, file = line.split()
    assert sha256((HERE / file).read_bytes()).hexdigest() == digest, file

folder = HERE / 'install'
raw = (folder / 'raw.bin').read_bytes()
with gzip.open(folder / 'reads.time.gz', 'rt') as chunks:
    assert sum(int(line.split()[1]) for line in chunks) == len(raw)
lines = raw.split(b'\n')
assert lines[-1].startswith(b'LINK_ERR,') and not raw.endswith(b'\n')
assert b'CURRENT_ADC,seq=6638' in lines[5731] and b'IMU_PKT' in lines[5731]
assert lines[5734] == b'ENC_SELF_TEST,wrap=PASS,millirpm=PASS\r'
assert b'AIR48,' not in raw
rows, monitor = replay(folder)
assert len(rows) == 2950 and monitor.issues == 7
assert monitor.problem == 'trailing partial USB record'
adc = [r for r in rows if r['boot'] == 2]
assert [r['seq'] for r in adc] == list(range(1, 1849))
assert [r['ms'] for r in adc] == list(range(343, 185044, 100))
assert adc[0]['k1'] == 'PENDING' and all(r['k1'] == 'BOTH_LOW' for r in adc[1:])
assert all(r['usb_err'] == 0 for r in adc)
assert adc[-1]['issues'] == 6

# Check every ENC record separately. The monitor consumes encoder fields over Wi-Fi.
after = [(i, line + b'\n') for i, line in enumerate(lines[5735:-1], 5736)]
enc = [(i, line) for i, line in after if line.startswith(b'ENC,')]
assert len(enc) == 1848
bad_enc = [i for n, (i, line) in enumerate(enc, 1) if not re.fullmatch(
    rb'ENC,seq=%d,t_ms=\d+,tim3=32768,tim5=2147483648\r\n' % n, line)]
assert bad_enc == [12704, 12973, 13346]
bad_gyro = [i for i, line in after if line.startswith((b'IMU_GYRO,', b'x_ms=', b'rx_ms='))
            and not GYRO.fullmatch(line)]
assert bad_gyro == [8582, 9408, 11349, 14464, 14770]
gyro = [g[2:] for g in monitor.gyro_records if g[1] == 2]
assert len(gyro) == 1839
assert Counter(((b[1] - a[1]) % 256) for a, b in zip(gyro, gyro[1:])) == {1: 1833, 2: 5}
diag = diagnostics([line for _, line in after])
assert len(diag) == 184 and all(d['irq'] == d['err'] == d['lost'] == d['ore'] == 0 for d in diag)

web = [json.loads(s) for s in (folder / 'status.jsonl').read_text().splitlines()]
old, new = web[:951], web[951:]
assert {w['boot_id'] for w in old} == {3501954072}
assert [w['pair41']['state'] for w in old] == (
    ['MATCH'] * 735 + ['STALE'] * 15 + ['RX'] * 20 + ['RESTART'] * 181)
assert len(new) == 987 and {w['boot_id'] for w in new} == {529946930}
assert len((folder / 'wifi.log').read_text().splitlines()) == 13
volts = {(r['seq'], r['ms'], round(1e6*r['j7_v']), round(1e6*r['j8_v']), r['k1']) for r in adc}
samples = set(gyro)
unmatched = []
for w in new:
    pair, k = w['pair41'], w['k1']
    assert w['stm_connected'] and not w['stm_stale'] and w['startup_state'] == 'READY'
    assert (pair['mode'], pair['state'], pair['stm']) == ('AIR048', 'MATCH', 1884325055)
    assert pair['age_ms'] < 300 and (w['state'], w['reason']) == ('FAULT', 'ESTOP_ACTIVE')
    assert w['encoder_valid'] and not w['encoder_arm_valid']
    assert all(int(w[key]) == 0 for key in ('err', 'drop', 'left_pwm', 'right_pwm', 'left_cps',
                                               'right_cps', 'left_count', 'right_count'))
    assert k['valid'] and k['state'] == 'BOTH_LOW'
    assert tuple(k[key] for key in ('seq', 'ms', 'j7_uv', 'j8_uv', 'state')) in volts
    g = tuple(w['gyro'][key] for key in ('rx_ms', 'seq', 'x_mrad_s', 'y_mrad_s', 'z_mrad_s'))
    if g not in samples:
        unmatched.append(g[:2])
assert unmatched == [(55072, 32), (70991, 191)]
print('C-64 USB only: 987/987 MATCH, ESTOP_ACTIVE, zero PWM and speed, K1 matched')
print('Gyro matched 985/987. Malformed USB rows: gyro', bad_gyro, 'ENC', bad_enc)
