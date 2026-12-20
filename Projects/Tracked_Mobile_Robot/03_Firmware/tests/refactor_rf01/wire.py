"""RF-1 UART, ownership and stop checks. Observe the virtual wire before fault injection."""
from hashlib import sha256
import json
import subprocess
import sys
from unittest.mock import patch

from versions import FW, HERE

sys.path.insert(0, str(HERE.parent/'ground_pi_133'))
import check133 as ground

CASES = {
    'match400': ('PASS', ''),
    'release': ('ABORTED', 'released'),
    'no_keep': ('ABORTED', 'ack_timeout'),
    'paused': ('ABORTED', 'hold_timeout'),
    'repeat_q': ('ABORTED', 'owner_closed'),
    'stale_selection': ('ABORTED', 'owner_closed'),
    'estop_run': ('UNCONFIRMED', 'stm_rejected'),
    'stop_ack_lost': ('UNCONFIRMED', 'stop_timeout'),
    'stop_tel_lost': ('UNCONFIRMED', 'stop_timeout'),
}

TRACE = r"""
static void rf_trace(const char *way, const char *buf, unsigned len)
{
    printf("RAW %s ", way);
    for (unsigned i=0;i<len;++i) printf("%02x", (unsigned char)buf[i]);
    putchar('\n');
}
"""


def build(work):
    instrument = ground.instrument

    def observe(tmp):
        instrument(tmp)
        # Only the temporary PC adapter is instrumented. Capture the cancel prefix,
        # line ending and all fields before the adapter trims/corrupts any data.
        path = tmp/'lanes69.inc'
        text = path.read_text()
        for anchor, addition in [
            ('    const bool stop = !strncmp(bytes,', '    rf_trace("TX",bytes,n);'),
            ('    assert(*uart && strlen(uart)<512);', '    rf_trace("RX",uart,strlen(uart));')
        ]:
            assert text.count(anchor) == 1
            text = text.replace(anchor, addition+'\n'+anchor)
        path.write_text(TRACE+text)
        # Keep the synthetic tracks matched through normal completion. Otherwise
        # their default unequal speeds trip the skew guard before the lost ACK.
        stm = tmp/'stm.c'
        marker = 'if (CASE("match400")) l=r=age*4U/10U;'
        original = stm.read_text()
        assert original.count(marker) == 1
        stm.write_text(original.replace(marker,
            'if (CASE("match400") || CASE("stop_ack_lost") || CASE("stop_tel_lost")) l=r=age*4U/10U;'))

    with patch.object(ground, 'instrument', observe):
        ground.build(work)
    inc = FW/'stm32_uart_mvp/Core'
    subprocess.run(['cc','-std=c11','-Wall','-Werror','-I',inc/'Inc',HERE/'parser.c',
                    inc/'Src/uart_frame_parser.c','-o',work/'parser'], check=True)
    subprocess.run([work/'parser'], check=True)
    subprocess.run(['cc','-std=c11','-ffunction-sections','-fdata-sections','-Wl,--gc-sections',
                    '-I',work,'-I',FW/'esp32_wifi_link/main',HERE/'esp_guard.c','-o',work/'guard'], check=True)
    subprocess.run([work/'guard'], check=True)
    # Check the state at ACK creation. A late zero observed on the wire alone
    # cannot tell whether the firmware had already queued the ACK too soon.
    proto = work/'uart_mvp_protocol.c'
    src = proto.read_text()
    signature = 'static void send_ack(uint32_t seq, const char *type){'
    assert src.count(signature) == 1
    probe = """
    if (!strcmp(type, "DISARM")) {
        assert(s_state == ROBOT_DISARMED && s_reason == ROBOT_REASON_DISARM);
        assert(!s_vx_mmps && !s_w_mradps && s_last_seq == seq);
        assert(!motor_output_get_applied().left_signed_permille);
        assert(!motor_output_get_applied().right_signed_permille);
    }
    """
    proto.write_text(src.replace(signature, signature + probe))
    subprocess.run(['cc','-std=c11','-ffunction-sections','-fdata-sections','-Wl,--gc-sections',
                    '-I',work,'-I',inc/'Src','-I',inc/'Inc',HERE/'stm_guard.c',
                    inc/'Src/speed_controller.c',inc/'Src/duty_trial.c','-o',work/'stm_guard'], check=True)
    subprocess.run([work/'stm_guard'], check=True)


def scenario(work, name, chunk=64):
    phase, reason = CASES[name]
    case = ground.test.Case(name, 500, phase=phase, chunk=chunk)
    client = ground.Ground(case, ground.test.MODE, 400, 5, 2100)
    lines = client.run(work)
    state = client.states[-1][1]
    assert (state['phase'], state['reason']) == (phase, reason), (name, state['phase'],state['reason'])
    observer = json.loads(next(s[9:] for s in lines if s.startswith('OBSERVER ')))
    assert observer['session'] != observer['owner'] and observer['ticket'] == 0
    events = []
    for s in lines:
        if s.startswith('RAW '):
            _, direction, data = s.split()
            frame = bytes.fromhex(data)
            if frame.startswith(b'IMU_GYRO,'):
                assert frame.endswith(b'\r\n')
            else:
                assert frame.endswith(b'\n') and b'\r' not in frame, frame
            events.append((direction, frame))
        if s.startswith('OUTPUT '):
            events.append(('PWM', s.split(' ',2)[2].encode()))
    outputs = [(i,v) for i,(k,v) in enumerate(events) if k=='PWM']
    stops = [i for i,(k,v) in enumerate(events) if k=='TX' and v.startswith(b'\x18\nDISARM,seq=')]
    assert len(stops) == 2, (name, stops)
    startup, stop = stops
    assert startup < next(i for i,(k,v) in enumerate(events) if k=="TX" and b"DUTY_GROUND," in v) < stop
    assert not any(k=='TX' for k,_ in events[stop+1:])
    if outputs:
        assert outputs[0][1] == b'90 90' and outputs[-1][1] == b'0 0'
        assert all(0 < int(pm) <= 100 for _,v in outputs[:-1] for pm in v.split())
        ack = next(i for i,(k,v) in enumerate(events) if i > stop and k=='RX' and b'type=DISARM,' in v)
        assert outputs[-1][0] < ack, (name, 'ACK before zero')
        if name == 'release':
            assert stop < outputs[-1][0]
    if name == 'match400':
        assert state['updates'] == 47 and state['index'] == 2
        assert sum(b',DRIVE,' in v for k,v in events if k=='RX') == 47
        assert events[stop][1] == b'\x18\nDISARM,seq=4167\n'
    # Direction and record framing are covered too. No wall clock in this trace.
    return [len(events), sha256(b''.join(k.encode()+b' '+v.hex().encode()+b'\n'
                                         for k,v in events)).hexdigest()]


def check(work):
    build(work)
    expected = json.loads((HERE/'golden/uart.json').read_text())
    assert set(expected) == set(CASES)
    for name in CASES:
        actual = scenario(work, name)
        assert actual == expected[name], (name, actual, expected[name])
    print('LOCAL PASS STM parser, ESP stop/owner boundaries, raw UART + PWM traces', len(CASES))
