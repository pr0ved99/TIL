"""Ten-percent capped lifted speed trial, host HAL and in-memory UART only."""
from decimal import Decimal, ROUND_HALF_UP
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'speed_mode_candidate'))
import candidate70 as c
from check70 import legacy, Client as Client70, TAGS, table
from trace62 import decode

OUT = c.ROOT/'assets/logs/sensor_design/2026-12-17_sensor_link_72'


def inject_faults(lanes):
    # Only alter frames on the simulated wire. The receiving C parser is unchanged.
    src = lanes.read_text().replace('P,320,','P,5,320,').replace('P,300,','P,5,300,')
    src = src.replace('reports69==7U','reports69==47U').replace('reports69==7)', 'reports69==47)')
    src = c.change(src,'            ++keep_count;', """            ++keep_count;
            if (step > 5350 && CASE("late_keep_lost")) return n;""")
    src = c.change(src,'            if (CASE("mode_select"))', """            if (CASE("old_request")) mutate(body,"P,5,320,","P,320,");
            if (CASE("mode_select"))""")
    src = c.change(src, '        if (drive && !dropped) {', """        if (strstr(uart,"type=DUTY_LIFTED,") && CASE("old_reply"))
            mutate(uart,"P,5,320,","P,320,");
        if (strstr(uart,"TEL,t_ms=7301,")) {
            if (CASE("edge_47_missing")) uart[0]=0;
            if (CASE("edge_47_wrong_tick")) mutate(uart,"encoder_t_ms=7300","encoder_t_ms=7295");
            if (CASE("edge_47_wrong_arm")) mutate(uart,"encoder_arm_seq=73","encoder_arm_seq=74");
            if (CASE("edge_47_wrong_speed")) mutate(uart,"right_cps=320","right_cps=321");
            if (CASE("edge_47_wrong_pwm")) mutate(uart,"right_pwm=68","right_pwm=69");
        }
        if (drive && reports69==10) {
            if (CASE("padded")) mutate(uart,",10,DRIVE,",",010,DRIVE,");
            if (CASE("duplicate")) mutate(uart,",10,DRIVE,",",9,DRIVE,");
            if (CASE("skip")) mutate(uart,",10,DRIVE,",",11,DRIVE,");
            if (CASE("wrong_duration")) mutate(uart,"P,5,320,","P,1,320,");
        }
        if (drive && reports69==47 && CASE("extra")) mutate(uart,",47,DRIVE,",",48,DRIVE,");
        if (drive && !dropped) {""")
    lanes.write_text(src)


def build(w):
    # Extract installed source with only transport + HAL replaced, as in 70.
    with patch.object(c.verify,'page',c.offline), patch.object(c.verify.subprocess,'run') as call:
        page=c.verify.build(w)
        assert call.call_count==1
    esp=w/'esp.c'
    esp.write_text(c.change(esp.read_text(),'    else CHECK(!pv_public.proposed);',r'''    else CHECK(!pv_public.proposed);
    wifi_ws_session_t observer={.id=client->id+1U};
    char view[512];
    CHECK(pv_snapshot(&observer,view,sizeof view)>0);
    printf("OBSERVER %s\n",view);'''))
    c.prior.fixture(w)
    c.stage.corruptions(w)
    stm=w/'stm.c'
    src=stm.read_text()
    src=c.change(src, '        progress();', """        if (step==1400 && !strncmp(scenario,"offset_",7))
            s_last_tel_ms -= (uint32_t)atoi(scenario+7);
        progress();""")
    src=c.change(src,'            if (CASE("no_right")) r=0;', """            if (CASE("no_right")) r=0;
            if (CASE("late_stall") && age>4200U) r=1344U;
            if (CASE("late_estop") && age==4100U) estop=1;""")
    step=w/'step.inc'
    step.write_text(c.change(step.read_text(),'    uart_mvp_process();',"""    if (!strncmp(scenario,"edge_",5) && ms==2599U+100U*(unsigned)atoi(scenario+5)) {
        puts("TEL_EDGE");
        ++ms;
        uart_mvp_process();
        --ms;
    } else if (speed.tracking && speed.loop.window_ms != s_encoder_sample.sample_ms &&
        s_encoder_sample.sample_ms == ms && clocks68.tim3_ms == ms &&
        CASE("tick_boundary") && (reports69%2U)==0U) {
        puts("TICK_BOUNDARY");
        ++ms;
        uart_mvp_process();
        --ms;
    } else uart_mvp_process();"""))
    inject_faults(w/'lanes69.inc')
    src=c.change(src,'step<(unsigned)atoi(argv[10])','step<(unsigned)atoi(argv[10])+4000U')
    stm.write_text(src)
    assert (w/'uart_mvp_protocol.c').read_bytes() == (c.CORE/'Src/uart_mvp_protocol.c').read_bytes()
    modules = sorted(c.ESP.parent.glob('wifi_control_*.c'))
    subprocess.run([*c.FLAGS,'-I.', '-I',c.CORE/'Inc','-I',c.ESP.parent,
                    'esp.c','stm.c',c.CORE/'Src/duty_trial.c',c.CORE/'Src/speed_controller.c',
                    *modules,'-o','pair'],cwd=w,check=True,timeout=40)
    return page


