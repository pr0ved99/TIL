"""SENSOR-LINK 68. Assemble the PC-only variant in a disposable directory."""
import argparse
import csv
from pathlib import Path
from textwrap import indent
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PREV = HERE.parent / 'speed_control_candidate'
OUT = HERE.parents[2] / 'assets/logs/sensor_design/2026-12-17_sensor_link_68'
sys.path.insert(0, str(HERE.parent / 'duty_bench_candidate'))
from verify import make_stm, change, CORE, FLAGS


def prepare(w, *, original=False, order_fix=True):
    # Reuse the existing mock HAL, callbacks, startup and foreground loop. Stop
    # before the ESP simulator. This process injects UART bytes from host68.c.
    host, _ = make_stm(w).split('/* PC only. One process per run.', 1)
    for module in ('uart_mvp_protocol.c', 'motor_output.c', 'encoder_speed.c',
                   'uart_frame_parser.c', 'ring_buffer.c'):
        assert (w / module).read_bytes() == (CORE / 'Src' / module).read_bytes()
    host = change(host, 'static unsigned compare[2];',
                  'static unsigned compare[2], writes68[2];')
    host = change(host, '(compare[(c)-1]=(v))',
                  '((void)((v) ? ++writes68[(c)-1] : 0U), compare[(c)-1]=(v))')
    if original:
        # Unmodified UART logic as control. Timestamp taps feed the logger only.
        host = change(host, '#include "functions.inc"', '#include "state68.inc"\n#include "functions.inc"')
    (w / 'host.c').write_text(host + '\n#include "host68.c"\n')
    fn = w / 'functions.inc'
    anchor = '    uart_mvp_set_encoder_sample(\n'
    fn.write_text(change(fn.read_text(), anchor, '''
    stamp68(now_ms, s_encoder_tim3.last_sample_ms, s_encoder_tim5.last_sample_ms);
''' + anchor))

    step = w / 'step.inc'
    key = '    uart_mvp_process();'
    step.write_text(change(step.read_text(), key, '    faults68(elapsed);\n' + key))
    if not original:
        integrate(w / 'uart_mvp_protocol.c', order_fix)
    binary = w / 'trial'
    subprocess.run([*FLAGS, '-DTMR_HOST_68', '-I.', '-I', str(HERE), '-I', str(PREV),
                    'host.c', CORE / 'Src/duty_trial.c', PREV / 'speed_p67.c',
                    '-o', binary], cwd=w, check=True, timeout=25)
    return binary


def integrate(file, order_fix):
    code = file.read_text()
    # Keep the real ARM sequence, cancellation, input checks and command timeout.
    key = 'static void preview_close(void)\n{'
    code = change(code, key, '#include "state68.inc"\n' + key)
    code = change(code, '    duty_trial_cancel(&preview.trial);',
                  '    duty_trial_cancel(&preview.trial);\n    speed = (speed68_t){0};')
    for side in (0, 1):
        code = change(code, f'duty_output(preview.trial.plan.target,{side},preview.trial.request)',
                      f'expected68(&preview.trial, &speed, {side})')
    key = 'static bool preview_message(const duty_msg_t *m, uint32_t now)'
    code = change(code, key, '#include "handoff68.inc"\n' + key)
    key = '        if (!duty_trial_begin(&preview.trial,'
    code = change(code, key, '        if (!speed_plan_ok(m)) return false;\n' + key)
    code = change(code, '    (void)bench_update(&check, &in, now);',
                  '    speed68_t dry = speed;\n    predict68(&check, &dry, &in, now);')
    code = change(code, '    const int16_t value=bench_update(&next,&in,now);', '''
    speed68_t proposed = speed;
    predict68(&next, &proposed, &in, now);
    const int16_t value = next.request;''')

    # A KEEP dry-run may predict DONE at the same tick as the final poll.
    # Acknowledge that valid KEEP, leave the actual completion to the RX drain.
    key = '    if (check.phase == DUTY_ABORT || check.phase == DUTY_DONE) {'
    if order_fix:
        code = change(code, key, '    if (check.phase == DUTY_ABORT || (!speed.enabled && check.phase == DUTY_DONE)) {')
    # One commit per poll. Keep the old point indices for phase changes only.
    # Both paths still use the original quiet handshake and completion checks.
    start = code.index('    /* An unfinished line can be a stop.')
    point = code.index('        quiet_sent=quiet_echoed=false;', start)
    legacy = code[start:point] + '    } else preview.trial=next;\n'
    code = code[:start] + '''    if (speed.enabled) {
        if (!apply68(next, proposed, now)) return;
    } else {
''' + indent(legacy, '    ') + '''
    }
    if (value!=old) {
''' + change(code[point:], '''    } else {
        preview.trial=next;
    }
    /* Both tracks''', '''    }
    /* Both tracks''')
    file.write_text(code)


