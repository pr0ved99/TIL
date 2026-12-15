"""Compose native tests in a temporary directory. No firmware tree writes."""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
TESTS = HERE.parent
sys.path.insert(0, str(TESTS))
from esp_duty_preview_candidate import check as pair
from duty_uart_candidate.check import FLAGS, change
from test_sensor_link_wifi import ESP, c_function, c_type
from test_wifi_control_main import host

MODE = "TMR_ESP_DUTY_PREVIEW_ENABLED"
WRITERS = """        wifi_uart_test_step();
        wifi_control_step();
        wifi_command_step();"""


def control(source):
    """Guard the real admission, ticket and teardown points in memory."""
    def insert(name, anchor, code):
        nonlocal source
        fn = c_function(source, name)
        block = f'#if {MODE}\n    {code}\n#endif\n    '
        source = change(source, fn, change(fn, anchor, block + anchor))

    insert('wifi_control_closed', 'wifi_control_executor_owner_closed(',
           'preview_closed_locked(id);')
    insert('wifi_control_transport_lost', 'wifi_uart_test_cancel_locked();',
           'preview_transport_lost_locked();')
    insert('wifi_command_admit_locked', 'if (WIFI_UART_PARTIAL_TEST_MODE != 0U',
           'return preview_command_locked(session, request);')
    source = change(source, 'const bool available = WIFI_UART_PARTIAL_TEST_MODE',
                    f'const bool available = !{MODE} && WIFI_UART_PARTIAL_TEST_MODE')
    # host() extracts real control handlers and adds the mock HTTP/RTOS layer.
    body = host(source)
    prev = (pair.HERE/'duty_preview.inc').read_text()
    types, transaction = prev.split('static struct {', 1)
    anchor = 'static void wifi_control_closed(uint32_t id)'
    body = change(body, anchor,
                  f'#if {MODE}\n{types}\n#include "preview_owner.inc"\n#endif\n'+anchor)
    return '#include <assert.h>\n'+body, 'static struct {'+transaction


def native_esp(source, control_host, transaction):
    def functions(*names):
        return '\n'.join(c_function(source, name) for name in names)

    # One address space for HTTP, the sequence allocator, RX, and startup.
    # Keep the legacy writer mock separate so any unexpected TX is counted.
    combined = change(control_host, 'int main(', 'int legacy_main(')
    combined += '\n#include "pc_platform.inc"\n'
    combined += source[source.index('#define STM_UART_LINE_SIZE'):source.index('static void stm_uart_init(')]
    combined += functions('stm_parse_i32_field','stm_parse_i64_field','stm_parse_tel')
    combined += c_type(source, 'stm_gyro_t')+'\nstatic stm_gyro_t s_stm_gyro;\n'
    combined += functions('stm_accept_gyro')
    start = source.index('#define STM_STARTUP_SETTLE_MS')
    combined += source[start:source.index('typedef enum', start)]
    combined += functions('stm_startup_fail','stm_startup_begin','stm_startup_send_request',
                          'stm_startup_retry','stm_startup_step','stm_startup_handle_response')
    combined += change(transaction, 'uart_write_bytes(', 'preview_write(')
    combined += change((HERE/'preview_uart.inc').read_text(),
                       '    if (dp.phase != DP_STOP) {',
                       '    if (dp.phase != DP_STOP) {\n        at_boundary(false);')

    line = functions('stm_uart_handle_line')
    a = line.index('    if (wifi_control_handle_response(')
    b = line.index('    if (stm_startup_handle_response(')
    line = line[:a]+'''    if (dp_active() && strncmp(line, "TEL,", 4)) {
        preview_reply(line);
        return;
    }
'''+line[b:]
    line = change(line,'if (!stm_parse_tel(line, &parsed)) {',
                  'if (!stm_parse_tel(line, &parsed)) {\n        dp_cancel("invalid_tel");')
    line = change(line,'    parsed.valid = true;', '    parsed.valid = true;\n    preview_tel(&parsed);')
    a = line.index('    const wifi_control_tel_t tel =')
    b = line.index('    const uint32_t count = ++s_stm_tel_count;')
    # Preserve shared TEL/gyro updates. Do not tell the old executor it owns an ARM.
    combined += line[:a]+line[b:]
    byte = functions('stm_uart_handle_byte')
    assert byte.count('s_stm_discard_until_lf = true;') == 2
    combined += byte.replace('s_stm_discard_until_lf = true;',
                             's_stm_discard_until_lf = true;\n        dp_cancel("invalid_line");')
    combined += functions('stm_startup_publish_status')
    task = functions('stm_uart_rx_task')
    assert task.count(WRITERS) == 2
    task = task.replace(WRITERS, '        preview_step();')
    task = change(task, '            wifi_command_finish("RX_ERROR");',
                  '            preview_step(); /* Dispatch stop before the recovery delay. */')
    assert not any(f+'(' in task for f in ('wifi_command_step','wifi_control_step','wifi_uart_test_step'))
    init, loop = task.split('    for(;;) {')
    # Replace the infinite RTOS loop with one invocation per simulated poll.
    combined += init[init.index('static void'):].replace('    uint8_t bytes[64];','') + '}\n'
    combined += 'static void poll_uart(void) {\n    uint8_t bytes[64];\n'
    combined += change(loop.rsplit('    }',1)[0], 'continue;', 'return;')+'}\n'
    return combined + '\n#include "pc_owner.inc"\n'