class Client(Client70):
    def message(self,t,x):
        s=super().message(t,x)
        if self.case.name!='old_tab':
            s=s.replace('BV,SPEED,','BV,SPEED5,')
        return s


def outputs(lines):
    return [tuple(map(int, l.split()[1:])) for l in lines if l.startswith('OUTPUT ')]


def verify_motion(client, lines):
    case, mode = client.case, client.mode
    end = client.states[-1][1]
    assert end['phase'] == 'PASS' and end['index'] == 2
    assert end['fresh'] and all(end[k] == 0 for k in ('left','right','lc','rc'))
    assert sum(l.startswith('TX ') and 'DISARM,' in l for l in lines) == 1
    observer, = [json.loads(l[9:]) for l in lines if l.startswith('OBSERVER ')]
    stop = decode(observer['t62'])
    assert stop['counts_equal']
    writes = outputs(lines)
    assert writes[0][1:] == (case.sign*70,)*2 and writes[-1][1:] == (0,0)
    assert all(0 < case.sign*v <= 100 for row in writes[:-1] for v in row[1:])
    first, last = [int(l.split('t_ms=')[1]) for l in lines
                   if l.startswith('RX ') and 'DUTY_POINT,' in l]
    duration = 1000 if case.fixed else 5000
    assert last - first == duration and 0 < writes[-1][0]-writes[0][0] <= duration
    reports = [l for l in lines if l.startswith('RX ') and ',DRIVE,' in l]
    row = dict(test=case.name, mode=mode if not case.fixed else 'duty', goal=case.goal,
               select_ms=case.at, chunk=case.chunk, duration_ms=last-first, reports=len(reports),
               stop_pair_ms=stop['write_to_pair_ms'], verdict=end['phase'])
    if case.name=='edge_47':
        last_point = next(i for i,l in enumerate(lines) if 'DUTY_POINT,' in l and ',i=2,' in l)
        delayed = next(i for i,l in enumerate(lines) if 'TEL,t_ms=7301,' in l)
        assert last_point < delayed and writes[-1]==(6328,0,0)
    if case.fixed:
        assert not reports and not any(k in end for k in ('ctl','updates','goal'))
        assert len(writes) == 2
        return row
    assert end['ctl'] == mode and end['goal'] == case.goal and end['updates'] == len(reports) == 47
    telemetry = [dict(field.split('=') for field in l.split(',')[1:])
                 for l in lines if l.startswith('RX ') and ' TEL,' in l]
    times = [int(item['t_ms']) for item in telemetry]
    assert all(a < b for a,b in zip(times, times[1:]))
    assert lines.count('TICK_BOUNDARY') == (24 if case.name=='tick_boundary' else 0)
    assert lines.count('TEL_EDGE') == int(case.name.startswith('edge_'))
    sums = [0,0]
    for n, line in enumerate(reports,1):
        _, at, msg = line.split(' ',2)
        tag, seconds, goal, count, kind, *pairs = msg.split(',')
        assert (tag, seconds, int(goal), int(count), kind) == (TAGS[mode], '5', case.goal, n, 'DRIVE')
        data = {k:int(v) for k,v in (pair.split('=') for pair in pairs)}
        tick = data['t_ms']
        assert first + 300 <= tick < last
        if n>1:
            assert tick - previous == 100
        previous = tick
        assert data['arm'] == 73
        sample, = [r for r in telemetry if int(r['encoder_t_ms'])==tick]
        assert sample['encoder_arm_seq']=='73' and sample['encoder_valid']=='1'
        values = tuple(data[k] for k in ('lc','rc','lp','rp'))
        assert values == tuple(int(sample[k]) for k in ('left_cps','right_cps','left_pwm','right_pwm'))
        assert values[2:] == [a[1:] for a in writes if a[0]<=int(at)][-1]
        # Independent decimal calculation for the 100 ms, non-saturating PWM vectors.
        # Integral saturation at +/-10 permille is reached during the longer trials.
        for i in range(2):
            error = abs(case.goal) - case.sign*values[i]
            if mode=='PI':
                sums[i] = max(-10, min(10, sums[i] + Decimal('0.02')*error))
            p = Decimal('0.1')*error if mode!='OFF' else 0
            raw = Decimal(legacy.BASE[case.goal])/1000 + p + sums[i]
            assert values[i+2] == case.sign*int(raw.to_integral_value(rounding=ROUND_HALF_UP))
    return row


