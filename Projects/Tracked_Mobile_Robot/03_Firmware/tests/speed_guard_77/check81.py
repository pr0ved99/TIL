"""SENSOR-LINK-81. Host-only candidate. No serial, network, build or flash on the boards."""
import argparse
import csv
import json
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import check79 as old
import replay80 as replay
from check77 import STM, ESP, HDR, Client, c, legacy, outputs, test, build

OUT = old.OUT.with_name('2026-12-17_sensor_link_81')
FIELD = '    control70_t ctl;'
ADD = '''    uint32_t waiting_keep;
    bool held;'''
BEGIN = 'static bool apply68('
END = 'static bool preview_message('
BLOCK = r'''/* Match only the incomplete KEEP for this run. This never renews permission. */
static bool keep_prefix81(void)
{
    if (s_line_len < 2U || ring_buffer_available(&s_rx_rb) || preview.seq == UINT32_MAX)
        return false;
    char expected[56];
    int n = snprintf(expected, sizeof expected, "%c,5,%d,DUTY_KEEP,seq=%lu,arm=%lu",
                     mode70, tag69, (unsigned long)preview.seq + 1UL,
                     (unsigned long)preview.arm);
    return n > 0 && (size_t)n < sizeof expected && s_line_len <= (size_t)n &&
           !memcmp(s_line, expected, s_line_len);
}

static bool apply68(duty_trial_t next, speed68_t proposed, uint32_t now)
{
    const int16_t left = expected68(&next, &proposed, 0);
    const int16_t right = expected68(&next, &proposed, 1);
    const bool changed = left != expected68(&preview.trial, &speed, 0) ||
                         right != expected68(&preview.trial, &speed, 1);
    const bool pending = s_line_len || ring_buffer_available(&s_rx_rb);
    if (!left && !right) {
        if (changed) motor_output_stop_all();
    } else {
        if (speed.waiting_keep) {
            if (now - speed.loop.window_ms > 5U ||
                (preview.seq != speed.waiting_keep && !keep_prefix81())) {
                bench_fault(DUTY_RX_UPDATE, 0U, now);
                return false;
            }
            if (preview.seq == speed.waiting_keep) proposed.waiting_keep = 0U;
        }
        const bool update = speed.tracking && proposed.tracking &&
                            proposed.loop.result.status == P67_COMPUTED;
        if (update) proposed.held = false;
        if (pending && (changed || proposed.tracking != speed.tracking)) {
            if (!update || !reports69 || mode70 == MODE70_OFF || speed.held ||
                now - proposed.loop.window_ms > 5U || !keep_prefix81()) {
                duty_reason_t reason = DUTY_RX_START;
                if (proposed.tracking != speed.tracking) reason = DUTY_RX_ATTACH;
                else if (speed.tracking) reason = DUTY_RX_UPDATE;
                bench_fault(reason, 0U, now);
                return false;
            }
            /* Advance the sample, keep the applied pair and freeze I. */
            proposed.loop.result.pm[0] = speed.loop.result.pm[0];
            proposed.loop.result.pm[1] = speed.loop.result.pm[1];
            proposed.ctl = speed.ctl;
            proposed.waiting_keep = preview.seq + 1U;
            proposed.held = true;
        } else if (changed && (left < -100 || left > 100 || right < -100 || right > 100 ||
                   !preview_live(HAL_GetTick()) || motor_output_set_signed(left, right) != HAL_OK)) {
            bench_fault(DUTY_OUTPUT, 0U, now);
            return false;
        }
    }
    if (pending && next.phase == DUTY_DONE) return false;
    preview.trial = next;
    speed = proposed;
    if (!preview_live(HAL_GetTick())) {
        preview_close();
        return false;
    }
    return true;
}'''


def proposal():
    src = old.source(True)
    stm = src[STM]
    start, end = stm.index(BEGIN), stm.index(END)
    assert stm[:start].count('\n') == 1271 and stm[:end].count('\n') == 1304
    src[STM] = c.change(stm[:start], FIELD, FIELD+'\n'+ADD) + BLOCK + '\n' + stm[end:]
    return src


