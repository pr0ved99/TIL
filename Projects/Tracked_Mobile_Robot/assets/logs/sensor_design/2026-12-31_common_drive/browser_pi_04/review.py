"""Offline DV1 carpet trial 4. Replay the files, never open a device."""
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT / "04_PC_Serial_Control/tools"))
from monitor_c46 import replay
from monitor_wifi183 import History, consume
from wifi183 import decode_page


def load_capture(z, tmp, prefix=""):
    for name in ("raw.bin", "rx.time", "status.jsonl"):
        z.extract(prefix + name, tmp)
    rows, monitor = replay(tmp / prefix)
    status = [json.loads(line) for line in z.open(prefix + "status.jsonl")]
    return rows, monitor, status


def startup(z, tmp):
    assert hashlib.sha256(z.read('pre.bin')).hexdigest() == (
        '7fc5a0e128244e5afa2942b7deef93b004f814a681d8babadd651c9e1fec61ca')
    for folder, boot, pair, count in (("post_run/", 2618847522, "RESTART", 1080),
                                      ("cold/", 1644554784, "MATCH", 781)):
        rows, mon, status = load_capture(z, tmp, folder)
        assert len(status) == count and not mon.ground_end
        if folder == "cold/":
            assert mon.issues == 1 and mon.problem == "trailing partial USB record"
        else:
            assert not mon.issues
        assert all(r['boot_id'] == boot and r['pair41']['state'] == pair and
                   r['reason'] == 'ESTOP_ACTIVE' and r['k1']['state'] == 'BOTH_LOW' and
                   not any(r[k] for k in ('left_pwm', 'right_pwm', 'left_cps', 'right_cps'))
                   for r in status)
        print(folder, len(rows), "USB,", count, pair)


def wireless(z, boot):
    h, errors, wire = History(), [], {}
    for line in z.open('wire.jsonl'):
        page = json.loads(line)
        before = h.errors
        consume(h, page)
        if h.errors != before:
            errors.append(h.problem)
        if page.get('body'):
            b, _, _, records = decode_page(page['body'])
            if b == boot:
                for idx, tick, msg in records:
                    assert wire.setdefault(idx, (tick, msg)) == (tick, msg)
    assert errors == ['#7488 X,rx']  # STM restart, on the *previous* ESP boot
    assert h.missing - h.before_start == 200 and min(wire) == 201
    assert list(wire) == list(range(201, max(wire) + 1))
    assert not any(s.startswith("X,") for _, s in wire.values())
    trial, = h.trials.values()
    assert trial == json.loads(z.read("trial-3779865176-2588294236-3813487039.json"))
    return trial, wire, [r for r in h.rows if r["esp_boot"] == boot]


def check_samples(raw, wire):
    # Restrict USB to the second STM boot by using its unique tick range.
    usb = raw.decode('ascii', 'replace').splitlines()
    for tag, start in (("K1,seq=", 476), ("IMU_GYRO,rx_ms=", 216)):
        def block(lines):
            samples = []
            for line in lines:
                if not line.startswith(tag):
                    continue
                vals = dict(part.split('=', 1) for part in line.split(',')[1:])
                if 47834 <= int(vals.get("ms", vals.get("rx_ms"))) <= 49450:
                    samples.append((int(vals["seq"]), line))
            return samples
        a, b = block(usb), block(msg for _, msg in wire.values())
        assert a == b and [seq for seq, _ in a] == list(range(start, start + 17))
        print(tag, start, "..", start + 16, "USB == ESP")


