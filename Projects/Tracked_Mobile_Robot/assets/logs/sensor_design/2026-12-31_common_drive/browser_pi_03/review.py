"""Replay the captured DV1 stop and two isolated firmware paths. No device I/O."""
import ast
import hashlib
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
FW = ROOT / '03_Firmware'
COMMON = FW / 'tests/common_drive'
STM = FW / 'stm32_uart_mvp/Core/Src/uart_mvp_protocol.c'
ESP = FW / 'esp32_wifi_link/main'
sys.path[:0] = [str(ROOT / '04_PC_Serial_Control/tools'), str(COMMON)]
from monitor_c46 import replay
from monitor_wifi183 import History, consume
from wifi183 import decode_page
from check_drive_link import host_source


def recorded_protocol():
    # The installed firmware used the gyro-first scheduler. Keep the original
    # comparison reproducible after the working tree gains a different policy.
    data = STM.read_bytes()
    digest = '20796e3538cf1c6d9efadb93fc6ab70281ac12cd93edcf1ebe59051ef591e802'
    if hashlib.sha256(data).hexdigest() != digest:
        data = subprocess.check_output(
            ['git', 'show', '21271cefdefa739e9eb172b6aa54322d8a19c603:./' +
             STM.relative_to(ROOT).as_posix()], cwd=ROOT)
    assert hashlib.sha256(data).hexdigest() == digest
    return data.decode()


def pc_checks(tmp, lines):
    flags = ['cc', '-std=c11', '-O1', '-Wall', '-Werror', '-Wno-unused-function',
             '-fsanitize=address,undefined', '-fno-sanitize-recover=all', '-no-pie']
    src = recorded_protocol()
    # Use the actual STM scheduler, declarations and thresholds. Stub only its surroundings.
    slots = src[src.index('#define UART_TX_RESPONSE_SLOTS'):src.index('void uart_mvp_queue_gyro(')]
    k1_vars = src.index('static char s_tx_k1[')
    k1 = src[k1_vars:src.index('#if TMR_TRACK183_ENABLED', k1_vars)]
    poll = src[src.index('static void uart_tx_poll(void){'):].split('\n}', 1)[0] + '\n}\n'
    # Move just the gyro selection block in the temporary PC translation unit.
    gyro = poll.index('#if TMR_GYRO_STREAM_ENABLED')
    k1_start = poll.index('#if TMR_K1_RUNTIME_ENABLED', gyro)
    after_k1 = poll.index('    else {', k1_start)
    candidate = (poll[:gyro] + poll[k1_start:after_k1] +
                 poll[gyro:k1_start] + poll[after_k1:])
    for variant, scheduler in enumerate((poll, candidate)):
        (tmp / 'poll.inc').write_text(slots + '#endif\n' + k1 + scheduler)
        subprocess.run([*flags, '-I', tmp, f'-DPC_K1_FIRST={variant}',
                        HERE / 'transmit.c', '-o', tmp / 'tx'], check=True)
        subprocess.run([tmp / 'tx'], check=True)
    unit = host_source().rsplit('int main(void)', 1)[0] + (HERE / 'receive.c').read_text()
    (tmp / 'rx.c').write_text(unit)
    subprocess.run([*flags, '-I', ESP, '-I', FW / 'shared', '-I', COMMON,
                    '-DTMR_TRACK183_ENABLED=1', tmp / 'rx.c',
                    *sorted(ESP.glob('wifi_control_*.c')), '-o', tmp / 'rx'], check=True)
    for case in ('continuous', 'skip544'):
        subprocess.run([tmp / 'rx', case], input=b''.join(lines), check=True)


