"""SENSOR-LINK-45 PC-only ESP32/STM32 UART replay. No device or network I/O."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
TESTS = HERE.parent
ROOT = TESTS.parent.parent
sys.path.insert(0,str(TESTS))
from duty_preview_candidate.prepare import stage, CORE
from duty_uart_candidate.check import FLAGS, change
from test_sensor_link_wifi import ESP, prepare_stm, esp_unit, c_function


def esp_source():
    source = ESP.read_text()
    assert '.baud_rate = 115200,' in source
    assert 'huart1.Init.BaudRate = 115200;' in (CORE/'Src/usart.c').read_text()
    assert 's_wifi_uart_next_seq = (uint32_t)(s_stm_startup.ping_seq + 1U);' in source
    esp = esp_unit(source)
    start = esp.index('static int uart_write_bytes(')
    end = esp.index('#define wifi_control_handle_response',start)
    esp = esp[:start]+'''extern int pc_write(int,const char *,int);
#define uart_write_bytes pc_write
''' + esp[end:]
    anchor='static void stm_uart_handle_line(const char *line)'
    esp=change(esp,anchor,'static uint64_t s_wifi_uart_next_seq;\n'+
               c_function(source,'wifi_uart_allocate_seq')+'\n#include "duty_preview.inc"\n'+anchor)
    anchor='    if (wifi_control_handle_response(line)) {'
    esp=change(esp,anchor,'''    if (dp_active() && strncmp(line,"TEL,",4)) {
        dp_reply(line, clock_ms);
        return;
    }
'''+anchor)
    anchor='    if (!stm_parse_tel(line, &parsed)) {'
    esp=change(esp,anchor,anchor+'\n        dp_cancel("invalid_tel");')
    anchor='    parsed.valid = true;'
    esp=change(esp,anchor,anchor+'\n    dp_tel(&parsed, clock_ms);')
    return esp + (HERE/'esp_host.c').read_text()


def build(w):
    core=stage(w/'core',True)
    prepare_stm(w,core=core,expected_bench=0)
    fixture=(TESTS/'sensor_link_host_fixture.c').read_text().split('int main(int argc,')[0]
    assert '#define __HAL_TIM_SET_COMPARE(t,c,v) assert((v) == 0U)' in fixture
    assert 'HAL_TIM_PWM_Start' in fixture and '{ assert(0); return HAL_ERROR; }' in fixture
    assert 'assert(level == GPIO_PIN_RESET);' in fixture
    fixture=change(fixture,'        HAL_UART_TxCpltCallback(u);','        u->busy=1;')
    (w/'stm.c').write_text(fixture+(HERE/'stm_host.c').read_text())
    (w/'esp.c').write_text(esp_source())
    subprocess.run(FLAGS+['-I.', '-I'+str(ESP.parent), '-I'+str(HERE), 'esp.c', 'stm.c',
                          'core/Src/duty_trial.c', '-o', 'pair'],cwd=w,check=True,timeout=20)


def cases():
    for mode,name in enumerate(['UP','DOWN','RESTART']):
        for direction in (1,-1):
            for step in (1,10):
                lo,hi=(1,100) if step==1 else (70,90)
                yield (f'{name}_{direction:+d}_{step}','PASS',mode,direction,lo,hi,step,850,64)
    for name in ('max_seq','tick_wrap','esp_wrap','crlf','ack_149'):
        yield name,'PASS'
    for name in ('no_selection','early','near_wrap','reserved_gap','owner_busy',
                 'invalid_encoder','initial_motion','initial_stale'):
        yield name,'IDLE'
    for plan in [(0,1,1,151,1),(0,1,1,1000,1),(0,1,0,100,1),(0,1,90,70,1),
                 (0,1,1,100,0),(0,1,1,100,7),(0,0,1,100,1),(3,1,1,100,1)]:
        yield ('reject_'+'_'.join(map(str,plan)),'IDLE',*plan)
    yield 'transient_pwm','ABORTED',0,1,70,90,10,892,64
    for name in ('select_lost','select_type','select_seq','select_duplicate','select_delay','legacy_err',
                 'ack_150','duplicate_result',
                 'sample_lost','sample_arm','sample_old','sample_nonzero','sample_invalid','noncanonical',
                 'arm_lost','arm_corrupt','zero_lost','start_lost','keep_lost','keep_replay',
                 'short_start','no_keep','tel_lost','false_pwm','count_error','clock_restart',
                 'invalid_tel','bad_arm','bad_seq','bad_value','repeat_field','wrong_tick',
                 'overflow','result_lost','result_delay','overlong','nul','release','encoder',
                 'ordinary','reset_rx','stop_local','paused'):
        yield name,'ABORTED'
    for name in ('estop','select_tx_stall','result_tx_stall','stop_write','drop_stop','stop_ack_lost','stop_ack_seq',
                 'stop_tel_lost','stop_tel_seq','stop_tel_old'):
        yield name,'UNCONFIRMED'


def main():
    if not __debug__:
        raise SystemExit("Enable assertions")
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--only')
    args=cli.parse_args()
    paths=list(CORE.rglob('*.c'))+list(CORE.rglob('*.h'))+list(ESP.parent.glob('*.c'))
    paths += list(ESP.parent.glob('wifi_control*.h')) + [p for p in HERE.iterdir() if p.suffix in ('.py','.inc','.c')]
    paths += [TESTS/name for name in ('sensor_link_host_fixture.c','test_sensor_link_wifi.py',
              'duty_preview_candidate/prepare.py','duty_uart_candidate/check.py')]
    original={p:sha256(p.read_bytes()).hexdigest() for p in paths}
    with TemporaryDirectory(prefix='tmr45-') as tmp:
        w=Path(tmp)
        build(w)
        failures=[]
        totals={}
        def run(name, expected, mode=0, direction=1, lo=70, hi=90, inc=10, at=850, chunk=64, quiet=False):
            if args.only and name!=args.only: return
            show=bool(args.only) or name=='UP_+1_10' or (name=='offset' and at==892 and chunk==64)
            cmd=[w/'pair',name,mode,direction,lo,hi,inc,at,chunk,expected,int(show)]
            p=subprocess.run(list(map(str,cmd)),cwd=w,capture_output=True,text=True,timeout=4)
            if show or not quiet or p.returncode: print(p.stdout,end='')
            if p.returncode:
                print('FAILED', name, at, chunk, p.stderr.strip())
                failures.append((name,at,chunk))
            else:
                totals[expected]=totals.get(expected,0)+1
        for item in cases(): run(*item)
        if not args.only or args.only in ('offset','poll20'):
            for at in range(800,900):
                for chunk in (7,64):
                    run('offset','PASS',at=at,chunk=chunk,quiet=True)
                run('poll20','PASS',at=at,chunk=64,quiet=True)
            if not args.only:
                print('100 launch offsets x (7 or 64 bytes per ms, or 64 bytes / 20 ms wakeup)')
        print('Expected outcomes confirmed:',totals)
        assert totals and not failures, failures[:10]
    assert all(sha256(p.read_bytes()).hexdigest()==h for p,h in original.items())
    print('Source inputs unchanged. PC only.')
    for p in sorted(paths):
        if p.parent==HERE or p==ESP or p.parent==TESTS or p.name in (
               'uart_mvp_protocol.c','duty_trial.c','main.c','main.h','uart_frame_parser.c',
               'wifi_control_executor.h','wifi_control_state.h'):
            print(original[p],p.relative_to(ROOT))


if __name__=='__main__':
    main()