def review(z, tmp):
    usb, mon, status = load_capture(z, tmp)
    web = json.loads(z.read("TMR_TRK183_1798647212135.json"))
    trial, wire, tel = wireless(z, web["boot"])
    assert len(usb) == 2791 and not mon.issues and len(tel) == 2121
    assert (web['boot'], web['stm'], web['control']) == (
        trial['esp_boot'], trial['stm_boot'], trial['dv1_begin']['control'])
    assert web['initial']['seconds'] == int(web['settings']['seconds']) == 5
    assert ',G,I,150,180,100,200,150,150,180,100,200,150,250,05,AUT,AUT,' in trial['dv1_begin']['wire']
    assert trial['stm_result'] == mon.ground_end
    end = mon.ground_end
    assert (end['gd_on'], end['gd_off'], end['gd_reason'], end['gd_updates']) == (
        48534, 48956, 'apply_late', 1)
    assert (end['gd_last_l_count'], end['gd_last_r_count']) == (104, -96)
    assert (end['gd_last_l_pm'], end['gd_last_r_pm']) == (180, -180)
    check_samples(z.read('raw.bin'), wire)
    samples = [r for r in usb if r['boot'] == 2 and 476 <= r['seq'] <= 492]
    assert [r['ms'] for r in samples] == list(range(47834, 49435, 100))
    assert all(r['k1'] == 'BOTH_HIGH' and r['imu'] == 'OK' for r in samples)
    ws, sent, fb = ([e for e in trial['events'] if e.get('dv1') == key]
                    for key in ('WS_SET', 'SET', 'FEEDBACK'))
    assert [e['decision'] for e in ws] == ['accepted'] * 16 + ['owner']
    assert [e['target_seq'] for e in sent] == list(range(1, 17))
    assert all(e['targets'] == [500, -500] for e in sent)
    assert [e['accepted_seq'] for e in fb if e['kind'] == 'A'] == list(range(16))
    assert [e['applied_seq'] for e in fb if e['kind'] == 'E'] == [9, 14]
    assert not any(e['end_reason'] != 'NONE' for e in fb)
    lag = [b['esp_rx_ms'] - a['ws_rx_ms'] for a, b in zip(ws[:-1], sent, strict=True)]
    assert (min(lag), max(lag)) == (1, 4)
    assert (fb[-1]['stream_id'], sent[-1]['stream_id'], ws[-1]['stream_id']) == (1853, 1856, 1860)
    assert wire[1857][1].startswith('T,2588294236,READY,STALE,48934,ARMED,NONE,3813487054,54,')
    assert wire[1861][1].startswith('R183,2588294236,TRK183,')
    assert web['result'] == '정지 미확인 · link_inputs' and not web['stopConfirmed']
    state = web['events'][-2]['data']
    assert (state['phase'], state['accepted'], state['applied']) == ('LINK_UNCONFIRMED', 15, 14)
    last = web['events'][-3]['data']
    assert (last['stm_t_ms'], last['pair41']['state'], last['pair41']['ms']) == (48934, 'CANCEL', 48981)
    # The ESP history compacts TEL. Restore this specific line from the
    # browser snapshot of that sample and the recorded firmware's format.
    keys = ('state reason command_age_ms last_seq vx_mmps w_mradps left_pwm right_pwm '
            'left_cps right_cps encoder_valid encoder_t_ms left_count right_count '
            'encoder_arm_valid encoder_arm_seq').split()
    line = 'TEL,t_ms=48934,' + ','.join(f'{k}={int(last[k]) if type(last[k]) is bool else last[k]}'
                                      for k in keys) + ',batt_mv=0,drop=0,err=0\n'
    assert last['drop'] == last['err'] == 0 and len(line.encode('ascii')) == 289
    print(f"TEL 8N1 at 115200: {len(line) * 10000 / 115200:.3f} ms, SET delay {min(lag)}..{max(lag)} ms")
    by_ms = {r['ms']: r for r in tel}
    def output(r):
        return tuple(r[k] for k in ('left_pwm_permille', 'right_pwm_permille', 'left_cps', 'right_cps'))
    assert output(by_ms[48934]) == (180, -180, 180, -140)
    assert output(by_ms[49034]) == (0, 0, 340, -310)
    assert all(not any(output(by_ms[t])) for t in (49334, 49434))
    assert all(not any(output(r)[:2]) for r in tel if r['ms'] >= 49034)
    assert int(by_ms[68134]['right_count']) - int(by_ms[67634]['right_count']) == 74
    assert all(r['reason'] == 'ESTOP_ACTIVE' and r['k1']['state'] == 'BOTH_LOW'
               for r in status[-100:])
    assert usb[-1]['k1'] == 'BOTH_LOW' and not any(output(tel[-1]))
    print(len(usb), 'USB,', len(tel), 'TEL on trial boot,', web['result'], end['gd_reason'],
          end['gd_off'] - end['gd_on'], 'ms')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit("Use Python without -O for replay checks")
    with ZipFile(HERE / "capture.zip") as archive, TemporaryDirectory() as tmp:
        assert archive.testzip() is None
        startup(archive, Path(tmp))
        review(archive, Path(tmp))
