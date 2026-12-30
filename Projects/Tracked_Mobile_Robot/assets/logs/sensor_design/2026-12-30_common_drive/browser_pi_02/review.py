"""Recheck the DV1 pre-start expiry with saved inputs only. No hardware I/O."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[4]
sys.path.insert(0, str(PROJECT/'04_PC_Serial_Control/tools'))
from monitor_c46 import replay
from monitor_wifi183 import History, consume


def check(z, tmp):
    web = json.loads(z.read('TMR_TRK183_1798641842185.json'))
    for name in ('raw.bin', 'rx.time', 'status.jsonl'):
        z.extract(name, tmp)
    rows, monitor = replay(tmp)
    assert len(rows) == 2997 and rows[-1]['k1'] == 'BOTH_LOW'
    assert monitor.issues == 1 and monitor.problem == 'trailing partial USB record'
    assert z.read('raw.bin').endswith(b'IMU_GYRO,r')

    h = History()
    with z.open('wire.jsonl') as stream:
        for line in stream:
            page = json.loads(line)
            prev = h.errors
            consume(h, page)
            if h.errors != prev:
                assert h.problem == '#16222 X,rx' and page['at'].startswith('2026-12-30T23:42:42.')
    assert len(h.rows) == 3027 and h.errors == 1 and h.missing == h.before_start
    assert all(r['left_pwm_permille'] == r['right_pwm_permille'] == 0 for r in h.rows)
    assert (h.rows[-1]['reason'], h.rows[-1]['k1']) == ('ESTOP_ACTIVE', 'BOTH_LOW')
    trial, = h.trials.values()
    assert trial == json.loads(z.read('trial-1057720314-3566155662-1314992072.json'))
    assert trial['stm_result'] == monitor.ground_end
    assert (trial['esp_boot'], trial['stm_boot'], trial['dv1_begin']['control']) == (
        web['boot'], web['stm'], web['control'])
    assert web['initial']['seconds'] == 5 and web['stopConfirmed']
    assert web['feedback']['phase'] == 'LINK_ABORTED'
    assert web['feedback']['still'] == [52135, 52235]
    events = trial['events']
    ws = [e for e in events if e.get('dv1') == 'WS_SET']
    tx = [e for e in events if e.get('dv1') == 'SET']
    fb = [e for e in events if e.get('dv1') == 'FEEDBACK']
    sent = [e['data']['q'] for e in web['events']
            if e['kind'] == 'request' and e['data']['op'] == 'DV1_SET']
    timeline = [(e['ms'],e['kind'],e['data'].get('k44'),e['data'].get('q'))
                for e in web['events'] if 330 <= e['ms'] <= 419 and e['kind'] != 'status']
    assert timeline == [(330,'state',187,None), (330,'request',None,5), (352,'state',188,None),
                        (399,'ack',None,5), (419,'state',189,None), (419,'request',None,6)]
    assert sent == [e['q'] for e in ws] == [2, 3, 4, 5, 6, 7]
    assert all(e['ws_session'] == web['session'] for e in ws)
    assert [e['decision'] for e in ws] == ['accepted']*5 + ['owner']
    assert [e['target_seq'] for e in ws[:5]] == [e['target_seq'] for e in tx] == [1, 2, 3, 4, 5]
    assert all(e['targets'] == [500, -500] for e in tx)
    assert [e['accepted_seq'] for e in fb if e['kind'] == 'A'] == [0, 1, 2, 3, 4]
    assert [(e['state'],e['end_reason'],e['accepted_seq'],e['applied_seq']) for e in fb[-2:]] == [
        (state, 'TARGET_EXPIRED', 4, 0) for state in ('OUTPUT_OFF','STOPPED')]
    assert fb[-2]['esp_rx_ms'] < ws[-1]['esp_rx_ms']
    assert monitor.ground_end['gd_on'] == monitor.ground_end['gd_updates'] == 0
    off = monitor.ground_end['gd_end']
    print('USB', len(rows), 'TEL', len(h.rows), 'no PWM. Web result:', web['result'])

    # Recover acceptance times solely on the STM32 clock.
    tel = {r['ms']:r for r in h.rows if r['esp_boot'] == web['boot']
           and r['stm_boot'] == web['stm'] and 51535 <= r['ms'] <= 52235}
    assert list(tel) == list(range(51535, 52236, 100))
    assert all(r['k1']=='BOTH_HIGH' and not (r['left_cps'] or r['right_cps']) for r in tel.values())
    a, b = tel[51935], tel[52035]
    assert (a['last_seq'],b['last_seq']) == (tx[2]['tx'],tx[3]['tx'])
    third, fourth = (r['ms']-r['command_age_ms'] for r in (a,b))
    assert (third, fourth, off) == (51879, 51956, 52039)
    print('STM32 SET3, SET4, end:', third, fourth, off, 'ms. SET4 active:', off-fourth, 'ms')
    for i, (rx, outgoing) in enumerate(zip(ws[:5],tx,strict=True),1):
        print('SET',i,'ESP32 receive, UART record, remaining, hold:',
              rx['ws_rx_ms'],outgoing['esp_rx_ms'],outgoing['remaining_ms'],outgoing['hold_ms'])
    assert tx[4]['esp_rx_ms']-tx[3]['esp_rx_ms'] == 99
    assert [tx[3][k] for k in ('remaining_ms','hold_ms')] == [126,36]

    # Run the project's C decoder and boundary check on the original wire bytes.
    exe = tmp/'check'
    subprocess.run(['cc','-std=c11','-Wall','-Werror','-DTMR_TRACK183_ENABLED=1',
                    '-I',PROJECT/'03_Firmware/shared',HERE/'check.c','-o',exe],check=True)
    wire = ''.join(e['wire']+'\n' for e in (trial['dv1_begin'],fb[3],tx[3],fb[4],tx[4]))
    subprocess.run([exe],input=wire+f'{third} {fourth} {off}\n',text=True,check=True)


if __name__ == '__main__':
    with ZipFile(HERE/'capture.zip') as z, TemporaryDirectory() as folder:
        assert z.testzip() is None
        check(z, Path(folder))
