"""Offline UART checks. No device, network, ARM cross-compiler or production edits."""
from hashlib import sha256
from pathlib import Path
import argparse
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
TESTS = HERE.parent
ROOT = TESTS.parent.parent
ESP_TX = TESTS.parent/'esp32_wifi_link/main/wifi_control_executor.h'
sys.path.insert(0, str(TESTS))
from test_sensor_link_wifi import CORE, MODULES, prepare_stm

START = b'DUTY_START,seq=12,arm=10,mode=UP,dir=F,lo=70,hi=90,step=10\n'
ZERO = b'CMD,seq=11,vx_mmps=0,w_mradps=0,timeout_ms=300\n'
ARM = b'ARM,seq=10\n'
STOP = b'DISARM,seq=41\n'
BASE = [(10, ARM), (20, ZERO)]
FLAGS = ['gcc', '-std=c11', '-O1', '-Wall', '-Werror', '-fsanitize=undefined',
         '-fno-sanitize-recover=all']


def keep(n):
    return f'DUTY_KEEP,seq={n},arm=10\n'.encode('ascii')


TICKS = [(100 + 80*i, keep(13+i)) for i in range(5)]
READY = BASE + [(30, START)]
NORMAL = READY + TICKS


def change(s, anchor, replacement):
    assert s.count(anchor) == 1, anchor
    return s.replace(anchor, replacement)


def build(w, saved):
    prepare_stm(w, core=CORE, expected_bench=0)
    for p in [CORE/'Inc/duty_trial.h', CORE/'Src/duty_trial.c', HERE/'pc_session.inc']:
        (w/p.name).write_bytes(p.read_bytes())
    parser = w/'uart_frame_parser.c'
    if saved:
        (w/'duty_uart.h').write_bytes((CORE/'Inc/duty_uart.h').read_bytes())
        assert parser.read_text().count('bool duty_uart_parse(') == 1
    else:
        assert 'duty_uart_parse(' not in parser.read_text(), 'Use --saved'
        (w/'duty_uart.h').write_bytes((HERE/'duty_uart.h').read_bytes())
        parser.write_text(parser.read_text() + '\n' + (HERE/'parse_duty.inc').read_text())
    # Check the parser as its own translation unit, too.
    subprocess.run(FLAGS + ['-I.', str(HERE/'parser_test.c'), parser.name, '-o', 'grammar'],
                   cwd=w, check=True, timeout=15)
    subprocess.run([w/'grammar'], cwd=w, check=True, timeout=5)

    proto = w/'uart_mvp_protocol.c'
    src = proto.read_text()
    mark = 'static void handle_line(const char *line, size_t line_len){'
    src = change(src, mark, '#include "pc_session.inc"\n' + mark)
    mark = '    parse_result = uart_frame_parse(line, line_len, &frame);'
    src = change(src, mark, mark + '\n    if (pc_intercept(line, line_len, parse_result, &frame)) return;')
    # ESP sends CAN LF before DISARM. Do not let a split after LF expose a
    # one-poll proposal. Leave the saved line discard and DISARM ACK intact.
    mark = '        if(byte == 0x18u){'
    src = change(src, mark, mark + '\n            if (pc_phase != WAIT_ARM && pc_phase != CLOSED) pc_end();')
    mark = '    if((HAL_GetTick() - s_last_tel_ms) >= TEL_PERIOD_MS){'
    proto.write_text(change(src, mark, '    pc_poll();\n' + mark))

    fixture = (TESTS/'sensor_link_host_fixture.c').read_text().split('int main(int argc,')[0]
    fixture = change(fixture, '{ assert(0); return HAL_ERROR; }',
                     '{ assert(t->Instance==TIM4 && (ch==1 || ch==2)); return HAL_OK; }')
    # The regular zero command changes right direction. No nonzero PWM write is allowed.
    assert '#define __HAL_TIM_SET_COMPARE(t,c,v) assert((v) == 0U)' in fixture
    fixture = change(fixture, 'assert(level == GPIO_PIN_RESET);',
                     '''assert(level == GPIO_PIN_RESET || (port == MOTOR_RIGHT_DIR_GPIO_Port &&
                     pin == MOTOR_RIGHT_DIR_Pin && level == GPIO_PIN_SET));''')
    fixture = change(fixture, 'assert(!running); ms += delay;',
                     'assert(!running || delay == 1U); ms += delay;')
    (w/'stm.c').write_text(fixture + (HERE/'host.c').read_text())
    subprocess.run(FLAGS + ['stm.c', 'duty_trial.c', '-o', 'sim'], cwd=w, check=True, timeout=15)