def native_stm(w):
    core = pair.stage(w/'core', True)
    pair.prepare_stm(w, core=core, expected_bench=0)
    fixture = (TESTS/'sensor_link_host_fixture.c').read_text().split('int main(int argc,')[0]
    fixture = change(fixture, '        HAL_UART_TxCpltCallback(u);', '        u->busy=1;')
    runner = (pair.HERE/'stm_host.c').read_text()
    anchor = '            pc_pump((uint64_t)offset+step,pending,bytes,scenario,mode,dir,lo,hi,inc,select,held);'
    # HTTP callbacks run on their own clock, also while UART is waiting on read.
    runner = change(runner, '        if (CASE("poll20") && step%20U && count<64U && !select) run=false;', '')
    runner = change(runner, anchor, '''            bool polling = CASE("poll20") || !strncmp(scenario,"gap_",4);
            bool sleep = polling && step%20U && count<64U && !select;
            if ((CASE("queue49") || CASE("queue50")) && step>=800 && step<850) sleep=true;
            if (sleep) bytes=0;
''' + anchor.replace('select,held);','select,!sleep);'))
    runner = change(runner, '        bool held=!(CASE("release") && step>=selected_ms+210U);', '')
    # Lose a stop acknowledgment or the confirming TEL on top of a real
    # session teardown. The original wire filters still perform the drop.
    for fault, case in (('stop_ack_lost','close_ack_950'), ('stop_tel_lost','lost_tel_951')):
        test = f'if (CASE("{fault}")) uart[0]=0;'
        runner = change(runner, test, f'if (CASE("{fault}") || CASE("{case}")) uart[0]=0;')
    # A committed frame cannot be recalled. Model a stop queued behind it
    # at 115200 8N1 without losing bytes or resetting the first byte's clock.
    anchor = '    assert(!q->length && n && n < sizeof q->data);'
    runner = change(runner, anchor, r'''    if (q == &to_stm && q->length) {
        assert(!delay && !q->delay && q->length+n < sizeof q->data);
        assert(!strncmp(bytes,"\x18\nDISARM,",9));
        memcpy(q->data+q->length,bytes,n);
        q->length += n;
        return;
    }
'''+anchor)
    return fixture+runner


def build(w):
    source = ESP.read_text()
    assert '#define WIFI_UART_PARTIAL_TEST_MODE 0U' in source
    assert '#define C1_INFO_BENCH_MODE 3' in source
    assert '#define C1_COMBINED_STM_UART 1' in source
    assert 'WIFI_EVENT_STA_DISCONNECTED) {\n        wifi_network_down();' in source
    assert 'server_stop();' in c_function(source, 'wifi_network_down')
    assert 'wifi_control_transport_lost();' in c_function(source, 'server_stop')
    assert '.baud_rate = 115200,' in source
    control_host, transaction = control(source)
    (w/'esp.c').write_text(native_esp(source, control_host, transaction))
    (w/'stm.c').write_text(native_stm(w))
    modules = sorted(ESP.parent.glob('wifi_control_*.c'))
    flags = FLAGS + ['-I.', '-I'+str(ESP.parent), '-I'+str(HERE)]
    subprocess.run(flags + ['-D'+MODE+'=1', 'esp.c', 'stm.c', 'core/Src/duty_trial.c',
                            *modules, '-o', 'pair'], cwd=w, check=True, timeout=20)
    return control_host, flags, modules
