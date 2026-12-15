"""Native PC only. Replay startup cases against the baseline, guide, or saved user sections."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from test_sensor_link_bench import CORE, HERE, MODULES, copy_parser_headers
from test_sensor_link_wifi import prepare_stm
from test_wasd_sensor_link import once

# name, pending boot packets, first INT LOW (mock ms), expected result, reset writes, feature writes
CASES = [
    ('cold', 'AIR', 175, 'OK', 0, 1),
    ('reverse', 'ARI', 125, 'OK', 0, 1),
    ('streaming', 'G', 5, 'OK', 0, 1),
    ('just_before', 'G', 499, 'OK', 0, 1),
    ('edge', 'G', 500, 'OK', 0, 1),
    ('empty', 'Z', 100, 'first_packet_timeout', 0, 0),
    ('read_failed', 'E', 90, 'first_read_fail', 0, 0),
    ('bad_size', 'M', 90, 'ready_packet_format', 0, 0),
    ('init_error', 'AF', 70, 'init_failed', 0, 0),
    ('partial', 'AI', 60, 'ready_timeout', 0, 0),
    ('duplicate', 'ARR', 60, 'ready_timeout', 0, 0),
    ('normal', 'AIR', 501, 'OK', 1, 1),
    ('retry_edge', 'ARI', 900, 'OK', 1, 1),
    ('wrap', 'ARI', 800, 'OK', 1, 1),
    ('stale_before_advert', 'GAIR', 800, 'OK', 1, 1),
    ('stale_only', 'G', 800, 'reset_advert_timeout', 1, 0),
    ('no_advert', 'RI', 800, 'reset_advert_timeout', 1, 0),
    ('stale_after_advert', 'AG', 800, 'ready_timeout', 1, 0),
    ('new_advert', 'AIAIR', 800, 'OK', 1, 1),
    ('lost_ready', 'AIAR', 800, 'ready_timeout', 1, 0),
    ('missing_irq', '', 800, 'reset_int_timeout', 1, 0),
    ('reset_nack', 'ARI', 800, 'reset_tx_fail', 1, 0),
    ('write_timeout', 'ARI', 800, 'reset_tx_fail', 1, 0),
    ('bus_busy', 'ARI', 800, 'reset_tx_fail', 1, 0),
    ('retry_bad_size', 'M', 800, 'ready_packet_format', 1, 0),
    ('retry_first_read', 'E', 800, 'first_read_fail', 1, 0),
    ('retry_ready_read', 'AE', 800, 'ready_read_fail', 1, 0),
    ('retry_init_error', 'ARF', 800, 'init_failed', 1, 0),
    ('set_nack', 'ARI', 800, 'set_tx_fail', 1, 1),
    ('silent', 'ARI', 800, 'no_report_1s', 1, 1),
]


def fixture():
    base = (HERE / 'sensor_link_host_fixture.c').read_text().split('int main(int argc,')[0]
    start, run = (HERE / 'bno085_boot_host.c').read_text().split('/* RUN */')
    base = base[:base.index('HAL_StatusTypeDef HAL_I2C_Master_Receive(')] + base[
        base.index('HAL_StatusTypeDef HAL_I2C_Master_Receive_IT('):]
    base = once(base, 'HAL_ERROR, HAL_BUSY', 'HAL_ERROR, HAL_BUSY, HAL_TIMEOUT')
    base = once(base, 'uint32_t HAL_GetTick(void)', start + '\nuint32_t HAL_GetTick(void)')
    base = once(base, 'return no_packet ?', 'if (!running) return boot_pin();\n    return no_packet ?')
    base = once(base, '{ assert(0); return HAL_ERROR; }',
                '{ assert(!running && t->Instance == TIM4 && ch == (int)starts + 1); ++starts; return HAL_OK; }')
    base = once(base, 'assert(!running && u == &huart2); return HAL_OK;',
                'assert(!running && u == &huart2); return boot_log(p,n);')
    return '#include <stdlib.h>\n' + base + run


def guide_lines(text):
    """Ignore indentation and blank lines only in the guide check, never in the compiled C."""
    return '\n' + '\n'.join(line.strip(' \t') for line in text.splitlines() if line.strip(' \t')) + '\n'


def make_core(work, mode):
    core = work / 'Core'
    for folder, ext in [('Src', '.c'), ('Inc', '.h')]:
        (core / folder).mkdir(parents=True)
        for name in (*MODULES, 'main'):
            rel = Path(folder) / (name + ext)
            shutil.copyfile(CORE / rel, core / rel)
    copy_parser_headers(CORE, core/'Inc')
    file = core / 'Src/main.c'
    original = file.read_text()
    insert, replacement = re.findall(r'^\x60{3}c\n(.*?)^\x60{3}$',
                                     (HERE / 'bno085_boot_recovery_ko.md').read_text(), re.M | re.S)
    if mode == 'saved':
        saved = guide_lines(original)
        for block in (insert, replacement):
            assert saved.count(guide_lines(block)) == 1, 'Check both saved blocks against the guide'
    else:
        lines = original.splitlines(keepends=True)
        assert lines[792].strip() == 'uint32_t wait_start = HAL_GetTick();'
        assert lines[807].strip() == '}' and lines[827].strip() == 'if (first_packet) {'
        if mode == 'candidate':
            lines[827:827] = [insert]
            lines[792:808] = [replacement]
            file.write_text(''.join(lines))
    return core


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode', choices=['baseline', 'candidate', 'saved'])
    args = cli.parse_args()
    if not __debug__:
        raise SystemExit('Assertions must be enabled')
    with tempfile.TemporaryDirectory(prefix='bno085-boot-') as name:
        work = Path(name)
        core = make_core(work, args.mode)
        prepare_stm(work, core, expected_bench=0)
        (work/'stm.c').write_text(fixture())
        subprocess.run(['cc', '-std=c11', '-Wall', '-Werror', '-I.', 'stm.c', '-o', 'boot'],
                       check=True, cwd=work, timeout=15)
        rows = []
        for case, packets, delay, expected, resets, sets in CASES:
            if args.mode == 'baseline' and delay >= 500:
                expected, resets, sets = 'first_int_timeout', 0, 0
            out = subprocess.check_output([work/'boot', case, packets, str(delay)], text=True, timeout=3)
            status, *fields = out.split()
            tries, configured, samples, reads, startup = map(int, fields)
            assert (status, tries, configured) == (expected, resets, sets), (case, out, expected)
            assert (samples > 0) == (expected == 'OK'), (case, out)
            if status == 'OK':
                assert reads == len(packets), (case, out)
            rows.append(dict(case=case, result=status, resets=tries, sets=configured,
                             samples=samples, reads=reads, mock_boot_ms=startup))
        sha = hashlib.sha256((core/'Src/main.c').read_text().encode()).hexdigest()
        print(json.dumps(dict(mode=args.mode, normalized_main_sha256=sha, passed=len(rows),
                              scope='Mock PC HAL. No device I/O. All times simulated.', cases=rows), indent=2))


if __name__ == '__main__':
    main()