def simulate(exe, title, events, expected=0, *, at=None, end=None, fault=False,
             timeout=False, ack=(), deny=()):
    stdin = ''.join(f'{t} B {msg.hex()}\n' if isinstance(msg, bytes) else f'{t} {msg} -\n'
                    for t, msg in sorted(events, key=lambda x:x[0]))
    result = subprocess.run([exe], input=stdin, capture_output=True, text=True, timeout=4)
    assert result.returncode == 0, (title, result.stderr, events)
    line = result.stdout.splitlines()[0]
    _, proposal, first, closed, state, expired = line.split()
    assert int(proposal) == expected, (title, line, result.stdout[:600])
    assert state == ('FAULT' if fault else 'DISARMED'), (title, line)
    assert int(expired) == timeout, (title, line)
    assert 0 < int(closed) < 580, (title, line)
    if end is not None:
        assert int(closed) == end, (title, line)
    if expected:
        assert int(first) == int(closed) >= 430, (title, line)
        if at is not None:
            assert int(first) == at, (title, line)
    else:
        assert not int(first)
    for wanted in ack:
        assert result.stdout.count('ACK,seq=' + wanted + ',') == 1, (title, wanted, result.stdout[:800])
    for banned in deny:
        assert 'ACK,seq=' + banned + ',' not in result.stdout, (title, banned)
    return f'{title:23} proposed={int(proposal):4} closed_step={closed:>3} {state}'


def integration(exe):
    passes = []
    def test(*args, **kwargs):
        passes.append(simulate(exe, *args, **kwargs))

    trial_ack = ('12,type=DUTY_START',)
    all_ack = trial_ack + tuple(f'{i},type=DUTY_KEEP' for i in range(13,18))
    stop_ack = ('41,type=DISARM',)
    for mode in ('UP', 'DOWN', 'RESTART'):
        for d in ('F', 'R'):
            frame = START.replace(b'UP',mode.encode()).replace(b'dir=F',b'dir='+d.encode())
            value = (90 if mode=='DOWN' else 70) * (1 if d=='F' else -1)
            test(mode+'_'+d, BASE+[(30,frame)]+TICKS, value, at=433, ack=all_ack)
    test('CRLF', [(t,b[:-1]+b'\r\n') for t,b in NORMAL],70,at=433,ack=all_ack)
    test('full_length_seq', [(10,b'ARM,seq=4000000000\n'),
                             (20,ZERO.replace(b'11',b'4000000001')),
                             (30,START.replace(b'12',b'4000000002').replace(b'arm=10',b'arm=4000000000'))]
         + [(t,f'DUTY_KEEP,seq={4000000003+i},arm=4000000000\n'.encode()) for i,(t,_) in enumerate(TICKS)],
         70,ack=('4000000002,type=DUTY_START',))
    for name,a,b in [('arm_mismatch',b'arm=10',b'arm=9'),('seq_gap',b'seq=12',b'seq=13'),
                     ('local_cap',b'hi=90',b'hi=160'),('full_range',b'hi=90',b'hi=1000'),
                     ('bad_mode',b'UP',b'up'),('embedded_nul',b',dir',b'\0,dir'),
                     ('override',b'\n',b',cap=1000\n')]:
        test(name, BASE+[(30,START.replace(a,b))],deny=trial_ack)
    test('start_before_arm',[(10,START)],deny=trial_ack)
    test('missing_zero',[(10,ARM),(30,START)],deny=trial_ack)
    test('zero_wrong_seq',[(10,ARM),(20,ZERO.replace(b'11',b'12')),(30,START)],deny=trial_ack)
    test('unpermitted',[(1,'X')]+NORMAL,deny=trial_ack)
    test('near_seq_wrap',[(10,b'ARM,seq=4294967294\n')],end=10)
    test('keep_before_start',BASE+[(30,keep(12))],end=30)
    test('no_keep', READY, timeout=True,end=330)
    test('ping_no_refresh',READY+[(245,b'PING,seq=13\n')],timeout=True,end=330)
    test('deadline_300',READY+[(330,keep(13))],timeout=True,end=330,deny=('13,type=DUTY_KEEP',))
    test('deadline_299',READY+[(329,keep(13))],70,at=433,ack=('13,type=DUTY_KEEP',))
    test('split_late',READY+[(328,keep(13)[:-1]),(331,b'\n')],end=330,timeout=True,
         deny=('13,type=DUTY_KEEP',))
    for name,msg in [
        ('duplicate_keep',keep(13)), ('skipped_keep',keep(15)),
        ('other_arm',keep(14).replace(b'arm=10',b'arm=11')),
        ('plan_in_keep',keep(14)[:-1]+b',hi=100\n'),
        ('duplicate_start',START), ('rearm',ARM), ('zero_during',ZERO),
        ('ordinary_forward',ZERO.replace(b'vx_mmps=0',b'vx_mmps=100')),
        ('ordinary_turn',ZERO.replace(b'w_mradps=0',b'w_mradps=500')),
        ('distance',b'CMD,seq=14,vx_mmps=100,w_mradps=0,timeout_ms=300,distance_mm=50\n'),
        ('mixed_batch',STOP+ARM+ZERO), ('disarm',STOP), ('malformed',b'DUTY_KE\n'),
        ('line_overflow',b'K'*140+b'\n'), ('ring_overflow',b'K'*270+b'\n'),
        ('rx_error','R'),('tx_error','T'),('poll_gap','G'),('movement','M'),
        ('permission_lost','X'),('estop','E')]:
        test(name, NORMAL+[(140,msg)],fault=msg=='E',ack=trial_ack,deny=('14,type=DUTY_KEEP',))
    test('last_estop',NORMAL+[(433,'E')],fault=True,end=433)
    test('last_stop',NORMAL+[(433,STOP)],end=433,ack=stop_ack)
    test('queued_stop',NORMAL+[(433,b'\n'*64+STOP)],end=434,ack=stop_ack)
    test('cancel_then_stop',NORMAL+[(433,b'DUTY_\x18\n'+STOP)],end=433,ack=stop_ack)
    test('cancel_lf_then_stop',NORMAL+[(433,b'\x18\n'),(436,STOP)],end=433,ack=stop_ack)
    test('cancel_only',NORMAL+[(433,b'\x18\n')],end=433,deny=stop_ack)
    test('cancel_partial',NORMAL+[(433,b'DUTY_\x18\n'),(436,STOP)],end=433,ack=stop_ack)
    test('cancel_before_start',BASE+[(29,b'\x18\n'),(30,START)],end=29,deny=trial_ack)
    # Last committed poll at 432, proposed transition deferred at 433.
    # Poll age 20 at 452 is valid. Age 21 at 453 must never yield a KEEP ACK.
    test('truncated_forever',NORMAL+[(433,b'DUTY_')],end=453)
    test('poll_age_20',NORMAL+[(433,b'DUTY_'),(452,keep(18)[5:])],70,
         at=452,ack=('18,type=DUTY_KEEP',))
    test('poll_age_21',NORMAL+[(433,b'DUTY_'),(453,keep(18)[5:])],
         end=453,deny=('18,type=DUTY_KEEP',))
    test('gap_with_keep',NORMAL+[(140,'G'),(140,keep(14))],
         end=140,deny=('14,type=DUTY_KEEP',))
    test('partial_then_estop',NORMAL+[(433,b'DUTY_'),(435,'E')],fault=True,end=435)
    test('partial_then_motion',NORMAL+[(433,b'DUTY_'),(435,'M'),(441,b'KEEP,seq=18,arm=10\n')])
    print('\n'.join(passes))
    print(f'PASS {len(passes)} session cases. All timer compare writes = 0.')
    for name, frame, before, after, when, value, acks in [
            ('START', START, BASE, TICKS, 30, 70, all_ack),
            ('KEEP', keep(18), NORMAL, [], 433, 70, all_ack+('18,type=DUTY_KEEP',)),
            ('DISARM', STOP, NORMAL, [], 433, 0, stop_ack),
            ('CAN+LF+DISARM', b'\x18\n'+STOP, NORMAL, [], 433, 0, stop_ack)]:
        for cut in range(1,len(frame)):
            parts = [(when,frame[:cut]),(when+3,frame[cut:])]
            simulate(exe, f'{name} split {cut}', before+parts+after,value,ack=acks,
                     at=436 if name=='KEEP' else None,
                     end={'START':None,'CAN+LF+DISARM':433}.get(name,436))
        print(f'PASS {name}: {len(frame)-1} two-part splits (3 ms).')


