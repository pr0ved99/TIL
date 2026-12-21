"""SENSOR-LINK 168: exercise both sides of the abort protocol on the PC only."""
import csv
import os
import re
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
DATA = HERE.with_name('2026-12-21_sensor_link_167')
sys.path.insert(0, str(HERE.parents[3] / '03_Firmware/tests/ground_pi_145'))
import check145 as pivot

# Simulated STM32 ticks. 1330 is the first PWM edge in the native test.
# Only aggregate observations are recorded. These are possible trajectories,
# not measured 5 ms histories. The speed windows close at multiples of 100.
START = 1330
ON = {1: 22355, 2: 55240}
MOTION = r"""
        if (first_on && !strncmp(scenario,"trace",5)) {
            assert(first_on==1330);
            const unsigned age=step-first_on;
            unsigned a,b;
            if (CASE("trace2") || CASE("trace_no_side") || CASE("trace_bad_seq")) {
                a=age<20 ? 0 : age<520 ? 2 : 0;
                b=age<20 ? 0 : age<520 ? 5 : 1;
            } else {
                static const unsigned knots[][3]={
                    {0,0,0},{40,6,5},{70,17,13},{140,27,21},{170,29,26},
                    {240,29,29},{270,29,29},{345,27,25}
                };
                a=27; b=25;
                for (unsigned i=1;i<sizeof knots/sizeof knots[0];i++) {
                    const unsigned *lo=knots[i-1], *hi=knots[i];
                    if (age>hi[0]) continue;
                    double fraction=(double)(age-lo[0])/(hi[0]-lo[0]);
                    a=(unsigned)(lo[1]+fraction*((int)hi[1]-(int)lo[1]));
                    b=(unsigned)(lo[2]+fraction*((int)hi[2]-(int)lo[2]));
                    break;
                }
                if (CASE("trace_right")) { unsigned tmp=a; a=b; b=tmp; }
                if (CASE("trace_both")) b=a;
            }
            htim3.counter=(start3-a)&65535U;
            htim5.counter=start5-b;
        }
"""
# Test the narrowly scoped alternative only in the temporary STM32 copy.
ANCHOR = "            reject_speed(t, speed_failure(first.status));"
CANDIDATE = """
            if (first.status == SPEED_LOOP_NO_START) {
                for (unsigned i=0; i<2; ++i)
                    if (!in->cps[i]) t->fault_sides |= 1U << i;
            }"""

TRACE = r"""
    if (!strncmp(scenario,"trace",5) && step%5U==0 && step>=650 && step<=2200)
        printf("SAMPLE %u %lld %lld %d %d %d %d\n",step,
            (long long)s_encoder_sample.left_count,-(long long)s_encoder_sample.right_count,
            (int)s_left_cps,(int)s_right_cps,(int)motor_output_get_applied().left_signed_permille,
            (int)motor_output_get_applied().right_signed_permille);
"""


def build(directory, candidate):
    original = pivot.base.instrument

    def inject(w):
        original(w)
        pivot.instrument(w)
        change = pivot.test.base.c.change

        def edit(name, old, new):
            path = w / name
            path.write_text(change(path.read_text(), old, new))

        before_tx = '        if (huart1.busy && step==done) {'
        edit('stm.c', before_tx, MOTION + before_tx)
        # Negative controls. trace_gap delays only the foreground poll at handoff.
        # Encoder sampling continues as usual, so this is a synthetic separation.
        edit('step.inc', '    encoder_sample_and_publish();',
             '    if (!(CASE("late_encoder") && step>1440 && step<=1465)) encoder_sample_and_publish();')
        edit('step.inc', '    } else uart_mvp_process();',
             '    } else if (!(CASE("trace_gap") && step>1579 && step<1600)) uart_mvp_process();' + TRACE)
        # Malformed frames: independently alter side or sequence, after STM output.
        hook = '        char *site_field = strstr(uart,",site=5,");'
        edit('lanes69.inc', hook, r'''        if (CASE("trace_no_side") && strstr(uart,"DUTY_ABORT,"))
            mutate(uart,",sides=3,",",sides=0,");
        if (CASE("trace_bad_seq") && strstr(uart,"DUTY_ABORT,"))
            mutate(uart,",seq=81,",",seq=80,");
''' + hook)
        if candidate:
            edit('uart_mvp_protocol.c', ANCHOR, ANCHOR + CANDIDATE)

    with patch.object(pivot.base, 'instrument', inject):
        pivot.base.build(directory)