# Expected time of zero (0 = never enabled), close, DUTY_ABORT code, side bits.
# Times are relative to the end of simulated startup. No need to sleep.
TRIPS = {
    'wrong_grant': (0, 100, 0, 0), 'single': (0, 100, 0, 0), 'range': (0, 100, 0, 0),
    'apply_error': (0, 500, 6, 0),
    'no_left': (1000, 1000, 9, 1), 'no_right': (1000, 1000, 9, 2),
    'before_skew': (695, 695, 4, 0), 'bad_cps': (900, 900, 4, 0),
    'backward': (850, 850, 8, 0), 'gap21': (871, 871, 5, 0),
    'partial': (800, 800, 2, 0), 'pending_end': (1500, 1501, 0, 0),
    'release_done': (1595, 2095, 0, 0), 'missing_echo': (1500, 1995, 2, 0),
    'timeout_start': (600, 600, 0, 0), 'timeout_p': (1100, 1100, 0, 0),
    'lease300': (1100, 1100, 0, 0),
    **{case: (850, 850, 4, 0) for case in ('skew', 'missing_snapshot', 'untrusted')},
    **{case: (900, 900, 10, 0) for case in ('stall_left', 'stall_right')},
    **{case: (850, 850, 2, 0) for case in ('zero', 'flip')},
    **{case: (850, 850, 0, 0) for case in
       ('wrong_arm', 'stale_keep', 'uart', 'cancel', 'bad_left', 'bad_right')},
    **{f'{kind}_{phase}': (at, at, 0, 0) for kind in ('release', 'estop')
       for phase, at in [('start', 600), ('attach', 700), ('correct', 800), ('p', 850)]}
}
EXTRA = ('wrap', 'late_start', 'change', 'lease299', 'gap20', 'cap')
SUMMARY = ('first_ms', 'attach_ms', 'correction_ms', 'zero_ms', 'closed_ms', 'updates',
           'result_frames', 'abort_code', 'sides', 'phase', 'robot_reason', 'points', 'result_ms')
TRACE = ('event', 'ms', 'sample_ms', 'cps_left', 'cps_right', 'pm_left', 'pm_right',
         'compare_left', 'compare_right', 'point')


def run(binary, case, direction, offset):
    proc = subprocess.run([binary, case, str(direction), str(offset)],
                          capture_output=True, text=True, timeout=5)
    assert proc.returncode == 0, (case, direction, offset, proc.stderr)
    *events, end = csv.reader(proc.stdout.splitlines())
    assert end[0] == 'END'
    info = dict(zip(SUMMARY, map(int, end[1:]), strict=True))
    trace = [dict(zip(TRACE, [e[0], *map(int, e[1:])], strict=True)) for e in events]
    assert trace[-1]['event'] == 'closed'
    assert trace[-1]['pm_left'] == trace[-1]['pm_right'] == 0
    for e in trace:
        if e['event'] == 'correct':
            assert e['ms'] == e['sample_ms']
            changed = case == 'change' and e['ms'] >= 900
            cps = (360, 260) if changed else (300, 320)
            capped = case == 'cap' and e['ms'] >= 900
            if capped:
                cps = (10, 320)
            assert (e['cps_left'], e['cps_right']) == tuple(x*direction for x in cps)
            if direction == 1:
                expected = (66, 76) if changed else (72, 70)
            else:
                expected = (-69, -79) if changed else (-75, -73)
            if capped:
                expected = (100 * direction, expected[1])
            assert (e['pm_left'], e['pm_right']) == expected
    return info, trace