def digests(src):
    return {p.name: hashlib.sha256(code.encode()).hexdigest() for p, code in src.items()}


def candidate(installed=False):
    wanted = OUT/'expected.json'
    if installed:
        src = {p: p.read_text() for p in (STM, ESP, HDR)}
        # Allow the single blank line between apply68 and preview_message
        # in the saved file. Compile and record the original, unmodified text.
        reviewed = src[STM].replace(BLOCK+'\n\n'+END, BLOCK+'\n'+END, 1)
        assert digests({**src, STM: reviewed}) == json.loads(wanted.read_text()), (
            'Saved source differs from reviewed code')
    else:
        src = proposal()
    return src


def fixture(w, src):
    with patch.object(replay, 'source', lambda _: src):
        replay.setup(w)


def regress(src,out):
    with TemporaryDirectory() as tmp:
        w = Path(tmp)
        page = build(w, src)
        old.release_probe(w, out)
        old.regress(w, page, out)
    with TemporaryDirectory() as tmp:
        w = Path(tmp)
        build(w, src)
        old.schedule(w)
        old.sweep(w, out)
    for p in (old.OUT/'installed').glob('*.csv'):
        assert (out/p.name).read_bytes() == p.read_bytes(), p.name
    print('All nine regression tables match the saved 79 results.')


def instrument(w):
    # Inject only into the PC harness, never into the board controller code.
    host = w/'stm.c'
    raw = host.read_text()
    anchor = '        unsigned take=available(&to_stm);'
    raw = c.change(raw,anchor,anchor+r'''
        if (step==3197U && take && strstr(scenario,"_wrong")) {
            to_stm.data[0]='X';
        }
        if (strstr(scenario,"_one")) {
            if (step==3197U) take=1U;
            if (step==3198U) take=0;
        }
        if (step==3197U && strstr(scenario,"_badseq")) to_stm.data[22]='9';
        if (step==3199U && strstr(scenario,"_badarm")) to_stm.data[to_stm.length-2]='9';
        if (step==3199U && strstr(scenario,"_break")) to_stm.data[to_stm.offset]='X';
        if (step>=3199U && step<=3205U && strstr(scenario,"_late")) take=0;
        if (step>=3199U && step<3203U && strstr(scenario,"_limit")) take=0;
        if (step==3199U && strstr(scenario,"_cancel")) feed("\x18\nDISARM,seq=1135672566\n");
        if (step==3199U && strstr(scenario,"_estop")) estop=1;
        if (step==3199U && strstr(scenario,"_uart")) uart_mvp_on_uart_error(&huart1);
        if (step==3199U && strstr(scenario,"_expiry")) s_last_cmd_ms=HAL_GetTick()-300U;
        if (step==3298U && strstr(scenario,"_twice")) {
            char p[16];
            snprintf(p,sizeof p,"%c,5,320,DUTY_",mode70);
            feed(p);
        }
        if (step==3199U && strstr(scenario,"_tail")) {
            to_stm.length=0;
            to_stm.offset=0;
            take=0;
        }''')
    anchor = '        #include "step.inc"'
    raw = c.change(raw,anchor,anchor+r'''
        if (step==3098U || step==3198U || step==3298U || (step>=3199U && step<=3204U))
            printf("SAMPLE81 %u %u %u %u %u %ld %ld %d %d %u %u\n",step,
                   (unsigned)preview.seq,(unsigned)s_last_cmd_ms,
                   (unsigned)speed.waiting_keep,(unsigned)speed.held,
                   (long)speed.ctl.integral[0],(long)speed.ctl.integral[1],
                   speed.loop.result.pm[0],speed.loop.result.pm[1],
                   (unsigned)speed.loop.window_ms,(unsigned)reports69);''')
    anchor = '            if (CASE("change") && age>500) {'
    raw = c.change(raw,anchor,'''            if (strstr(scenario,"_pierror") && step>=3098U) {
                unsigned frac=step<3198U ? step-3098U : 100U;
                l-=frac/100U;
                r+=11U*frac/100U;
            }
''' + anchor)
    host.write_text(raw)
    old.compile_pair(w)