def main():
    if not __debug__:
        raise SystemExit('enable assertions')
    parser = argparse.ArgumentParser()
    parser.add_argument('--saved', action='store_true')
    saved = parser.parse_args().saved
    inputs = [CORE/sub/(name+ext) for name in (*MODULES,'main','duty_trial')
              for sub,ext in [('Inc','.h'),('Src','.c')]]
    inputs += [TESTS/'sensor_link_host_fixture.c', TESTS/'test_sensor_link_bench.py',
               TESTS/'test_sensor_link_wifi.py', HERE/'check.py', HERE/'pc_session.inc',
               HERE/'host.c', HERE/'parser_test.c']
    inputs += [CORE/'Inc/duty_uart.h'] if saved else [HERE/'duty_uart.h', HERE/'parse_duty.inc']
    inputs.append(ESP_TX)
    original = {p:p.read_bytes() for p in inputs}
    esp = ESP_TX.read_text()
    assert r'#define WIFI_CONTROL_UART_CANCEL "\x18\n"' in esp
    capacity = int(re.search(r'#define WIFI_CONTROL_UART_FRAME_SIZE (\d+)U', esp)[1])
    largest = (b'DUTY_START,seq=4294967295,arm=4294967293,mode=RESTART,dir=R,'
               b'lo=1000,hi=1000,step=1000\r\n')
    assert len(largest) + 1 <= capacity and len(largest) - 2 <= 127
    print(f'Longest syntax incl. CRLF + NUL: {len(largest)+1}/{capacity} bytes',flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        w = Path(tmp)
        build(w,saved)
        integration(w/'sim')
    assert all(p.read_bytes()==data for p,data in original.items())
    print('Source unchanged. Parser:', 'saved' if saved else 'candidate')
    for path, data in original.items():
        print(sha256(data).hexdigest(),path.relative_to(ROOT))


if __name__=='__main__':
    main()
