"""Recheck this one GND179 capture offline. Write the USB timeline to stdout."""
import csv
import json
from pathlib import Path
import re
from statistics import mean
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / '04_PC_Serial_Control/tools'))
from monitor_c46 import Monitor

trial = json.loads((HERE / 'TMR_G179_1798444480415.json').read_bytes())
assert (trial['schema'], trial['surface'], trial['side']) == (179, 'carpet', 'D')
assert trial['profile'] == 'G179D12040005S' and trial['start'] == [120, -120]
states = [e for e in trial['events'] if e['event'] == 'state']
acks = [e for e in trial['events'] if e['event'] == 'ack']
assert len(acks) == 9 and all(e['accepted'] for e in acks)
last = states[-1]
proof = last['proof47']
assert (last['phase'], last['reason'], proof['stage']) == ('LINK_UNCONFIRMED', 'new_offer', 2)

# The recorder ended without a closed line. Match each complete line to its
# original timestamp and index. Do not synthesize an end time for replay().
with ZipFile(HERE / 'capture.zip') as archive:
    assert archive.testzip() is None
    raw = archive.read('raw.bin').split(b'\n')
    timing = archive.read('rx.time').decode().splitlines()
    wifi = list(map(json.loads, archive.read('status.jsonl').splitlines()))
assert raw.pop() == b'' and timing.pop(0).startswith('opened ')
assert len(raw) == len(timing) == 13097 and len(wifi) == 1644
monitor = Monitor()
enc, adc = {}, {}
for i, (line, stamp) in enumerate(zip(raw, timing, strict=True), 1):
    at, number = stamp.split()
    assert int(number) == i
    row = monitor.usb(at, line + b'\n')
    if monitor.boot != 2:
        continue
    if row:
        adc[row['ms']] = row
    if line.startswith(b'ENC,'):
        ms, l, r = map(int, re.fullmatch(
            rb'ENC,seq=\d+,t_ms=(\d+),tim3=(\d+),tim5=(\d+)\r', line).groups())
        enc[ms] = (l, r)
assert not monitor.issues and not monitor.pending and monitor.boot == 2
g = monitor.ground_end
on, off = g['gd_on'], g['gd_off']
assert (off - on, g['gd_reason'], g['gd_updates']) == (479, 'skew', 0)
assert g['gd_base'] == last['start67']['base'] == proof['stop'] - 4095
assert proof['ack'] == off + 13
peer = [w for w in wifi if w['boot_id'] == trial['boot'] and w['pair41']['stm'] == proof['stm']]
active = [w for w in peer if w['left_pwm'] or w['right_pwm']]
assert len(active) == 3 and all([w['left_pwm'], w['right_pwm']] == trial['start']
                                and on <= w['stm_t_ms'] < off for w in active)
after = [w for w in peer if w['last_seq'] == proof['stop']]
assert all(w['left_pwm'] == w['right_pwm'] == 0 for w in after)
still = next(w for w in after if w['left_cps'] == w['right_cps'] == 0)
assert still['stm_t_ms'] == 55334 and still['stm_t_ms'] - proof['ack'] == 507

# TIM3 and TIM5 both count down in the commanded pivot on this robot.
t0 = on - 1
assert t0 == 54334
base = [adc[t] for t in range(t0 - 9900, t0 + 1, 100)]
assert all(r['k1'] == 'BOTH_HIGH' and enc[r['ms']] == enc[t0] for r in base)
j3, j4 = (mean(r[k] for r in base) for k in ('j3_v', 'j4_v'))
writer = csv.writer(sys.stdout, lineterminator='\n')
writer.writerow('source,stm_ms,from_on_ms,L_fwd,R_rev,abs_gap,J3_delta_mV,J4_delta_mV,J7_V,J8_V,gyro_ms,z_mrad_s'.split(','))
for t in sorted([*range(t0, t0 + 1100, 100), off]):
    if t == off:
        l, r = g['gd_last_l_count'], g['gd_last_r_count']
        assert (l, r) == (123, 23)
        writer.writerow(['skew', t, t-on, l, r, abs(l-r)] + [''] * 6)
        continue
    l, r = (a-b for a, b in zip(enc[t0], enc[t]))
    a = adc[t]
    assert a['k1'] == 'BOTH_HIGH' and a['imu'] == 'OK'
    z = next(z for _, boot, ms, _, _, _, z in monitor.gyro_records
             if boot == 2 and ms == a['gyro_ms'])
    writer.writerow(['ENC', t, t-on, l, r, abs(l-r), round((a['j3_v']-j3)*1000, 2),
                     round((a['j4_v']-j4)*1000, 2), a['j7_v'], a['j8_v'], a['gyro_ms'], z])
