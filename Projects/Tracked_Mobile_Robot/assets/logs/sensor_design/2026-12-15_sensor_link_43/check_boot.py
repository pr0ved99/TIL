"""Offline comparison of pre-selection startup DISARM and in-session DISARM."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
TESTS = ROOT/'03_Firmware/tests'
sys.path.insert(0, str(TESTS))
from duty_uart_candidate import check as trial
from test_sensor_link_wifi import esp_unit, ESP

CASES = ('idle', 'no_selection', 'selected', 'retry', 'pre_arm_stop',
         'lost', 'mixed', 'estop', 'disarm', 'stop_split')


def main():
    if not __debug__:
        raise SystemExit('Enable assertions')
    sources = [ESP, ESP.parent/'wifi_control_executor.h', HERE/'boot.c', HERE/'check_boot.py',
               TESTS/'test_sensor_link_bench.py', TESTS/'test_sensor_link_wifi.py',
               TESTS/'test_bno085_boot_recovery.py', TESTS/'sensor_link_host_fixture.c',
               TESTS/'encoder_count_esp_candidate.py', trial.HERE/'check.py',
               trial.HERE/'pc_session.inc',trial.HERE/'host.c']
    for sub,ext in [('Inc','.h'),('Src','.c')]:
        sources += [trial.CORE/sub/(mod+ext) for mod in (*trial.MODULES,'main','duty_trial')]
    sources.append(trial.CORE/'Inc/duty_uart.h')
    before = {p:sha256(p.read_bytes()).hexdigest() for p in sources}
    with TemporaryDirectory() as tmp:
        w = Path(tmp)
        trial.build(w, saved=True)
        esp = esp_unit(ESP.read_text())
        (w/'esp.c').write_text(esp+"""
int ready(void) { return s_stm_startup.state == STM_STARTUP_READY; }
unsigned sent(void) { return writes; }
""")
        stm = w/'stm.c'
        original = stm.read_text()
        stm.write_text(trial.change(original, (trial.HERE/'host.c').read_text(),
                                    (HERE/'boot.c').read_text()))
        inc = w/'pc_session.inc'
        for name, cases in [('42', ['baseline']), ('43', CASES)]:
            if name == '43':
                # Always let the ordinary DISARM handler stop and acknowledge.
                # Before local selection only, leave the unused trial available.
                inc.write_text(trial.change(inc.read_text(),
                    '            pc_end();\n            return false;',
                    '            if (pc_enabled || pc_phase != WAIT_ARM) pc_end();\n'
                    '            return false;'))
            subprocess.run(trial.FLAGS+['-I.', '-I'+str(ESP.parent), 'stm.c', 'esp.c',
                           'duty_trial.c', '-o', 'boot'], cwd=w, check=True, timeout=15)
            for case in cases:
                result = subprocess.run([w/'boot', case], capture_output=True, text=True,
                                        cwd=w, timeout=5)
                assert result.returncode == 0, (case, result.stderr)
                print(name, result.stdout.strip())
        # 42 starts in selected mode. Recheck the same 170 cases on the new PC branch.
        stm.write_text(original)
        subprocess.run(trial.FLAGS+['stm.c','duty_trial.c','-o','regression'],
                       cwd=w, check=True, timeout=15)
        trial.integration(w/'regression')
    for p,digest in before.items():
        assert sha256(p.read_bytes()).hexdigest() == digest
        print(digest, p.relative_to(ROOT))


if __name__ == '__main__':
    main()