class Release(Client):
    def message(self, t, x):
        msg = super().message(t, x)
        if t == 3200:
            assert x['phase']=='RUNNING'
            self.released=True
            return (f'BV,RELEASE,b={x["boot"]},s={x["session"]},'
                    f'q={len(self.requests)+1},sel={x["sel"]}')
        return msg



def samples(lines):
    # seq, last_cmd_ms, waiting_keep, held, integral[2], PWM[2], window, reports
    return {int(l.split()[1]): tuple(map(int, l.split()[2:]))
            for l in lines if l.startswith('SAMPLE81 ')}


def drive(lines, report):
    row, = [l for l in lines if l.startswith('RX ') and f',{report},DRIVE,' in l]
    cols = dict(x.split('=') for x in row.split('DRIVE,')[1].split(','))
    return tuple(int(cols[k]) for k in ('lc','rc','lp','rp','t_ms'))


def verify_run(w, name, mode, goal, held):
    cli = Client(legacy.Case(name, goal, chunk=64), mode)
    lines = cli.run(w)
    end = cli.states[-1][1]
    writes = outputs(lines)
    assert (end['phase'], end['reason'], end['ctl'], end['goal']) == ('PASS', '', mode, goal)
    assert (end['index'], end['updates']) == (2, 47)
    assert end['fresh'] and not any(end[k] for k in ('lc','rc','left','right'))
    edges = [int(l.split('t_ms=')[1]) for l in lines if l.startswith('RX ') and 'DUTY_POINT,' in l]
    assert len(edges) == 2 and edges[1]-edges[0] == 5000
    assert writes[-1][1:] == (0,0) and 0 < writes[-1][0]-writes[0][0] <= 5000
    assert (writes[0][0],writes[-1][0]) == (1340,6338), (name,writes[0],writes[-1])
    assert len(old.times(lines,'DISARM,')) == 1
    assert all(0 < v*cli.case.sign <= 100 for t,l,r in writes[:-1] for v in (l,r))
    states = samples(lines)
    a, b, d = (states[t] for t in (3098,3198,3298))
    assert (a[-1], b[-1], d[-1]) == (15,16,17)
    assert (a[3],b[3],d[3]) == (0,int(held),0)
    assert b[-2]-a[-2] == d[-2]-b[-2] == 100
    for k, z in enumerate((a,b,d), 15):
        report = drive(lines,k)
        assert report[2:] == z[6:9]
    if held:
        assert a[:2] == b[:2] and b[2] == a[0]+1
        assert b[4:8] == a[4:8]   # actual PWM and integrator frozen
        assert d[2] == 0 and d[0] >= b[2]
        assert all(t < 3198 or t >= 3298 for t,l,r in writes)
        assert any(f'ACK,seq={b[2]},type=DUTY_KEEP' in s for s in lines)
        if name.endswith('_limit'):
            assert states[3202][2] == b[2] and states[3203][2] == 0
    if name.endswith('_pierror'):
        assert b[4:6] == ((-2000000,10000000) if held else (-1800000,9800000))
    if 'flat' in name and mode == 'PI':
        assert a[4:6] == (-6600000,10000000)
        assert b[4:6] == ((-6600000,10000000) if held else (-7400000,10000000))
        assert d[4:6] == ((-7400000,10000000) if held else (-8200000,10000000))
    if 'flat' not in name and 'pierror' not in name and goal == 320:
        assert drive(lines,16)[:2] == (320,220)
        if mode == 'P':
            assert a[6:8] == (65,74)
            assert b[6:8] == ((65,74) if held else (70,80))
            assert d[6:8] == (70,75)
    return dict(case=name, mode=mode, goal=goal, held_at_16=held,
                pwm15=a[6:8], pwm16=b[6:8], pwm17=d[6:8],
                integral15=a[4:6], integral16=b[4:6], reports=end['updates'],
                point_ms=edges[1]-edges[0], pwm_ms=writes[-1][0]-writes[0][0], phase=end['phase'], final_zero=True)


