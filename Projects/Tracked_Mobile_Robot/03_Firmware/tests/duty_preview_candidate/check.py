"""SENSOR-LINK-44. Native PC only. No serial ports, IP connections or MCU builds."""
import argparse
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
from prepare import CORE, HERE, TESTS, preview_flag, Path, stage, sha256

sys.path.insert(0, str(TESTS))
from duty_uart_candidate import check as old
from test_sensor_link_wifi import ESP, esp_unit, prepare_stm
import test_wasd_sensor_link as wasd

SELECT = b'DUTY_SELECT,seq=9,arm=10\n'
ACK = ('9,type=DUTY_SELECT',)
BOOT = ('idle', 'no_selection', 'selected', 'retry', 'pre_arm_stop',
        'lost', 'mixed', 'estop', 'disarm', 'stop_split')


def compile_pc(w, *args):
    subprocess.run(old.FLAGS+['-I.', *args], cwd=w, check=True, timeout=20)


def build(w, core):
    prepare_stm(w, core=core, expected_bench=0)
    fixture = (TESTS/'sensor_link_host_fixture.c').read_text().split('int main(int argc,')[0]
    assert '#define __HAL_TIM_SET_COMPARE(t,c,v) assert((v) == 0U)' in fixture
    assert 'HAL_TIM_PWM_Start' in fixture and '{ assert(0); return HAL_ERROR; }' in fixture
    assert 'assert(level == GPIO_PIN_RESET);' in fixture
    flag = preview_flag((w/'main.h').read_text())
    probe = '#include "main.h"\n#include "functions.inc"\nvoid startup_probe(void){\n#include "start.inc"\n}\n'
    result = subprocess.run(['gcc','-E','-P','-Werror=undef','-I.', '-x','c','-'], cwd=w,
                            input=probe, text=True, stdout=subprocess.PIPE, check=True, timeout=10)
    startup = result.stdout.split('void startup_probe(void){', 1)[1]
    assert 'motor_output_init(' not in startup and 'motor_output_stop_all();' in startup
    print('PASS preprocessed startup: stop_all, no motor_output_init, no undefined #if flags')
    compile_pc(w, str(old.HERE/'parser_test.c'), 'uart_frame_parser.c', '-o', 'grammar')
    subprocess.run([w/'grammar'], cwd=w, check=True, timeout=5)
    (w/'esp.c').write_text(esp_unit(ESP.read_text()) + """
int ready(void) { return s_stm_startup.state == STM_STARTUP_READY; }
unsigned sent(void) { return writes; }
""")
    for out, name, extra in [('boot', 'boot.c', ['esp.c', '-I'+str(ESP.parent)]),
                             ('sim', 'host.c', [])]:
        (w/'stm.c').write_text(fixture + (HERE/name).read_text())
        compile_pc(w, 'stm.c', 'core/Src/duty_trial.c', *extra, '-o', out)
    h = w/'main.h'
    original = h.read_text()
    for pattern, value, diagnostic in [
        (flag, flag.replace('1U','2U'), 'Invalid duty preview setting'),
        ('#define TMR_SENSOR_LINK_BENCH_ENABLED 0U', '#define TMR_SENSOR_LINK_BENCH_ENABLED 1U',
         'Use a dedicated duty preview build'),
        (flag, '', 'TMR_DUTY_PREVIEW_ENABLED')]:
        h.write_text(old.change(original, pattern, value))
        p = subprocess.run(old.FLAGS+['-fsyntax-only','stm.c'], cwd=w,
                           capture_output=True, text=True, timeout=10)
        assert p.returncode and diagnostic.lower() in p.stderr.lower(), p.stderr
    h.write_text(original)
    print('PASS 3 configuration rejections (invalid, combined, absent)')


def idle(exe, title, events):
    # Rejected before selection. A spare preview must remain available.
    stdin = ''.join(f'{t} B {data.hex()}\n' for t,data in events)
    p = subprocess.run([exe],input=stdin,capture_output=True,text=True,timeout=4)
    assert p.returncode == 0, (title, p.stderr)
    assert p.stdout.startswith('RESULT 0 0 0 DISARMED 0\n'), (title,p.stdout[:300])
    assert 'ACK,seq=' not in p.stdout and 'PREVIEW_BLOCKED' in p.stdout, title
    return title + ' idle, blocked'


def regression(exe):
    simulate = old.simulate
    def adapt(path, title, events, *args, **kw):
        # The old zero CMD executed the motor direction path. Here it is only
        # checked, so the first available proposal moves from step 433 to 430.
        def shift(t):
            return t - 3 if t >= 433 else t
        if title == 'unpermitted':
            return idle(path, title, old.NORMAL)
        select = (b'DUTY_SELECT,seq=3999999999,arm=4000000000\n'
                  if title == 'full_length_seq' else SELECT)
        frames = [(5,select)] + [(shift(t),m) for t,m in events]
        for k in ('at','end'):
            if kw.get(k) is not None:
                kw[k] = shift(kw[k])
        return simulate(path, title, frames, *args, **kw)
    with patch.object(old, 'simulate', adapt):
        old.integration(exe)


