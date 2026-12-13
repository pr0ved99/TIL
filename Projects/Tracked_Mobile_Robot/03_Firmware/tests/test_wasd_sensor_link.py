"""SENSOR-LINK-07. Use only temporary native copies, a mock browser and pipes."""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile

from test_sensor_link_bench import HERE, CORE
from test_sensor_link_wifi import prepare_stm, c_type, c_function
from test_wifi_control_main import host, MODULES as ESP


def once(source, before, after):
    assert source.count(before) == 1, before
    return source.replace(before, after)


def esp_fixture(source):
    # Reuse the control adapter's mocked RTOS and HTTP server, plus the actual
    # UART receiver and status publisher. Start after bootstrap in READY.
    c = once(host(source), 'int main(', 'int adapter_main(')
    c = once(c, 'mock_ws_output[512]', 'mock_ws_output[1536]')
    c = once(c, '++mock_network_count;', r'++mock_network_count; printf("MSG %s\n",mock_ws_output);')
    c += """
#include <stdatomic.h>
#undef ESP_LOGI
#define ESP_LOGI(tag, ...) ((void)sizeof(fprintf(stderr, __VA_ARGS__)))
static atomic_bool s_ws_work_pending;
#define WIFI_LINK_MODE_NAME "STA"
#define stm_startup_handle_response(line) false
static uint32_t esp_get_free_heap_size(void) { return 200000; }
"""
    for name in ('STATUS_JSON_SIZE', 'WS_PERIOD_MS', 'STM_TEL_STALE_MS', 'STM_GYRO_STALE_MS'):
        c += re.search(r'^#define\s+'+name+r'\s+[^\n]+', source, re.M)[0] + '\n'
    c += c_type(source, 'stm_gyro_t') + '\nstatic stm_gyro_t s_stm_gyro;\n'
    c += source[source.index('#define STM_UART_LINE_SIZE'):source.index('static void stm_uart_init(')]
    for name in ('stm_parse_i32_field', 'stm_parse_i64_field', 'stm_parse_tel', 'stm_accept_gyro',
                 'stm_uart_handle_line', 'stm_uart_handle_byte', 'status_json', 'ws_broadcast'):
        c += c_function(source, name) + '\n'
    return c + (HERE / 'wasd_sensor_esp.c').read_text()


def stm_fixture():
    c = (HERE / 'sensor_link_host_fixture.c').read_text().split('int main(int argc,')[0]
    c = once(c, '#define __HAL_TIM_SET_COMPARE(t,c,v) assert((v) == 0U)',
             'static unsigned pwm[3], starts, uart_done;\n#define __HAL_TIM_SET_COMPARE(t,c,v) (pwm[c] = (v))')
    c = once(c, 'assert(level == GPIO_PIN_RESET);', 'assert(level == GPIO_PIN_RESET || level == GPIO_PIN_SET);')
    c = once(c, '{ assert(0); return HAL_ERROR; }', '{ ++starts; return HAL_OK; }')
    c = once(c, 'assert(!running); ms += delay;', 'assert(!running || delay <= 1U); ms += delay;')
    c = once(c, 'usb[8192]', 'usb[16384]')
    c = once(c, '        HAL_UART_TxCpltCallback(u);',
             '        u->busy = 1; uart_done = step + (n * 10000U + 115199U) / 115200U;')
    return c + (HERE / 'wasd_sensor_stm.c').read_text()


def build(work, expected_bench):
    src = (ESP / 'wifi_link_main.c').read_text()
    assert '#define CONTROL_PUMP_MS 20U' in src
    assert '#define WIFI_UART_PARTIAL_TEST_MODE 0U' in src
    assert '#define C1_INFO_BENCH_MODE 3' in src and '#define C1_COMBINED_STM_UART 1' in src
    (work / 'esp.c').write_text(esp_fixture(src))
    prepare_stm(work, CORE, expected_bench=expected_bench)
    (work / 'stm.c').write_text(stm_fixture())
    h = work / 'main.h'
    original = h.read_text()
    for feature in ('GYRO_STREAM', 'LINK_DIAGNOSTICS'):
        assert re.search(rf'^#define\s+TMR_{feature}_ENABLED\s+1U\b', original, re.M)
    cc = ['cc', '-std=c11', '-Wall', '-Werror', '-I.', '-I'+str(ESP), 'esp.c', 'stm.c',
          *sorted(ESP.glob('wifi_control_*.c'))]
    for flag, name in ((1, 'locked'), (0, 'drive')):
        h.write_text(once(original, f'#define TMR_SENSOR_LINK_BENCH_ENABLED {expected_bench}U',
                          f'#define TMR_SENSOR_LINK_BENCH_ENABLED {flag}U'))
        subprocess.run(cc + ['-o', name], cwd=work, check=True, timeout=15)


def main():
    if not __debug__:
        raise SystemExit('Assertions must be enabled')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--node', default='node')
    cli.add_argument('--expected-bench', type=int, choices=[0, 1], default=1,
                     help='Value required in the saved header. Both variants run only in temporary copies.')
    args = cli.parse_args()
    with tempfile.TemporaryDirectory(prefix='wasd-sensor-') as tmp:
        work = Path(tmp)
        build(work, args.expected_bench)
        subprocess.run([args.node, HERE / 'wasd_sensor_browser.js', ESP / 'wifi_link_main.c',
                        work / 'drive', work / 'locked'], check=True, timeout=45)


if __name__ == '__main__':
    main()