def replay_runs(w, out):
    rows=[]
    with (replay.HERE/'replay.csv').open() as f:
        baseline = list(csv.DictReader(f))
    assert len(baseline) == 26 and sum(r['reason']=='rx_update' for r in baseline)==8
    for mode in ('P','PI','OFF'):
        for row in baseline:
            suffix = 'w'+row['resume_ms'] if row['resume_ms'] else 'd'+row['wire_delay_ms']
            name = 'period_1008_'+suffix+('_flat' if row['input']=='synthetic' else '')
            # Synthetic 360/260 is constant. P stays at 66/76, while
            # PI continues to integrate the persistent left speed error.
            changes = mode=='PI' or (mode=='P' and row['input']=='encoder')
            held = changes and int(row['partial'])>0
            rows.append(verify_run(w,name,mode,320,held))
    test.table(out,'replay81',rows)
    rows = [verify_run(w,'period_1008_d24',mode,g,True)
            for mode in ('P','PI') for g in (280,300,-280,-300,-320)]
    for delay in (0,24):
        rows.append(verify_run(w,f'period_1008_d{delay}_pierror','PI',320,delay==24))
    for mode in ('P','PI'):
        rows.append(verify_run(w,'period_1008_d24_limit',mode,320,True))
    test.table(out,'limits81',rows)
    print('Replayed 26 timings per mode, 14 extra checks including I freeze and +5 ms')


def fault_runs(w,out):
    # Inject board-level faults independently of the browser request.
    # A physical E-stop is latched and cannot provide a normal quiet pair.
    faults = {
        'wrong': (3198,'rx_update'), 'one': (3198,'rx_update'),
        'badseq': (3198,'rx_update'), 'break': (3199,'rx_update'),
        'badarm': (3201,'stm_rejected'), 'cancel': (3199,'speed_tag'),
        'estop': (3199,'stm_rejected'), 'uart': (3199,'stm_rejected'),
        'expiry': (3199,'stm_rejected'), 'twice': (3298,'rx_update'),
        'tail': (3204,'rx_update'), 'late': (3204,'rx_update'),
        'release': (3203,'released')
    }
    rows=[]
    for mode in ('P','PI'):
        for action,(stop,why) in faults.items():
            phase = 'UNCONFIRMED' if action=='estop' else 'ABORTED'
            prefix = 'period_1008_w3195_' if action=='release' else 'period_1008_d24_'
            cls = Release if action=='release' else Client
            cli=cls(legacy.Case(prefix+action,320,chunk=64,phase=phase),mode)
            lines=cli.run(w)
            end=cli.states[-1][1]
            final=outputs(lines)[-1]
            assert final == (stop,0,0), (action, final)
            assert (end['phase'],end['reason']) == (phase,why)
            s=samples(lines)
            assert s[3198][3] == int(stop>3198)
            if action=='release':
                assert old.times(lines,'DISARM,') == [3202]
            if action in ('tail','late'):
                assert s[3203][:2] == s[3098][:2] and s[3203][2] != 0
                assert s[3204][2:8] == (0,)*6
            rows.append(dict(mode=mode,case=action,phase=phase,reason=why,
                             reports=end['updates'],zero_ms=stop,final_pwm=final[1:]))
    test.table(out,'faults81',rows)
    print('26 stop and rejection cases verified')


def main():
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    parser=argparse.ArgumentParser()
    parser.add_argument('--installed',action='store_true')
    args=parser.parse_args()
    out=OUT/'installed' if args.installed else OUT
    out.mkdir(exist_ok=True,parents=True)
    src=candidate(args.installed)
    with TemporaryDirectory() as tmp:
        w=Path(tmp)
        fixture(w,src)
        instrument(w)
        replay_runs(w,out)
        fault_runs(w,out)
    regress(src,out)
    (out/'expected.json').write_text(json.dumps(digests(src),indent=2)+'\n')
    print('Host only, 1781 previous cases + 118 targeted checks',out)


if __name__ == '__main__':
    main()
