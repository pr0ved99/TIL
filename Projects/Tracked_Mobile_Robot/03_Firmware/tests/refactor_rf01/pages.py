"""Compare HTTP bodies emitted by C. Never read local radio credentials or start a server."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
KEYS = ('TMR_ESP_DUTY_BENCH_ENABLED', 'WIFI_UART_PARTIAL_TEST_MODE',
        'C1_INFO_BENCH_MODE', 'C1_COMBINED_STM_UART')
PROFILES = {'bench': (1, 0, 3, 1), 'control': (0, 0, 3, 1),
            **{f'uart{i}': (0, i, 0, 0) for i in (1, 2, 3)}}
INVALID = {
    (2, 0, 3, 1): 'Select 0 or 1 for the duty preview',
    (1, 1, 0, 0): 'Preview and partial UART/watchdog diagnostics cannot share UART1',
    (0, 4, 0, 0): 'WIFI_UART_PARTIAL_TEST_MODE must be 0, 1, 2 or 3',
    (1, 0, 3, 0): 'Preview requires STM UART and the dashboard',
    (0, 0, 4, 1): 'C1_INFO_BENCH_MODE must be 0, 1, 2 or 3',
    (0, 0, 0, 2): 'C1_COMBINED_STM_UART must be 0 or 1',
    (0, 1, 3, 1): 'Disable the UART partial test in combined mode',
}


def node():
    available = sorted(Path.home().glob('.local/share/stm32cube/bundles/node/*/node/bin/node'))
    return shutil.which('node') or (str(available[-1]) if available else 'node')


def preprocess(path, flags, expected_error=None):
    src = path.read_text(encoding='utf8')
    # Start after the SDK includes. Leave nested project includes and guards in place.
    src = '#define WIFI_LINK_USE_AP 0\n#define CONFIG_HTTPD_WS_SUPPORT 1\n' + src[src.index('#if WIFI_LINK_USE_AP !='):]
    for key, default, value in zip(KEYS, PROFILES['bench'], flags):
        pattern = rf'(?m)^#define[ \t]+{key}[ \t]+(\d+)U?[ \t]*$'
        assert re.findall(pattern, src) == [str(default)], f'Unexpected default for {key}'
        src = re.sub(pattern, f'#define {key} {value}U', src)
    res = subprocess.run(['cc', '-E', '-P', '-x', 'c', '-'], input=src.encode(),
                         cwd=path.parent, capture_output=True)
    if expected_error:
        errors = [x for x in res.stderr.decode().splitlines() if 'error:' in x]
        assert res.returncode and len(errors) == 1 and expected_error in errors[0], (flags, errors)
        return
    assert res.returncode == 0, res.stderr.decode()
    return res.stdout


def body(path, flags, tmp):
    pp = preprocess(path, flags)
    decl = re.findall(rb'static\s+const\s+char\s+PAGE\s*\[\s*\]\s*=\s*(?:"(?:[^"\\]|\\.)*"\s*)+;', pp)
    assert len(decl) == 1, (flags, len(decl))
    fixture = (b'#include <stdio.h>\n' + decl[0] +
               b'\nint main(void){ size_t n=sizeof PAGE-1; return fwrite(PAGE,1,n,stdout)!=n; }\n')
    out = tmp/'page'
    subprocess.run(['cc', '-std=c11', '-x', 'c', '-', '-o', out], input=fixture, check=True)
    data = subprocess.check_output([out])
    assert b'\0' not in data and b'<script>' in data
    return data


def extract(fw, tmp):
    path = fw/'esp32_wifi_link/main/wifi_link_main.c'
    for flags, message in INVALID.items():
        preprocess(path, flags, message)
    return {k: body(path, flags, tmp) for k, flags in PROFILES.items()}


def fingerprint(data):
    return [len(data), hashlib.sha256(data).hexdigest()]


def compare(name, actual, expected):
    if actual != expected:
        index = next((i for i, (a, b) in enumerate(zip(actual, expected)) if a != b),
                     min(len(actual), len(expected)))
        raise AssertionError(f'{name} changed at byte {index}, actual {fingerprint(actual)}')


def mock_control(data, tmp):
    # Feed the legacy DOM harness only the compiled control branch, never the first PAGE.
    fixture = tmp/'control.c'
    fixture.write_text('static const char PAGE[] =\n' +
                       json.dumps(data.decode(), ensure_ascii=False) + ';\nstatic int sentinel;\n')
    out = subprocess.check_output([node(), HERE.parent/'test_wifi_control_main_page.js', fixture], text=True)
    assert '46 browser cases PASS' in out, out[-250:]