def selection(exe):
    for cut in range(1,len(SELECT)):
        old.simulate(exe, f'select split {cut}', [(4,SELECT[:cut]),(7,SELECT[cut:])]+old.NORMAL,
                     70, at=430, ack=ACK)
    print('PASS',len(SELECT)-1,'SELECT two-part splits')
    for name, bad in [('wrap',b'DUTY_SELECT,seq=4294967295,arm=0\n'),
                      ('near_wrap',b'DUTY_SELECT,seq=4294967292,arm=4294967293\n'),
                      ('wrong_arm',SELECT.replace(b'arm=10',b'arm=11')),
                      ('extra',SELECT[:-1]+b',cap=1000\n'),
                      ('noncanonical',SELECT.replace(b'seq=9',b'seq=09')),
                      ('partial',b'DUTY_SELECT,seq=9\n')]:
        print(idle(exe,name,[(5,bad)]+old.NORMAL))
    for title, events, end in [
        ('selection_timeout',[],305),
        ('late_arm',[(305,old.ARM)],305),
        ('select_twice',[(7,SELECT)],7),
        ('cancel_before_arm',[(8,b'\x18')],8),
        ('stop_before_arm',[(7,old.STOP)],7),
        ('change_before_arm',[(7,b'ARM,seq=11\n')],7),
        ('ordinary_before_zero',[(10,old.ARM),(20,old.ZERO.replace(b'vx_mmps=0',b'vx_mmps=1'))],20),
        ('change_timeout',[(10,old.ARM),(20,old.ZERO.replace(b'300',b'299'))],20),
        ('reset_during_trial', old.NORMAL+[(150,b'ESTOP_RESET,seq=14\n')],150),
        ('select_during_trial',old.NORMAL+[(150,SELECT)],150)]:
        print(old.simulate(exe,title,[(5,SELECT)]+events,end=end,ack=ACK))
    # One permille per step, 0 reserved for rest. Only the first level is observed.
    for mode, first in [('UP',1), ('RESTART',1), ('DOWN',100)]:
        for direction, sign in [('F',1), ('R',-1)]:
            plan = old.START.replace(b'70,hi=90,step=10',b'1,hi=100,step=1')
            plan = plan.replace(b'UP',mode.encode()).replace(b'dir=F',b'dir='+direction.encode())
            print(old.simulate(exe,'step_1_'+mode+'_'+direction,[(5,SELECT)]+old.BASE+
                               [(30,plan)]+old.TICKS,sign*first,at=430,ack=ACK))
    for level in (1, 150):
        plan = old.START.replace(b'70,hi=90,step=10',f'{level},hi={level},step=1'.encode())
        print(old.simulate(exe,'limit_'+str(level),[(5,SELECT)]+old.BASE+[(30,plan)]+old.TICKS,
                           level,at=430,ack=ACK))
    print(old.simulate(exe,'limit_151',[(5,SELECT)]+old.BASE+
                       [(30,old.START.replace(b'90,step=10',b'151,step=1'))],
                       end=30,ack=ACK,deny=('12,type=DUTY_START',)))


def main():
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--saved', action='store_true')
    cli.add_argument('--node', default='node')
    args = cli.parse_args()
    files = [f for f in CORE.rglob('*') if f.is_file()] + [ESP]
    original = {p:sha256(p.read_bytes()).hexdigest() for p in files}
    with TemporaryDirectory(prefix='tmr-preview-') as tmp:
        w = Path(tmp)
        core = stage(w/'core', args.saved)
        build(w,core)
        for case in BOOT:
            p = subprocess.run([w/'boot',case],cwd=w,capture_output=True,text=True,timeout=5)
            assert not p.returncode, (case,p.stderr)
            print(p.stdout.strip())
        regression(w/'sim')
        selection(w/'sim')
        # Exercise both legacy WASD variants with preview disabled only in the copy.
        h = core/'Inc/main.h'
        flag = preview_flag(h.read_text())
        h.write_text(old.change(h.read_text(), flag, flag.replace('1U','0U')))
        work = w/'legacy'
        work.mkdir()
        with patch.object(wasd, 'CORE', core):
            wasd.build(work,0)
        prefix = wasd.stm_fixture().split('/* Native PC fixture.')[0]
        (work/'normal.c').write_text(prefix + (HERE/'normal.c').read_text())
        compile_pc(work, 'normal.c', '-o', 'normal')
        subprocess.run([work/'normal'], cwd=work, check=True, timeout=5)
        legacy = subprocess.run([args.node, TESTS/'wasd_sensor_browser.js', wasd.ESP/'wifi_link_main.c',
                        work/'drive',work/'locked', '--curves'], cwd=work, check=True, timeout=45,
                        stdout=subprocess.PIPE, text=True)
        report = json.loads(legacy.stdout)
        assert report['passed'] == len(report['results']) == 144
        print('PASS 88 WASD + 56 curve cases with preview off', report['node'])
    assert all(sha256(p.read_bytes()).hexdigest()==d for p,d in original.items())
    print('PASS', 'saved source' if args.saved else 'temporary candidate',
          'STM32 Core and ESP32 source unchanged')


if __name__ == '__main__':
    main()