def faults():
    for case in legacy.cases():
        if case.phase!='PASS':
            yield case,'P'
            if case.name in ('release','no_right','stall','reverse','stop_tel_lost','estop_p','no_keep'):
                for m in ('PI','OFF'):
                    yield case,m
    for fault,reason in [('missing','no_speed_report'),('wrong_tick','no_speed_report'),
                         ('wrong_arm','arm_sample'),('wrong_speed','bad_tel'),('wrong_pwm','bad_tel')]:
        yield legacy.Case('edge_47_'+fault,300,phase='ABORTED',reason=reason),'OFF'
    yield legacy.Case('old_tab',phase='IDLE'),'P'
    for m in (None, '', 'PID', 'P,kp=500', 'p'):
        yield legacy.Case('invalid_mode',phase='IDLE'),m
    for layer in ('select','start','keep','drive','result'):
        reason = 'stm_rejected' if layer in ('start','keep') else 'speed_tag'
        yield legacy.Case('mode_'+layer,phase='ABORTED',reason=reason),'PI'
    for name in ('old_reply','padded','duplicate','skip','extra','wrong_duration','old_request'):
        reason = 'stm_rejected' if name=='old_request' else 'speed_tag'
        yield legacy.Case(name, phase='ABORTED',reason=reason),'P'
    for m in TAGS:
        yield legacy.Case('late_stall',phase='ABORTED',reason='stopped'),m
        yield legacy.Case('late_estop',phase='UNCONFIRMED',reason='stm_rejected'),m
        yield legacy.Case('late_keep_lost',phase='ABORTED',reason='ack_timeout'),m


def verify_fault(w,case,mode):
    cli=Client(case,mode)
    lines=cli.run(w)
    end=cli.states[-1][1]
    assert end['reason']==case.reason, (case,mode,end)
    writes=outputs(lines)
    assert not writes or writes[-1][1:]==(0,0)
    if case.phase=='IDLE':
        assert end['phase']=='READY' and not writes
        assert not any(l.startswith('TX ') for l in lines)
        assert any(l.startswith('ACK ') and not json.loads(l[4:])['accepted'] for l in lines)
    else:
        assert end['phase']==case.phase
        assert sum(l.startswith('TX ') and 'DISARM,' in l for l in lines)==1
        if case.name in ('old_request','old_reply','mode_select','mode_start'):
            assert not writes
            if case.name!='mode_start':
                assert not any(' ARM,' in l for l in lines)
        if case.name.startswith('edge_47_'):
            assert end['updates']==47 and end['index']==2 and writes[-1]==(6328,0,0)
            assert not any(l.startswith('TX ') and 'DUTY_KEEP' in l and int(l.split()[1])>6328 for l in lines)
        if case.name.startswith('late_'):
            assert 3700 < writes[-1][0]-writes[0][0] < 4800
        if case.phase=='ABORTED':
            assert end['fresh'] and all(end[k]==0 for k in ('lc','rc','left','right'))
    return dict(test=case.name, mode=repr(mode), phase=end['phase'], reason=end['reason'],
                reports=end.get('updates',0), started=bool(writes), final_pwm_zero=True)


def checks(w, out):
    def run(case,m):
        client=Client(case,m)
        return verify_motion(client,client.run(w))

    normal=[run(legacy.Case(name,goal,at,chunk),mode)
            for mode,goal,chunk in product(TAGS,legacy.BASE,(64,8))
            for name,at in [('change',860)]+[('steady',at) for at in range(860,1101,60)]]
    normal.extend(run(legacy.Case('fixed',goal),'P') for goal in (-70,70))
    timings=[run(legacy.Case(f'edge_{i}',goal),mode)
             for mode,goal,i in product(TAGS,(300,-300),range(1,48))]
    timings.extend(run(legacy.Case(name,300),mode) for mode in TAGS
                   for name in ['tick_boundary']+[f'offset_{i}' for i in (0,1,4,5,10,15,20,35,50,65,80,90,99)])
    errors = [verify_fault(w,case,mode) for case,mode in faults()]
    for name,rows in [('normal',normal), ('timing',timings), ('faults',errors)]:
        table(out,name,rows)
        print(name,len(rows),'OK')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        build(work)
        checks(work,OUT)