def run(w, name):
    case = pivot.test.Case(name, 500, phase='ABORTED', chunk=64)
    client = pivot.Pivot(case, pivot.test.MODE, 400, 5, 2100)
    client.turn = 'D'
    with patch.dict(os.environ, TMR_TEST_TURN='D'):
        lines = client.run(w)
    final = client.states[-1][1]
    assert final['phase'] == 'ABORTED' and final['fresh'] and final['updates'] == 0
    assert not any(final[k] for k in ('left', 'right', 'lc', 'rc'))
    writes = pivot.test.base.test.outputs(lines)
    assert len(writes) == 2 and tuple(writes[0]) == (START, 90, -90), writes
    assert tuple(writes[1][1:]) == (0, 0), writes
    wire, = [s.split(' ', 2)[2] for s in lines if s.startswith('RX ') and 'DUTY_ABORT,' in s]
    match = re.fullmatch(r'GDD5,400,2100,0,DUTY_ABORT,arm=(\d+),seq=(\d+),'
                         r'code=(\d+),sides=(\d+),t_ms=(\d+)', wire)
    assert match, wire
    arm, seq, code, sides, tick = map(int, match.groups())
    assert arm == 73 and tick == writes[1][0] + 1000
    assert seq == (79 if name == 'late_encoder' else 81 if name in ('trace2', 'trace_no_side') else 80)
    assert final['sides'] == (sides if final['reason'] == 'no_start' else 0)
    samples = {}
    for s in lines:
        if s.startswith('SAMPLE '):
            time, *values = map(int, s.split()[1:])
            samples[time] = values
    checked = 0
    if name in ('trace1', 'trace2', 'trace_gap'):
        sid = 2 if name == 'trace2' else 1
        with (DATA/'timeline.csv').open() as f:
            for row in csv.DictReader(f):
                if int(row['session']) != sid:
                    continue
                step = int(row['encoder_ms']) - ON[sid] + START
                real = [int(row[key]) for key in ('left', 'right', 'cps_L', 'cps_R', 'pwm_L', 'pwm_R')]
                assert samples[step] == real, (name,step,samples[step],real)
                checked += 1
        assert checked == {1: 14, 2: 16}[sid]
    if name == 'trace1':
        assert samples[1500][:4] == [29, 26, 120, -130]
        assert samples[1600][:4] == [29, 29, 0, -30]
    return dict(case=name, code=code, sides=sides, reason=final['reason'], updates=final['updates'],
                pwm_off_ms=writes[1][0]-START, observed_rows_matched=checked, wire=wire), writes


# Case -> reason code, initial mask, mask with candidate, elapsed ms at output off.
CASES = {
    'trace1':      (9, 0, 1, 270),
    'trace2':      (9, 3, 3, 500),
    'trace_right': (9, 0, 2, 270),
    'trace_both':  (9, 0, 3, 270),
    'trace_no_side': (9, 0, 0, 500),
    'trace_bad_seq': (9, 3, 3, 500),
    'late_encoder':  (4, 0, 0, 131),
    'trace_gap':     (5, 0, 0, 270),
}


def main():
    if not __debug__:
        raise RuntimeError('Run without -O so the firmware checks are active')
    outputs = []
    baseline = {}
    for candidate in (False, True):
        variant = 'candidate' if candidate else 'baseline'
        with TemporaryDirectory() as tmp:
            w = Path(tmp)
            build(w, candidate)
            for name, (code, before, after, off) in CASES.items():
                row, writes = run(w, name)
                sides = after if candidate else before
                valid = code == 9 and sides and name != 'trace_bad_seq'
                assert row['reason'] == ('no_start' if valid else 'invalid_abort'), row
                assert (row['code'], row['sides'], row['pwm_off_ms']) == (code, sides, off), row
                if not candidate:
                    baseline[name] = (row, writes)
                else:
                    old, old_writes = baseline[name]
                    assert writes == old_writes
                    assert row['wire'] == old['wire'].replace(f'sides={before},', f'sides={after},')
                outputs.append(dict(variant=variant, **row))
            # Reuse the signed PI success and reverse-direction controls.
            for turn in ('A', 'D'):
                pivot.run(w, turn, 'match400')
                pivot.run(w, turn, 'wrong_right_track', 'ABORTED', 'reverse')
    with (HERE / 'results.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(outputs[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(outputs)
    print('PASS: 2 variants x (8 abort scenarios + 4 pivot controls)')


if __name__ == '__main__':
    main()