def timing(web, trial, wire, k1):
    """Bound the serialized path from accepting SET 18 to logging ADC 544."""
    # The compact T history omits fields. Recover the complete TEL using
    # the browser status for this exact STM tick and the original format.
    s = next(e['data'] for e in web['events'] if e['kind'] == 'status'
             and e['data']['stm_t_ms'] == 54635)
    src = recorded_protocol()
    start = src.index('uart_sendf("TEL,') + len('uart_sendf(')
    fmt = ast.literal_eval('(' + src[start:src.index('",\n', start) + 1] + ')')
    fields = ('stm_t_ms state reason command_age_ms last_seq vx_mmps w_mradps '
              'left_pwm right_pwm left_cps right_cps encoder_valid encoder_t_ms '
              'left_count right_count encoder_arm_valid encoder_arm_seq drop err')
    tel = fmt % tuple(s[k] for k in fields.split())
    assert s['last_seq'] == trial['base'] + 18 and s['stm_t_ms'] - s['command_age_ms'] == 54634
    assert wire[2128][1].startswith('T,986026409,READY,STALE,54635,ARMED,NONE,667663460,1,')
    assert wire[2129][1].startswith('IMU_GYRO,rx_ms=54660,')
    assert wire[2130][1].startswith('D183,986026409,544,54634,')
    # ADC processing lag 1 ms: K1 could only be queued at or after STM 54635.
    assert int(wire[2130][1].split(',')[10]) == 1
    # Strip the ESP history wrapper. SET, FEEDBACK and D183 end in LF,
    # IMU_GYRO and K1 in CRLF. All other websocket events are out of band.
    request, ack, applied = [wire[i][1].split(',', 2)[2] + '\n' for i in (2123, 2124, 2125)]
    assert request.startswith('SET,DV1,') and 'ACCEPTED' in ack and 'APPLIED' in applied
    lengths = list(map(len, (request, ack, applied, tel, wire[2129][1] + '\r\n',
                             wire[2130][1] + '\n', k1)))
    assert lengths == [89, 104, 103, 288, 68, 89, 84]
    assert wire[2122][1].endswith(',18,accepted')
    sent = next(e for e in trial['events'] if e['stream_id'] == 2123)
    assert sent['target_seq'] == 18 and sent['wire'] == request.rstrip()
    assert wire[2122][0] == 51959 and wire[2130][0] == 52028
    # Integer timestamps are truncated to ms. UART command parsing precedes
    # ACK, and D183 is enqueued after K1. Both endpoints use the ESP clock.
    upper = wire[2130][0] - wire[2122][0] + 1
    def ms(n):
        return n * 10 * 1000 / 115200
    assert ms(sum(lengths[:-1])) < upper < ms(sum(lengths))
    print(f'K1 contenders: {ms(sum(lengths[1:5])):.3f} ms at nominal 115200 8N1, '
          f'{ms(sum(lengths[1:4])):.3f} ms without gyro ahead')
    print(f'SET18 admission -> D183/544 < {upper} ms. Minimum without/with K1: '
          f'{ms(sum(lengths[:-1])):.3f}/{ms(sum(lengths)):.3f} ms')


