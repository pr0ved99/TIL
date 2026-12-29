"""Offline cross-check of the single TRK183 straight run, its stop report and its video."""
import csv
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[4]/'05_ROS2_Integration/bench/encoder_odom'))
from compare_motion import History, convert, read, replay, require
from monitor_c46 import GYRO, track183
from monitor_wifi183 import consume
from wifi183 import crc
import trk183_video as optical


def cross_check(d, trial, h, raw):
    state = [e['data'] for e in d['events'] if e['kind'] == 'state'][-1]
    proof, stm = state['proof47'], d['stmResult']
    key = f"{d['boot']}-{proof['stm']}-{state['start67']['base']}"
    require(h.trials == {key: trial}, 'wrong or extra trial')
    esp, end = trial['esp_result'], trial['stm_result']
    plan = esp['requested']
    require(d['initial'] == dict(surface='G', mode='U', dirs='FF', goal=[90]*2, cap=[90]*2,
            ms=0, seconds=2, launch=[0]*2, kp=0, ki=0), 'browser settings')
    req, = [r['data']['frame'] for r in d['events'] if r['kind'] == 'request'
            and r['data']['op'] == 'TX1_RUN']
    require(req.endswith(',v='+plan['wire']) and plan['surface'] == 'G' and plan['mode'] == 'U'
            and plan['directions'] == 'FF' and plan['targets'] == plan['cap_pm'] == [90, 90]
            and plan['seconds'] == 2 and plan['boost_ms'] == 0, 'radio settings')

    boot = raw.rsplit(b'ENC_SELF_TEST', 1)[-1]
    line, = [s for s in boot.splitlines(True) if s.startswith(b'TRK183,')]
    require(track183(line) == end, 'USB and wireless results')
    msg = f"R183,{proof['stm']},{line.decode().strip()}"
    require(stm == dict(stm=proof['stm'], base=end['gd_base'], phase=end['gd_phase'],
            on=end['gd_on'], off=end['gd_off'], end=end['gd_end'], reason=end['gd_reason'],
            pwmMs=end['gd_off']-end['gd_on'], raw=msg+','+crc(msg))
            and stm['raw'] == state['r183'], 'stored R183 and USB')
    require(d['espReason'] == esp['esp_reason'] == state['reason'] == 'new_offer'
            and stm['reason'] == 'time' and stm['pwmMs'] == 2000
            and d['result'] == 'STM32 설정 시간 도달 · 2000 ms · 정지 확인', 'display reason')
    require(proof == dict(stage=3, stm=trial['stm_boot'], stop=esp['stop_seq'],
            ack=esp['ack_ms'], first=esp['first_ms'], second=esp['second_ms'])
            and esp['proof_stage'] == 3 and stm['off'] <= proof['ack'] < proof['first']
            < proof['second'], 'stop sequence')
    events = [(e['ms'], e['data']) for e in d['events'] if e['kind'] == 'status']
    summary = replay('straight_9', d, h)['summary']
    _, reports, gyro, *_ = convert(events, d['boot'], False)
    ticks, imu = [], []
    for row in boot.splitlines(True):
        if (m := GYRO.fullmatch(row)) and gyro[0][0] <= int(m[1]) <= gyro[-1][0]:
            imu.append(tuple(int(m[i]) for i in (1, 2, 5)))
        if row.startswith(b'ENC,'):
            f = dict(kv.split(b'=') for kv in row.strip().split(b',')[1:])
            if gyro[0][0] <= int(f[b't_ms']) <= gyro[-1][0]:
                ticks.append((int(f[b'tim3']), int(f[b'tim5'])))
    require(imu == gyro and ticks and ticks[0][0]-ticks[-1][0] == summary['left_ct']
            and ticks[-1][1]-ticks[0][1] == summary['right_ct'], 'USB IMU and encoder endpoints')
    tel = [t for t in h.rows if t and t['esp_boot'] == d['boot'] and t['stm_boot'] == stm['stm']
           and reports[0]['stm_t_ms'] <= t['ms'] <= reports[-1]['stm_t_ms']]
    require(len(tel) == len(reports) and len({r['issues'] for r in tel}) == 1,
            'missing or invalid telemetry')
    for t, s in zip(tel, reports):
        pwm = 90 if stm['on'] <= t['ms'] < stm['off'] else 0
        require(not any(t[k] for k in ('err','drop','wifi_gap')) and t['k1'] == 'BOTH_HIGH'
                and all(t[k+'_pwm_permille'] == s[k+'_pwm'] == pwm
                        and t[k+'_cps'] == s[k+'_cps'] for k in ('left','right')),
                'inconsistent drive telemetry')
    require([r['ms'] for r in tel[-2:]] == [proof['first'], proof['second']]
            and h.rows[-1]['k1'] == 'BOTH_LOW' and h.rows[-1]['reason'] == 'ESTOP_ACTIVE',
            'stop samples or terminal voltage')
    with (ROOT/'telemetry.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        keys = 'ms encoder_ms pair left_pwm_permille right_pwm_permille left_cps right_cps left_count right_count j7_v j8_v'.split()
        w.writerow(['relative_off_ms', *keys])
        w.writerows([[r['ms']-stm['off'], *(r[k] for k in keys)] for r in tel])
    return dict(odom=summary, display=d['result'], esp=d['espReason'], stm=stm,
                proof=proof, relative_off_ms={k: proof[k]-stm['off'] for k in ('ack','first','second')},
                j7_end_v=h.rows[-1]['j7_v'], j8_end_v=h.rows[-1]['j8_v'])


def measure():
    # The longer, asymmetric window is retained for auditing the original green check.
    with (ROOT/'wide.csv').open() as f:
        wide = list(csv.DictReader(f))
    (sync, _, rows), = optical.replay(ROOT, ROOT)
    require([sync] == read(ROOT/'summary.json') and wide[:len(rows)] == rows, 'signal mismatch')
    green = np.array([float(r['power']) for r in wide])
    red = np.array([[float(r[k]) for k in ('red_a', 'red_b')] for r in wide])
    dark = np.median(red[:8], axis=0)
    lit = np.median(np.sort(red, axis=0)[-6:], axis=0)
    for threshold in (0.25, 0.5, 0.75):
        for lamp in ((red-dark)/(lit-dark) >= threshold).T:
            require(np.array_equal(np.flatnonzero(lamp)+100, np.arange(132,192)),
                    'longer interval changed the red edges')
    require(len(wide) == 161 and sync['review_frames'] == [191,192] and
            sync['on_pair'] == [131,132] and len(rows) == 124, 'unexpected interval')
    ref, tr = [np.genfromtxt(ROOT/name, delimiter=',', names=True)
               for name in ('reference.csv','tracking.csv')]
    require(np.array_equal(tr['frame'], np.arange(100,301)) and
            np.array_equal(ref['frame'], [100,225]), 'tracking windows')
    pitches = np.r_[ref['lower_y'], ref['upper_y']]
    scale = float(np.median(pitches)/2.54)
    theta = np.radians(ref['front_deg'][0])
    result = dict(px_per_mm=scale, wide_green_min=float(green.min()),
                  wide_green_median=float(np.median(green)),
                  balanced_green_median=float(np.median(green[:len(rows)])))
    series = [tr['frame'].astype(int)]
    for name in ('board','body','plate'):
        require(np.all(tr[name+'_inliers'] >= 40), 'weak tracks')
        p = tr[name+'_dy']*np.cos(theta) + tr[name+'_dx']*np.sin(theta)
        p -= np.median(p[:30])
        peak = int(np.argmax(p))
        final = float(np.median(p[140:]))
        require(92 <= peak < 140 and np.ptp(p[140:]) < 1,
                'no stable peak and tail')
        result[name] = dict(peak_frame=peak+100, peak_px=float(p[peak]), final_px=final,
                            min_inliers=int(tr[name+'_inliers'].min()))
        if name == 'plate':
            # Lower than the perfboard. Use only the frame index, never its mm estimate.
            series.append(p)
            continue
        mm = p/scale
        series.append(mm)
        outside = np.flatnonzero(abs(mm-final/scale) > .3)
        result[name].update(final_mm=final/scale, max_mm=float(mm[peak]),
            peak_to_final_mm=float(mm[peak]-final/scale),
            final_band_from=int(outside[-1]+101), tail_span_mm=float(np.ptp(mm[140:])),
            to_peak_mm={str(i):float(mm[peak]-mm[i-100]) for i in sync['review_frames']},
            scale_range_mm=[final*2.54/float(k) for k in (pitches.max(),pitches.min())])
    with (ROOT/'motion.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['frame','board_mm','body_mm','plate_px'])
        w.writerows(zip(series[0], *(np.round(s, 6) for s in series[1:])))
    return result


if __name__ == '__main__':
    history = History()
    with ZipFile(ROOT/'capture.zip') as z:
        for line in z.open('wifi/wire.jsonl'):
            consume(history, json.loads(line))
        usb = z.read('usb/raw.bin')
    data = read(ROOT/'TMR_TRK183_1798543102668.json')
    trial = read(ROOT/'trial-3310902205-100050586-3563341709.json')
    result = cross_check(data, trial, history, usb)
    result['video'] = measure()
    (ROOT/'measurements.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    print(result['display'], result['relative_off_ms'], result['video']['board'])
