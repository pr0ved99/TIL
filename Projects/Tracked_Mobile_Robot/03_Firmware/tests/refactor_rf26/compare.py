"""Compare real parser, controller and dispatch code in temporary PC builds."""
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'refactor_rf01'))
from versions import BASE, FW, materialize
sys.path.insert(0, str(HERE.parent / 'ground_pi_133'))
import check133

CORE = FW / 'stm32_uart_mvp/Core'


def enabled(source, switch):
    changed, count = re.subn(rf'(?m)^(#define {switch}\s+)0U\b', r'\g<1>1U', source)
    assert count == 1, switch
    return changed


def dispatch(tmp):
    check133.build(tmp)
    # Reuse only the simulator peripherals. Neither serial port is a device.
    hal = (tmp / 'stm.c').read_text().split('static unsigned pwm_attempts, edges;', 1)[0]
    marker = 'assert(!running && u == &huart2);'
    assert hal.count(marker) == 1
    (tmp / 'virtual_hal.inc').write_text(hal.replace(marker, 'assert(u == &huart1); fwrite(p, 1, n, stdout);'))
    header = (CORE / 'Inc/main.h').read_text()
    header, count = re.subn(r'(#define TMR_DUTY_BENCH_ENABLED\s+)1U', r'\g<1>0U', header)
    assert count == 1
    path = CORE / 'Src/uart_mvp_protocol.c'
    original = subprocess.check_output(['git', 'show', f'{BASE}:./{path.relative_to(FW)}'], cwd=FW, text=True)
    switches = re.findall(r'^#define (UART_MVP_\w+TEST_ENABLED)\s+0U', original, re.M)
    assert len(switches) == 14
    results = set()
    for option in ['normal', 'sensor', *switches]:
        cfg = enabled(header, 'TMR_SENSOR_LINK_BENCH_ENABLED') if option == 'sensor' else header
        (tmp / 'main.h').write_text(cfg)
        traces = []
        for src in (original, path.read_text()):
            if option in switches:
                src = enabled(src, option)
            (tmp / path.name).write_text(src)
            subprocess.run(['cc', '-std=c11', '-Werror=implicit-function-declaration',
                            '-I', tmp, '-I', CORE / 'Inc', '-I', CORE / 'Src',
                            HERE / 'dispatch.c', '-o', tmp / 'probe'], cwd=tmp, check=True)
            traces.append(subprocess.check_output([tmp / 'probe'], cwd=tmp))
        assert traces[0] == traces[1], option
        if option == 'normal':
            for response in (b'PONG,seq=1,', b'ACK,seq=4,type=ARM,', b'ACK,seq=5,type=CMD,',
                             b'ACK,seq=17,type=DISARM,', b'ESTOP_ACTIVE', b'ESTOP_LATCHED',
                             b'ACK,seq=26,type=ESTOP_RESET,'):
                assert response in traces[0], response
        assert traces[0] not in results, f'option not exercised: {option}'
        results.add(traces[0])
    print(f'PASS STM dispatcher {len(results)} distinct traces, UART bytes + state + PWM match {BASE[:8]}')


def controller(fw, tmp):
    core = fw / 'stm32_uart_mvp/Core'
    (tmp / 'main.h').write_text('#define TMR_DUTY_BENCH_ENABLED 1U\n')
    subprocess.run(['cc', '-std=c11', '-Wall', '-Wextra', '-Werror', '-I', tmp, '-I', core / 'Inc',
                    core / 'Src/speed_controller.c', HERE / 'controller.c', '-o', tmp / 'pi'], check=True)
    return subprocess.check_output([tmp / 'pi'], cwd=tmp)


def messages(fw, tmp):
    main = fw / 'esp32_wifi_link/main'
    source = (main / 'wifi_link_main.c').read_text()

    def span(start, end):
        i = source.index(start)
        return source[i:source.index(end, i) + len(end)]

    parts = ['#include <assert.h>\n#include <string.h>\n#include <stdio.h>',
             span('#define WIFI_COMMAND_MAX_FRAME_SIZE ', '\n'),
             span('static bool wifi_command_parse_u32(', '\n}')]
    if fw == FW:
        parts = ['#include "bench/bench_plan.h"', *parts, '#include "bench/bench_ws_parser.inc"',
                 '#define PARSE parse_bench_ws_message']
    else:
        parts = ['#include "../../shared/ground_pi.h"', *parts,
                 span('typedef enum { DP_UP', '} dp_plan_t;'),
                 span('#ifndef TMR_SPEED_MODES_H', '#endif'),
                 span('static bool dp_search_valid(', '\n}'),
                 span('typedef enum { PV_SELECT', '} pv_message_t;'),
                 span('static bool pv_take(', '\n}'), span('static bool pv_number(', '\n}'),
                 span('static bool pv_parse(', '\n}'), '#define PARSE pv_parse']
    (tmp / 'ws.c').write_text('\n'.join([*parts, (HERE / 'messages.c').read_text()]))
    subprocess.run(['cc', '-std=c11', '-Wall', '-Wextra', '-Werror', '-I', main,
                    tmp / 'ws.c', '-o', tmp / 'ws'], check=True)
    return subprocess.check_output([tmp / 'ws'], cwd=tmp)


def compare(tmp):
    frozen = materialize(BASE, tmp)
    for run, label in [(messages, 'ESP messages'), (controller, 'STM controller and ROOM targets')]:
        reference = run(frozen, tmp)
        assert reference and reference == run(FW, tmp), label
        print(f'PASS {label} {len(reference.splitlines())} records match {BASE[:8]}')
    dispatch(tmp)


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Run without -O')
    with TemporaryDirectory() as work:
        compare(Path(work))