def review(z, tmp, lines):
    web = json.loads(z.read('TMR_TRK183_1798645308570.json'))
    assert hashlib.sha256(z.read('pre.bin')).hexdigest() == (
        '7fc5a0e128244e5afa2942b7deef93b004f814a681d8babadd651c9e1fec61ca')
    for name in ('raw.bin', 'rx.time', 'status.jsonl'):
        z.extract(name, tmp)
    usb, monitor = replay(tmp)
    assert len(usb) == 2347 and monitor.issues == 1 and monitor.problem == 'missing CURRENT_ADC'
    assert (usb[-1]['k1'], usb[-1]['seq']) == ('BOTH_LOW', 1764)
    block = [r for r in usb if r['boot'] == 2 and 539 <= r['seq'] <= 546]
    assert [r['ms'] for r in block] == list(range(54134, 54835, 100))
    assert all(r['k1'] == 'BOTH_HIGH' for r in block)
    assert (block[5]['j7_v'], block[5]['j8_v']) == (12.514259, 12.515259)

    h, wire, errors = History(), {}, []
    for line in z.open('wire.jsonl'):
        page = json.loads(line)
        before = h.errors
        consume(h, page)
        if before != h.errors:
            errors.append(h.problem)
        if page.get('body'):
            boot, _, _, events = decode_page(page['body'])
            if boot == web['boot']:
                for i, stamp, text in events:
                    assert wire.setdefault(i, (stamp, text)) == (stamp, text)
    assert errors == ['#14704 X,rx', '#2132 X,gap']
    assert len(h.rows) == 2375 and h.missing == h.before_start and h.errors == 2
    trial, = h.trials.values()
    assert trial == json.loads(z.read('trial-2618847522-986026409-667663442.json'))
    assert (trial['esp_boot'], trial['stm_boot'], trial['dv1_begin']['control']) == (
        web['boot'], web['stm'], web['control'])
    assert not trial['wifi_gap'] and trial['stm_result'] == monitor.ground_end
    result = monitor.ground_end
    assert (result['gd_on'], result['gd_off'], result['gd_reason'], result['gd_updates']) == (
        54134, 54748, 'cancel', 4)
    assert (result['gd_last_l_count'], result['gd_last_r_count']) == (207, -217)
    assert web['initial']['seconds'] == 5 and ',250,05,AUT,AUT,' in trial['dv1_begin']['wire']
    assert web['result'] == '정지 미확인 · k1_changed' and not web['stopConfirmed']
    assert web['stopInput'] == 'rejected' and web['events'][-2]['data']['phase'] == 'LINK_UNCONFIRMED'

    ws, tx, fb = ([e for e in trial['events'] if e.get('dv1') == key]
                  for key in ('WS_SET', 'SET', 'FEEDBACK'))
    assert [e['decision'] for e in ws] == ['accepted'] * 19 + ['owner']
    assert [e['target_seq'] for e in ws[:-1]] == [e['target_seq'] for e in tx] == list(range(1, 20))
    assert [e['accepted_seq'] for e in fb if e['kind'] == 'A'] == list(range(20))
    assert all(e['targets'] == [500, -500] for e in tx)
    delay = [b['esp_rx_ms'] - a['ws_rx_ms'] for a, b in zip(ws[:-1], tx, strict=True)]
    spacing = [b['esp_rx_ms'] - a['esp_rx_ms'] for a, b in zip(tx, tx[1:])]
    assert (min(delay), median(delay), max(delay), delay[4]) == (1, 2, 4, 2)
    assert (min(spacing), max(spacing)) == (56, 80)
    assert [(i, wire[i][1]) for i in range(2118, 2141)
            if wire[i][1].startswith(('K1,', 'X,'))] == [
                (2118, lines[0].decode().strip()), (2132, 'X,gap'), (2140, lines[3].decode().strip())]
    assert ws[-1]['stream_id'] == 2133
    assert [(v['stream_id'], v['state'], v['applied_seq'], v['end_reason']) for v in fb[-3:]] == [
        (2134, 'APPLIED', 19, 'NONE'), (2135, 'OUTPUT_OFF', 19, 'FAULT'), (2153, 'STOPPED', 19, 'FAULT')]
    for row in (next(r for r in h.rows if r['esp_boot'] == web['boot'] and r['stream_id'] == 2154),
                h.rows[-1]):
        assert not any(row[k] for k in ('left_pwm_permille', 'right_pwm_permille', 'left_cps', 'right_cps'))
    assert (h.rows[-1]['reason'], h.rows[-1]['k1']) == ('ESTOP_ACTIVE', 'BOTH_LOW')
    print(f'USB {len(usb)}, TEL {len(h.rows)}, {len(tx)} SET. Delay ms: {delay}')
    print(f'Output {result["gd_off"] - result["gd_on"]} ms, {web["result"]}, later STOPPED/FAULT')
    timing(web, trial, wire, lines[1])


def main():
    if not __debug__:
        raise SystemExit('Run without -O to enable assertions.')
    with ZipFile(HERE / 'capture.zip') as z, TemporaryDirectory() as folder:
        tmp = Path(folder)
        lines = [s for s in z.read('raw.bin').splitlines(keepends=True)
                 if s.startswith(tuple(f'K1,seq={i},ms={i*100+234},'.encode()
                                       for i in range(543, 547)))]
        assert len(lines) == 4
        review(z, tmp, lines)
        sys.stdout.flush()
        pc_checks(tmp, lines)


if __name__ == '__main__':
    main()
