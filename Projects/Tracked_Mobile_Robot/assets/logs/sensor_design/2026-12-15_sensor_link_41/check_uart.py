"""SENSOR-LINK-41: native STM main loop, no physical I/O. Temporary changes only."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import subprocess
import sys

HERE = Path(__file__).resolve().parent
TMR = HERE.parents[3]
TESTS = TMR/'03_Firmware/tests'
sys.path.insert(0,str(TESTS))
from test_sensor_link_wifi import prepare_stm, CORE, MODULES

CASES = """normal_up normal_down normal_restart normal_reverse_up normal_reverse_down
normal_reverse_restart over_cap prior_arm estop disarm forward yaw distance wrong_timeout
duplicate rearm mixed moving bad_frame tx_fault rx_error gap lost ping_only
last_disarm last_estop partial queued late_zero stale_zero""".split()


def replace(source,before,after):
    assert source.count(before)==1, before
    return source.replace(before,after)


def check():
    if not __debug__:
        raise SystemExit('Enable Python assertions')
    inputs = [CORE/sub/(name+ext) for name in (*MODULES,'main','duty_trial')
              for sub,ext in [('Inc','.h'),('Src','.c')]]
    inputs += [TESTS/'sensor_link_host_fixture.c',TESTS/'test_sensor_link_wifi.py',
               TESTS/'test_sensor_link_bench.py',HERE/'host.c',HERE/'uart_preview.inc',
               Path(__file__).resolve()]
    original = {p:p.read_bytes() for p in inputs}
    with TemporaryDirectory() as temp:
        w = Path(temp)
        prepare_stm(w,expected_bench=0)
        for p in [CORE/'Inc/duty_trial.h',CORE/'Src/duty_trial.c',HERE/'uart_preview.inc']:
            (w/p.name).write_bytes(original[p])
        p = w/'uart_mvp_protocol.c'
        src = p.read_text()
        line = 'static void handle_cmd(const uart_frame_t *frame){'
        src = replace(src,line,'#include "uart_preview.inc"\n'+line)
        line = '    s_last_accepted_cmd_ms = s_last_cmd_ms;'
        src = replace(src,line,line+'\n    preview_zero = !s_vx_mmps && !s_w_mradps'
                                  ' && s_cmd_timeout_ms == 300U;\n    preview_zero_seq = frame->seq;')
        line = '            s_encoder_arm_seq = frame.seq;'
        src = replace(src,line,line+'\n            preview_zero = false;')
        line = '    parse_result = uart_frame_parse(line, line_len, &frame);'
        src = replace(src,line,line+"""
    if (preview_reject(parse_result, &frame)) {
        send_err(frame.seq, uart_frame_type_name(frame.type), "PREVIEW_BLOCKED");
        return;
    }""")
        line = '    if((HAL_GetTick() - s_last_tel_ms) >= TEL_PERIOD_MS){'
        src = replace(src,line,'    preview_poll();\n'+line)
        p.write_text(src)
        fixture = (TESTS/'sensor_link_host_fixture.c').read_text().split('int main(int argc,')[0]
        fixture = replace(fixture,'{ assert(0); return HAL_ERROR; }',
                          '{ assert(t->Instance==TIM4 && (ch==1 || ch==2)); return HAL_OK; }')
        assert '#define __HAL_TIM_SET_COMPARE(t,c,v) assert((v) == 0U)' in fixture
        # Zero CMD selects the forward polarity for both motors. The right DIR
        # is high even at zero. Keep every timer compare strictly zero.
        fixture = replace(fixture,'assert(level == GPIO_PIN_RESET);',
                          '''assert(level == GPIO_PIN_RESET ||
                            (port == MOTOR_RIGHT_DIR_GPIO_Port && pin == MOTOR_RIGHT_DIR_Pin &&
                             level == GPIO_PIN_SET));''')
        fixture = replace(fixture,'assert(!running); ms += delay;',
                          'assert(!running || delay == 1U); ms += delay;')
        (w/'stm.c').write_text(fixture+(HERE/'host.c').read_text())
        subprocess.run(['gcc','-std=c11','-O1','-Wall','-Werror','-fsanitize=undefined',
                        '-fno-sanitize-recover=all','stm.c','duty_trial.c','-o','sim'],
                       cwd=w,check=True,timeout=15)
        for name in CASES:
            run = subprocess.run([w/'sim',name],cwd=w,capture_output=True,text=True,timeout=5)
            assert run.returncode==0, (name,run.stderr)
            print(run.stdout.strip())
    assert all(p.read_bytes()==data for p,data in original.items())
    print(f'PASS {len(CASES)} native simulation cases, STM source unchanged.')
    for p,data in original.items():
        print(sha256(data).hexdigest(),p.relative_to(TMR))


if __name__=='__main__':
    check()
