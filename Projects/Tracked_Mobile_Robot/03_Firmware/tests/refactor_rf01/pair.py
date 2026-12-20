"""Run both historical and current implementations against independent constants."""
import re
import subprocess
from pages import node
from versions import HERE


def check(fw, page, tmp, review=False):
    (tmp/'main.h').write_text('#define TMR_DUTY_BENCH_ENABLED 1U\n')
    core = fw/'stm32_uart_mvp/Core'
    native = ['cc', '-std=c11', '-Wall', '-Wextra', '-Werror']
    exe = tmp/'pi'
    subprocess.run([*native, *(['-DREVIEW_VERSION'] if review else []),
                    '-I', tmp, '-I', core/'Inc', core/'Src/speed_controller.c',
                    HERE/'pair.c', '-o', exe], check=True)
    subprocess.run([exe], check=True)
    esp = (fw/'esp32_wifi_link/main/wifi_link_main.c').read_text()
    if review:
        start = esp.index('static int right_goal104(')
        source = esp[start:esp.index('\n}', start)+2]
        fn = 'right_goal104(i)'
        # Evaluate the original validation expression, not a translated JS controller.
        expressions = re.findall(r'x\.goalR!==([^|\n]+?)\s+\|\|', page.decode())
        assert len(expressions) == 1 and b"ctl:'PI_PAIR',goal:500" in page
        js = 'for(let x={updates:0};x.updates<=47;x.updates++) console.log(' + expressions[0] + ');'
        check_series(subprocess.check_output([node(), '-e', js]))
    else:
        assert b'PI_GROUND' in page and b'PI_PAIR' not in page
        start = esp.index('#ifndef TMR_SPEED_MODES_H')
        source = esp[start:esp.index('\n#endif', start)+7]
        fn = 'split_right_goal_cps(SPEED_MODE_SPLIT,i)'
        source += '''
#include <string.h>
#include <assert.h>
static void check_names(void) {
    assert(!strcmp(speed_mode_name(SPEED_MODE_PI), "PI_GROUND"));
    assert(!strcmp(speed_mode_name(SPEED_MODE_SPLIT), "PI_PAIR"));
    assert(speed_mode_name(0) == NULL);
}
'''
    stub = ('#include <stdio.h>\n#include <stdint.h>\n' + source +
            '\nint main(void){' + ('' if review else 'check_names();') +
            'for(unsigned i=0;i<=47;i++)printf("%d\\n",' + fn + ');return 0;}\n')
    subprocess.run([*native, '-x', 'c', '-', '-o', exe], input=stub.encode(), check=True)
    check_series(subprocess.check_output([exe]))


def check_series(data):
    actual = [int(x) for x in data.splitlines()]
    expected = [500, 485, 470, 455, 440, 425, 410, 395, 380, 365, 350, 335] + [320]*36
    assert actual == expected, actual
