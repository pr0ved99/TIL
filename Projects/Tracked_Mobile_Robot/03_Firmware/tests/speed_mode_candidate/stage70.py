"""Host-only tests. Add three explicit modes to the temporary 69 fixture."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys

HERE = Path(__file__).resolve().parent
LINK = HERE.parent / 'speed_link_candidate'
sys.path.insert(0, str(LINK))
import stage69 as prior
from stage69 import CORE, ESP, FLAGS, HANDOFF, PREV, change

OUT = HERE.parents[2] / 'assets/logs/sensor_design/2026-12-17_sensor_link_70'


def common(w):
    source = (LINK / 'wire69.h').read_text()
    source = change(source, '#include <stdbool.h>', '#include <stdbool.h>\n#include "tags70.h"')
    source = change(source, 'const char *line, int *cps)', 'const char *line, int *cps, char *mode)')
    source = change(source, '    if (strncmp(line, "P,", 2)) return line;', '''    *mode = 0;
    if (!name70(line[0]) || line[1] != ',') return line;
    *mode = line[0];''')
    (w / 'wire69.h').write_text(source)


def stm(w):
    src = (HANDOFF / 'state68.inc').read_text()
    src = change(src, '#include "speed_p67.h"', '#include "speed70.h"')
    src = change(src, '    p67_loop_t loop;', '    p67_loop_t loop;\n    control70_t ctl;')
    (w / 'state68.inc').write_text(src)
    path = w / 'handoff68.inc'
    src = change(path.read_text(), 'speed.arm == m->arm_seq', 'speed.arm == m->arm_seq && name70(speed.ctl.mode)')
    src = change(src, 's->target != tag69', 's->target != tag69 || s->ctl.mode != mode70')
    src = change(src, '.kp_milli=100', '.kp_milli=gain70(s->ctl.mode)')
    src = change(src, 'p67_update(&s->loop,', 'update70(&s->loop, &s->ctl,')
    src = change(src, 's->loop = (p67_loop_t){0};', '''s->loop = (p67_loop_t){0};
        s->ctl = (control70_t){0};''')
    # The terminal quiet period no longer uses the controller. Echo remains
    # bound to the original selection in mode70 until the next accepted select.
    path.write_text(src)

    src = (LINK / 'stm69.inc').read_text()
    src = change(src, 'static int tag69;', 'static int tag69;\nstatic char mode70;')
    src = change(src, '"P,%d,%u,%s", tag69', '"%c,%d,%u,%s", mode70, tag69')
    src = change(src, '    ++reports69;', '''    ++reports69;
    /* Publish the same encoder snapshot in this poll. The regular TEL
     * scheduler runs immediately after preview_poll and resets its epoch. */
    s_last_tel_ms = now - TEL_PERIOD_MS;''')
    # DRIVE timestamps identify the actual measurement. A timer interrupt
    # can advance the foreground poll clock between sampling and transmission.
    src = change(src, 'a.right_signed_permille, (unsigned long)now);',
                 'a.right_signed_permille, (unsigned long)speed.loop.window_ms);')
    src = change(src,'    ++reports69;', '''    /* DRIVE t_ms identifies the encoder window, not UART send time. */
    ++reports69;''')
    (w / 'stm69.inc').write_text(src)
    path = w / 'uart_mvp_protocol.c'
    src = change(path.read_text(), 'uint32_t now, int goal)', 'uint32_t now, int goal, char mode)')
    src = change(src, 'tag69 = goal;', 'tag69 = goal;\n        mode70 = mode;')
    src = change(src, '.enabled=goal!=0,', '.enabled=goal!=0, .ctl={.mode=mode},')
    src = change(src, 'const char *body = prefix69(line, &goal);', '''char mode;
    const char *body = prefix69(line, &goal, &mode);''')
    src = change(src, 'm.type == DUTY_MSG_SELECT || goal == tag69',
                 'm.type == DUTY_MSG_SELECT || (goal == tag69 && mode == mode70)')
    src = change(src, 'preview_message(&m, now, goal)', 'preview_message(&m, now, goal, mode)')
    path.write_text(src)


def esp(w):
    path = w / 'esp.c'
    src = change(path.read_text(), '    int speed_cps;', '    int speed_cps;\n    char ctl;')
    src = change(src, 'return target69(plan.speed_cps)', 'return name70(plan.ctl) && target69(plan.speed_cps)')
    src = change(src, '        if (!goal || !dp_search_valid(msg.plan))', '''        if (pv_take(&p,",ctl=OFF")) msg.plan.ctl=MODE70_OFF;
        else if (pv_take(&p,",ctl=PI")) msg.plan.ctl=MODE70_PI;
        else if (pv_take(&p,",ctl=P")) msg.plan.ctl=MODE70_P;
        else return false;
        if (!goal || !dp_search_valid(msg.plan))''')
    src = change(src, '"P,%d,%s",dp.plan.speed_cps,original',
                 '"%c,%d,%s",dp.plan.ctl,dp.plan.speed_cps,original')
    src = change(src, r''',\"updates\":%u}",preview_owner.plan.speed_cps,pv_public.corrections''',
                 r''',\"updates\":%u,\"ctl\":\"%s\"}",preview_owner.plan.speed_cps,
            pv_public.corrections,name70(preview_owner.plan.ctl)''')
    path.write_text(src)

    src = (LINK / 'esp69.inc').read_text()
    src = change(src, 'const char *p = prefix69(line, &cps);', '''char mode;
    const char *p = prefix69(line, &cps, &mode);''')
    src = change(src, 'if (cps != dp.plan.speed_cps', 'if (mode != dp.plan.ctl || cps != dp.plan.speed_cps')
    (w / 'esp69.inc').write_text(src)


def corruptions(w):
    src = (LINK / 'lanes69.inc').read_text()
    for op, anchor in [('select','select_goal'), ('start','different_start'), ('keep','keep_goal')]:
        marker = '            if (' + ('step > 1800 && ' if op == 'keep' else '') + f'CASE("{anchor}"))'
        src = change(src, marker, f'''            if (CASE("mode_{op}")) body[0] = 'O';
''' + marker)
    src = change(src, '        if (drive && !dropped) {', '''        if (drive && CASE("mode_drive")) uart[0] = 'P';
        if (result && CASE("mode_result")) uart[0] = 'P';
        if (drive && !dropped) {''')
    (w / 'lanes69.inc').write_text(src)


def build(w):
    original_page = prior.baseline(w)
    (w / 'pair').rename(w / 'control')
    prior.stm(w)
    prior.esp(w)
    prior.fixture(w)
    common(w)
    stm(w)
    esp(w)
    corruptions(w)
    modules = sorted(ESP.parent.glob('wifi_control_*.c'))
    subprocess.run([*FLAGS, '-DTMR_HOST_68', '-DHOST_SPEED69', '-I.', '-I', HERE,
                    '-I', LINK, '-I', HANDOFF, '-I', PREV, '-I', CORE/'Inc',
                    '-I', ESP.parent, 'esp.c', 'stm.c', CORE/'Src/duty_trial.c',
                    HERE/'speed70.c', *modules, '-o', 'pair'], cwd=w, check=True, timeout=45)
    return original_page


if __name__ == '__main__':
    with TemporaryDirectory(prefix='tmr70-') as temp:
        build(Path(temp))
