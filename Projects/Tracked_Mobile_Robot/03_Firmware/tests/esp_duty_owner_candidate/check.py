"""SENSOR-LINK-46. Native C/UBSan. No radio, sockets, USB, board or motor."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from prepare import HERE, TESTS, ESP, MODE, pair, build, change

TX = (850, 857, 861, 923, 1043, 1163)
ROOT = TESTS.parent.parent


def regression(w, control, flags, modules):
    # Exercise the same admission/close/ticket hooks compiled out.
    extra = (TESTS/'wifi_nonzero_main_host_fixture.c').read_text()
    (w/'normal.c').write_text(change(control,'int main(', 'int baseline_main(')+'\n'+extra)
    names = re.findall(r'^    RUN\(([a-z_]+)\)', (TESTS/'wifi_w5_host_fixture.c').read_text(), re.M)
    names += re.findall(r'\{\s*"([a-z_]+)"\s*,', (TESTS/'wifi_control_main_host_fixture.c').read_text())
    names += re.findall(r'\{\s*"(nz_[a-z_]+)"\s*,',extra)
    assert len(set(names)) == len(names) and len(names) > 27
    for zero in (0,1):
        config = w/f'zero{zero}'
        config.mkdir()
        for p in ESP.parent.glob('wifi_control_*.[ch]'):
            text = p.read_text()
            if zero and p.name=='wifi_control_contract.h':
                text = change(text, '#define WIFI_CONTROL_ZERO_ONLY 0U', '#define WIFI_CONTROL_ZERO_ONLY 1U')
            (config/p.name).write_text(text)
        subprocess.run(pair.FLAGS + ['-D'+MODE+'=0', '-I'+str(config), 'normal.c',
                       *(config/p.name for p in modules), '-o','normal'], cwd=w, check=True, timeout=20)
        for name in names:
            p = subprocess.run([w/'normal', name], cwd=w, capture_output=True, text=True, timeout=4)
            assert not p.returncode, (name,p.stderr,p.stdout)
        print(f'Preview OFF, ZERO_ONLY={zero}: W5 21 + control {len(names)-27} + nonzero 6 = {len(names)} PASS')
    for mode in range(1,4):
        bad = change(control, '#define WIFI_UART_PARTIAL_TEST_MODE 0U',
                     '#define WIFI_UART_PARTIAL_TEST_MODE '+str(mode)+'U')
        (w/'bad.c').write_text(bad)
        p = subprocess.run(flags+['-D'+MODE+'=1','-E','bad.c'], cwd=w,
                           capture_output=True, text=True, timeout=5)
        assert p.returncode and 'cannot share UART1' in p.stderr
    print('Preview ON: simultaneous diagnostic modes 1, 2, 3 refused by preprocessor')


def trials(w):
    total = Counter()

    def run(name, expected, mode=0, direction=1, chunk=64, trace=False, quiet=False):
        args = [w/'pair',name,mode,direction,70,90,10,850,chunk,expected,int(trace)]
        p = subprocess.run(list(map(str,args)), cwd=w, capture_output=True, text=True, timeout=5)
        assert not p.returncode, (name,expected,p.stdout,p.stderr)
        report = p.stdout.splitlines()[-1]
        assert 'PWM=0/0' in report and expected in report
        if not quiet:
            print(p.stdout.rstrip())
        total[expected] += 1
        return report

    for mode in range(3):
        for sign in (1,-1):
            run(('UP','DOWN','RESTART')[mode]+('F' if sign==1 else 'R'),
                'PASS',mode,sign,trace=mode==0 and sign==1)
    for name in ('early_close','limit','queue49','poll20'):
        run(name,'PASS')
    for name in ('no_selection','queue50'):
        run(name,'IDLE')
    for name in ('expired','silent','bad_frame_990','send_fail_990','gap_941','gap_999','gap_1181'):
        run(name,'ABORTED')
    for name in ('rx_error','stop_ack_lost','stop_tel_lost','stop_write','drop_stop',
                 'close_ack_950','lost_tel_951'):
        run(name,'UNCONFIRMED')
    for i,at in enumerate(TX):
        for committed in (False,True):
            name = ('during_' if committed else 'before_')+str(at)
            line = run(name,'ABORTED')
            assert f'writes={i+1+int(committed)} ' in line
    for action in ('close','lost','release','manual','other'):
        group = Counter()
        digest = sha256()
        for at in range(850,1424):
            if action=='other':
                outcome='PASS'
            elif at==850 and action!='manual':
                outcome='IDLE'
            else:
                outcome='ABORTED'
            line = run(f'{action}_{at}',outcome,quiet=True)
            group[outcome] += 1
            digest.update((line+'\n').encode())
            if action!='other':
                assert f'loss={at:<4d} ' in line
                stop = 0 if outcome=='IDLE' else min(at,1335)
                assert f'stop={stop:<4d} ' in line
                expected_writes = sum(t<at for t in TX) + int(stop!=0)
                assert f'writes={expected_writes} ' in line
            if at in (850,924,1336,1423):
                print(line)
        print(f'{action} at 850..1423 ms: {dict(group)} sha256={digest.hexdigest()}')
    print(f'Preview ON: {sum(total.values())} outcomes as expected: {dict(total)}')
    print('Each preview run: 35 probes of ARM, CMD, PING, ticket, diagnostic HTTP. Legacy writes=0.')


def main():
    if not __debug__:
        raise SystemExit('Enable assertions')
    paths = [ESP, *ESP.parent.glob('wifi_control_*.[ch]'), *pair.CORE.rglob('*.[ch]')]
    for folder in (HERE,pair.HERE):
        paths += [p for p in folder.iterdir() if p.suffix in ('.c','.inc','.py')]
    paths += [TESTS/name for name in ('test_wifi_control_main.py','wifi_control_main_host_fixture.c',
              'wifi_w5_host_fixture.c','wifi_nonzero_main_host_fixture.c',
              'uart_partial_http_host_fixture.c','sensor_link_host_fixture.c',
              'test_sensor_link_wifi.py','duty_preview_candidate/prepare.py','duty_uart_candidate/check.py')]
    hashes = {p:sha256(p.read_bytes()).hexdigest() for p in paths}
    with TemporaryDirectory(prefix='tmr46-') as tmp:
        w = Path(tmp)
        control, flags, modules = build(w)
        regression(w, control, flags, modules)
        trials(w)
    assert all(sha256(p.read_bytes()).hexdigest()==h for p,h in hashes.items())
    print('Input hashes unchanged. Native simulation only.')
    for p,h in sorted(hashes.items()):
        if p.parent in (HERE,pair.HERE,TESTS,ESP.parent) or p.name in (
                'main.h','main.c','duty_trial.c','uart_mvp_protocol.c','uart_frame_parser.c','prepare.py'):
            print(h,p.relative_to(ROOT))


if __name__=='__main__':
    main()