def verify(case, offset, info, *, baseline=False):
    start = 500 + offset
    result = info['result_frames']
    first = info['first_ms']
    zero = info['zero_ms']
    closed = info['closed_ms']
    if result:
        assert closed <= info['result_ms'] <= closed+10
    else:
        assert not info['result_ms']
    assert info['robot_reason'] == (4 if case.startswith('estop_') else
                                    3 if case in ('lease300', 'timeout_start', 'timeout_p') else 2)
    if case in TRIPS:
        assert (zero, closed, info['abort_code'], info['sides']) == TRIPS[case]
        assert info['phase'] == 4 and result == 0
        assert first == (start if zero else 0)
        assert info['points'] == (0 if not first else 2 if zero == start+1000 else 1)
    else:
        assert first == start and zero - first == 1000 and info['points'] == 2
        assert closed >= zero+400 and info['abort_code'] == 0
        # The control reproduces lost DONE when a KEEP falls on the final tick.
        missing = baseline and offset == 95
        assert (result, info['phase']) == ((0, 4) if missing else (1, 3))
    if case in ('legacy', 'no_left', 'no_right') or not first:
        assert info['attach_ms'] == info['correction_ms'] == info['updates'] == 0
        return
    attach = 900 if case == 'late_start' else 800 if offset else 700
    assert info['attach_ms'] == (attach if zero > attach else 0)
    assert info['correction_ms'] == (attach+100 if zero > attach+100 else 0)
    assert info['updates'] == max(0, (zero-attach-1)//100)


def write_csv(path, rows):
    with path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main(out):
    if not __debug__:
        raise RuntimeError('Assertions required')
    results, traces = [], []
    with TemporaryDirectory() as root:
        def build(name, **options):
            tmp = Path(root) / name
            tmp.mkdir()
            return prepare(tmp, **options)

        control = build('control', original=True)
        prior = build('prior', order_fix=False)
        candidate = build('candidate')

        def check(variant, binary, case, direction, offset, baseline=False):
            key = dict(variant=variant, case=case, direction=direction, offset_ms=offset)
            info, trace = run(binary, case, direction, offset)
            try:
                verify(case, offset, info, baseline=baseline)
            except AssertionError as error:
                raise AssertionError((key, info)) from error
            results.append({**key, **info})
            if case in ('change', 'cap') or (case in ('legacy', 'normal') and offset in (0, 95)):
                traces.extend({**key, **e} for e in trace)
            return info, trace

        for direction in (1, -1):
            for offset in range(0, 100, 5):
                old = check('original', control, 'legacy', direction, offset, True)
                disabled = check('disabled', candidate, 'legacy', direction, offset, True)
                assert disabled == old
                before, events = check('before_order_fix', prior, 'normal', direction, offset, True)
                after, fixed = check('candidate', candidate, 'normal', direction, offset)
                assert events == fixed  # No movement or timing change from the ordering fix.
                assert {k for k in SUMMARY if before[k] != after[k]} == (
                    {'result_frames', 'phase', 'result_ms'} if offset == 95 else set())
            for case in (*EXTRA, *TRIPS):
                check('candidate', candidate, case, direction, 95 if case == 'release_done' else 0)

    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / 'cases.csv', results)
    write_csv(out / 'timeline.csv', traces)
    summary = [
        'SENSOR-LINK-68 / Linux native GCC, -Wall -Werror, UBSan, synthetic counters + UART',
        f'PASS {len(results)} process runs / {sum(r["variant"] == "candidate" for r in results)} P candidate',
        'PASS 40 original vs 40 disabled comparisons, identical summaries and output events',
        'PASS 40 P before vs 40 P after order fix, identical output events including zero time',
        'Observed missing DUTY_RESULT in 2/40 original, 2/40 disabled, 2/40 P before, 0/40 P after',
        f'PASS {len(EXTRA)*2} additional successful runs and {len(TRIPS)*2} expected stops/rejections',
        'No MCU build, flash, device connection, real motor or ESP32 timing in this test.'
    ]
    (out / 'checks.txt').write_text('\n'.join(summary) + '\n', encoding='utf-8')
    print(*summary, sep='\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT)
    main(parser.parse_args().out)
