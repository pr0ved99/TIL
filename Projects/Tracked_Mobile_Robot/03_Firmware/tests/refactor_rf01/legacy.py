"""Separate pre-existing red tests from new failures. The original tests stay untouched."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from versions import FW, REVIEW

CONTROL = ['test_wifi_control_' + n for n in ('parser', 'state', 'owner', 'executor', 'ticket')]
ENV = {k: v for k, v in os.environ.items() if not k.startswith(('WIFI_CONTROL_', 'W5_'))}
ENV.update(PYTHONDONTWRITEBYTECODE='1', WIFI_CONTROL_HOST_CC='cc', W5_HOST_CC='cc',
           PYTHONOPTIMIZE='', LC_ALL='C.UTF-8')
RED = {
    'test_active_fault_state_age': 'line 428: s.phase == WIFI_CONTROL_STOPPING',
    'test_zero_only_and_old_owner': 'line 231: wifi_control_executor_submit(&e, &r, &ticket, true, true, 141U) == WIFI_EXEC_BAD_INPUT'
}
STATIC = {
    'test_all_bench_hooks_are_present_and_disabled': 'bench-only hook must be disabled: BRIDGE_M2_RUN_TEST_ENABLED',
    'test_encoder_initialization_and_vehicle_sign_contract': 'uart_mvp_set_encoder_cps(',
    'test_estop_disarm_reset_and_polling_contract': 'for(;;){(void)estop_enforce_latch();',
    'test_protocol_limits_and_stop_paths': 'caseUART_FRAME_TYPE_ARM:motor_output_stop_all();',
    'test_reason_and_command_age_telemetry_contract': '512 != 384',
}
W5 = ('wifi_control_request_t', 'wifi_uart_allocate_seq', 'wifi_command_name', 'WIFI_CONTROL_UART_CANCEL')


def command(cwd, args, ok=True):
    r = subprocess.run([sys.executable, '-B', *args], cwd=cwd, env=ENV, timeout=120,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if (r.returncode == 0) != ok:
        raise AssertionError((args, r.returncode, r.stdout[-1500:]))
    return r.stdout


def run_tests(root, modules, count, failures=None, w5=False):
    failures = failures or {}
    out = command(root/'tests', ['-m', 'unittest', '-v', *modules], not (failures or w5))
    assert f'Ran {count} tests in ' in out and 'skipped' not in out, out[-500:]
    blocks = re.split(r'(?m)^(?:FAIL|ERROR): ', out)[1:]
    found = [b.split()[0] for b in blocks]
    assert sorted(found) == (['setUpClass'] if w5 else sorted(failures)), found
    if w5:
        errors = [s for s in out.splitlines() if 'error:' in s]
        assert 'FAILED (errors=1)' in out and len(errors) == 5, errors
        assert all(any(key in s for s in errors) for key in W5), errors
    elif failures:
        assert f'FAILED (failures={len(failures)})' in out
        for block in blocks:
            reason = block.split('AssertionError: ', 1)[1].split(' not found in ')[0]
            assert failures[block.split()[0]] in reason, reason[:220]
    else:
        assert out.rstrip().endswith('OK'), out[-500:]


def reference_inputs(root):
    # Only files used by the read-only suites. No SDK, local config, credentials or checkout.
    names = subprocess.check_output(['git', 'ls-tree', '-r', '--name-only', REVIEW, '--',
        'tests', 'stm32_uart_mvp/Core', 'stm32_uart_mvp/stm32_uart_mvp.ioc',
        'esp32_uart_bridge/main/uart_bridge_main.c', 'esp32_wifi_link/main'], cwd=FW, text=True)
    for name in names.splitlines():
        if name.startswith('tests/') and not re.fullmatch(
                r'tests/(?:test_(?:wifi_control_\w+|firmware_contract|uart_frame_contract|wifi_w5_uart_contract)\.py|uart_partial_http_host_fixture\.c|wifi_(?:control_\w+|w5)_host_fixture\.c)', name):
            continue
        if name.startswith('esp32_wifi_link/') and not Path(name).name.startswith('wifi_control_'):
            continue
        dest = root/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(subprocess.check_output(['git', 'show', f'{REVIEW}:./{name}'], cwd=FW))


def isolate_zero_only(tmp):
    dst = tmp/'zero_only'
    for folder, pattern in [('tests', 'test_wifi_control_*.py'),
                            ('tests', 'wifi_control_*_host_fixture.c'),
                            ('esp32_wifi_link/main', 'wifi_control_*.[ch]')]:
        (dst/folder).mkdir(exist_ok=True, parents=True)
        for path in (FW/folder).glob(pattern):
            shutil.copyfile(path, dst/folder/path.name)
    header = dst/'esp32_wifi_link/main/wifi_control_contract.h'
    raw = header.read_bytes()
    key = b'#define WIFI_CONTROL_ZERO_ONLY 0U'
    assert raw.count(key) == 1
    header.write_bytes(raw.replace(key, b'#define WIFI_CONTROL_ZERO_ONLY 1U'))
    run_tests(dst, CONTROL, 80)
    print('TEMP ZERO_ONLY=1 80/80 (copied tests, no source edits)')


def check(root, name):
    run_tests(root, CONTROL, 80, RED)
    print(name, 'KNOWN FAIL 78/80', *RED)
    run_tests(root, ['test_firmware_contract'], 27, STATIC)
    print(name, 'KNOWN FAIL 22/27 firmware_contract (5 matched assertions)')
    run_tests(root, ['test_wifi_w5_uart_contract'], 0, w5=True)
    print(name, 'KNOWN ERROR W5 setUpClass (0 run, host dependencies)')
    run_tests(root, ['test_uart_frame_contract'], 2)
    result = command(root/'tests', ['test_wifi_control_main.py', root/'esp32_wifi_link/main/wifi_link_main.c'])
    assert '21 W5 + 22 adapter cases PASS' in result
    print(name, 'PASS UART grammar 2/2, W5+adapter 43/43')


def extra(tmp):
    isolate_zero_only(tmp)
    out = command(FW/'tests', ['test_wifi_nonzero_core.py', '--cc', 'cc', '--saved',
                               '--output', tmp/'nonzero.json'])
    assert 'PASS. Inputs unchanged' in out and 'zero_tx_negative_control_detected=1' in out
    print('LOCAL', out.splitlines()[0])
    run_tests_path = FW.parent/'05_ROS2_Integration/bench/nav2_first_goal'
    out = command(run_tests_path, ['-m', 'unittest', 'test_ground119'])
    assert 'Ran 11 tests' in out and out.rstrip().endswith('OK')
    print('LOCAL PASS ground reader 11/11')
