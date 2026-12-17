"""SENSOR-LINK-87. Generate a reviewed STM32 candidate only in PC memory.
No firmware writes, device I/O, flash, or network access."""
import csv
import json
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import check85 as saved
import replay86 as hw
from check85 import STM, ESP, HDR, HEADER, MAIN, old, prev, legacy, Client, diag, c, test

OUT = hw.OUT.with_name('2026-12-17_sensor_link_87')

SLOT = '''    uint32_t waiting_keep;
    bool held, keep_ready;
    p67_result_t pending_output;
    control70_t pending_ctl;
    encoder_sample_t window_sample;'''

LOGIC = r'''/* A partial line can veto a write. It can never authorize one. */
static const char *keep_prefix87(unsigned queued)
{
    if (preview.seq == UINT32_MAX) return "seq_limit";
    char expected[56];
    int n = snprintf(expected, sizeof expected, "%c,5,%d,DUTY_KEEP,seq=%lu,arm=%lu\n",
                     mode70, tag69, (unsigned long)preview.seq + 1UL,
                     (unsigned long)preview.arm);
    if (n <= 0 || (size_t)n >= sizeof expected || s_line_len + queued > (size_t)n ||
        memcmp(s_line, expected, s_line_len)) return "prefix";
    /* The ISR only appends. Leave all bytes for the normal parser. */
    unsigned tail = s_rx_rb.tail;
    for (unsigned i = 0; i < queued; ++i) {
        if (s_rx_rb.buffer[(tail + i) % RING_BUFFER_SIZE] !=
            (uint8_t)expected[s_line_len + i]) return "prefix";
    }
    return NULL;
}

/* A single slot belongs to the current 100 ms encoder window. While the
 * next KEEP is incomplete, advance the window but not PWM or the integrator. */
static bool apply68(duty_trial_t next, speed68_t proposed, uint32_t now, bool *retry_rx)
{
    bool update = speed.tracking && proposed.tracking &&
                  proposed.loop.result.status == P67_COMPUTED;
    if (update) proposed.window_sample = s_encoder_sample;
    if (speed.waiting_keep && proposed.tracking &&
        (speed.loop.last.cps[0] != s_left_cps || speed.loop.last.cps[1] != s_right_cps)) {
        bench_fault(DUTY_SAMPLE, 0U, now);
        return false;
    }
    if (proposed.tracking && (update || speed.waiting_keep)) {
        unsigned queued = ring_buffer_available(&s_rx_rb);
        uint32_t age = HAL_GetTick() - proposed.loop.window_ms;
        if (speed.waiting_keep || queued || s_line_len) {
            if (age > 5U || (speed.waiting_keep && update))
                return rx_abort83(now, "timeout", queued, age);
            if (queued && retry_rx) {
                *retry_rx = true;
                return false;
            }
            if (speed.keep_ready) {
                if (queued || s_line_len || !speed.waiting_keep ||
                    speed.waiting_keep != preview.seq + 1U)
                    return rx_abort83(now, "extra", queued, age);
                proposed.loop.result = speed.pending_output;
                proposed.ctl = speed.pending_ctl;
                proposed.waiting_keep = 0U;
                proposed.held = false;
            } else {
                const char *why = keep_prefix87(queued);
                if (why) return rx_abort83(now, why, queued, age);
                if (update) {
                    proposed.pending_output = proposed.loop.result;
                    proposed.pending_ctl = proposed.ctl;
                    proposed.loop.result = speed.loop.result;
                    proposed.loop.result.status = P67_HOLD;
                    proposed.ctl = speed.ctl;
                    proposed.waiting_keep = preview.seq + 1U;
                    proposed.held = true;
                }
            }
        }
    }

    const int16_t left = expected68(&next, &proposed, 0);
    const int16_t right = expected68(&next, &proposed, 1);
    const bool changed = left != expected68(&preview.trial, &speed, 0) ||
                         right != expected68(&preview.trial, &speed, 1);
    if (!left && !right) {
        if (changed) motor_output_stop_all();
        if (next.phase == DUTY_DONE && (s_line_len || ring_buffer_available(&s_rx_rb)))
            return false;
    } else if (changed || proposed.tracking != speed.tracking) {
        if (!speed.tracking && (s_line_len || ring_buffer_available(&s_rx_rb))) {
            bench_fault(proposed.tracking ? DUTY_RX_ATTACH : DUTY_RX_START, 0U, now);
            return false;
        }
        if (changed && (left < -100 || left > 100 || right < -100 || right > 100 ||
            !preview_live(HAL_GetTick()) || motor_output_set_signed(left, right) != HAL_OK)) {
            bench_fault(DUTY_OUTPUT, 0U, now);
            return false;
        }
    }
    preview.trial = next;
    speed = proposed;
    if (!preview_live(HAL_GetTick())) {
        preview_close();
        return false;
    }
    return true;
}'''

ACK = '''    /* If this KEEP completes in the control window, serialize DRIVE first.
     * Validate against the old lease above. Never acknowledge a fragment. */
    if (speed.tracking && dry.tracking &&
        (speed.waiting_keep || dry.loop.result.status == P67_COMPUTED)) {
        if (speed.keep_ready) return false;
        speed.keep_ready = true;
    } else {
        preview_ack(m->seq, "DUTY_KEEP", now);
    }
    return true;'''

REPORT = '''        report69(now);
        if (speed.keep_ready) {
            speed.keep_ready = false;
            if (!preview_live(HAL_GetTick())) {
                preview_close();
                return;
            }
            preview_ack(preview.seq + 1U, "DUTY_KEEP", now);
        }'''

TEL = '''    if((HAL_GetTick() - s_last_tel_ms) >= TEL_PERIOD_MS){
#if TMR_DUTY_BENCH_ENABLED
        if (!speed.waiting_keep) {
            bool paired = speed.tracking && speed.loop.result.status == P67_COMPUTED;
            send_tel(paired ? speed.window_sample : s_encoder_sample);
        }
#else
        send_tel(s_encoder_sample);
#endif
    }'''

def sources(installed=False):
    if installed:
        src = {p:p.read_text() for p in (STM,ESP,HDR,HEADER,MAIN)}
        assert prev.digests(src)==json.loads((OUT/'expected.json').read_text())
        return src
    src = saved.sources(True)
    s = src[STM]
    a,b=s.index('static void send_tel(void)'),s.index('static const char *parse_error_code')
    s=s[:a]+s[a:b].replace('send_tel(void)','send_tel(encoder_sample_t sample)').replace('s_encoder_sample.', 'sample.')+s[b:]
    s=c.change(s, '        s->tracking = false;', '''        s->tracking = false;
        s->waiting_keep = 0U;
        s->held = s->keep_ready = false;''')
    s=c.change(s, '    uint32_t waiting_keep;\n    bool held;', SLOT)
    a,b=s.index('/* NULL permits'),s.index('static bool preview_message(')
    s=s[:a]+LOGIC+'\n\n'+s[b:]
    s=c.change(s, '    preview_ack(m->seq, "DUTY_KEEP", now);\n    return true;', ACK)
    s=c.change(s, '        report69(now);', REPORT)
    a,b=s.index('    if((HAL_GetTick() - s_last_tel_ms)'),s.rindex('    uart_tx_poll();')
    s=s[:a]+TEL+'\n'+s[b:]
    src[STM]=s
    return src


def regression(src,out):
    with TemporaryDirectory() as tmp:
        w=Path(tmp)
        page=prev.build(w,src)
        old.release_probe(w,out)
        old.regress(w,page,out)


def sweep87(src,out):
    with TemporaryDirectory() as tmp:
        w = Path(tmp)
        prev.build(w, src)
        old.schedule(w)
        with (old.PREV.with_name('2026-12-17_sensor_link_78')/'alignment.csv').open() as f:
            previous = {(int(v['goal_cps']),int(v['poll_ms']),int(v['offset_ms'])):v
                        for v in csv.DictReader(f)}
        rows = [old.align(w,g,m,p,k,previous) for m in test.TAGS for g in (300,320)
                for p in range(9,21) for k in range(p)]
        assert len(rows)==1044 and sum(r['previous']=='ABORTED' for r in rows)==14
        test.table(out,'alignment',rows)
        print('alignment',len(rows),'max gap',max(r['max_gap_ms'] for r in rows))
        delays=[]
        for goal in (300,320):
            for mode in test.TAGS:
                for d in (0,27,28,29,30,45,46,47,48,49,50):
                    cli=Client(legacy.Case(f'wire_{d}',goal,chunk=9),mode)
                    lines=cli.run(w)
                    writes=old.confirmed(cli,lines)
                    sent=old.times(lines,'DUTY_KEEP,')[5]
                    assert sent==1668 and 1698<=writes[1][0]<=1703
                    if d in (28,29):
                        assert writes[1][0]>1698
                    delays.append(dict(goal=goal,mode=mode,delay_ms=d,keep_ms=sent,
                                      applied_ms=writes[1][0],reports=47,phase='PASS'))
        test.table(out,'wire87',delays)
        print('wire', len(delays))


def series(cli,lines):
    old.confirmed(cli, lines)
    updates = tuple(prev.drive(lines,i) for i in range(1,48))
    assert len([l for l in lines if l.startswith('RX ') and ',DRIVE,' in l]) == 47
    assert all(b[4]-a[4]==100 for a,b in zip(updates, updates[1:]))
    assert all(0<min(l,r)<=max(l,r)<=100 for _,_,l,r,_ in updates)
    return updates


def replay82(src,out):
    change=c.change
    def hook(raw, before, after):
        if before=='    preview_poll();':
            before=saved.POLL
            after='        extern void deliver82(void);\n        if (!pass) deliver82();\n'+saved.POLL
        return change(raw,before,after)
    rows=[]
    with TemporaryDirectory() as tmp:
        w=Path(tmp)
        with patch.object(c,'change',hook),patch.object(diag.real,'candidate',return_value=src):
            diag.real.setup(w)
        for run,n,edge in ((1,43,5998),(2,13,2998)):
            for tag in ('0','1','2','11','23','34','46','12','12_queue','11_late'):
                late='late' in tag
                phase='ABORTED' if late else 'PASS'
                cli=Client(legacy.Case(f'period_1008_r{run}_b{tag}',320,chunk=64,phase=phase),'P')
                lines=cli.run(w)
                end=cli.states[-1][1]
                last=prev.outputs(lines)[-1]
                if not late:
                    trace=series(cli,lines)
                    if tag=='0':
                        ref=trace
                    assert trace==ref and last==(6338,0,0)
                else:
                    assert end['reason']=='rx_update' and end['updates']==n
                    assert last==(edge+6,0,0)
                states={int(x[1]):tuple(map(int,x[2:])) for x in map(str.split,lines)
                        if x[0]=='STATE82'}
                if tag!='0':
                    assert states[edge][0]==n and states[edge][3] and states[edge][4]==1
                    assert states[edge+5][3]!=0 if late else states[edge+5][3]==0
                    assert not any(t==edge for t,_,_ in prev.outputs(lines))
                rows.append(dict(run=run,edge_ms=edge,tag=tag,phase=end['phase'],
                                 reports=end['updates'],reason=end['reason'],zero_ms=last[0]))
    test.table(out,'replay82_at87',rows)
    print('82',len(rows))


def replay84(src,out):
    with patch.object(test,'table',return_value=None):
        points=saved.capture.measured()
    assert len(points)==19
    rows=[]
    failures={'wrong':'rx_update','can':'bad_tel','estop':'bad_tel','uart':'bad_tel',
              'expiry':'bad_tel','flood':'rx_update','repeat':'rx_update','late':'rx_update'}
    with TemporaryDirectory() as tmp:
        w=Path(tmp)
        saved.instrument85(w,src,points)
        for mode in test.TAGS:
            kinds=['irq_whole','drained','irq','irq_split','irq_limit']
            kinds+=['irq_'+key for key in failures]+[f'irq_cut{i}' for i in range(1,48)]
            for kind in kinds:
                action=kind.removeprefix('irq_')
                ok=action not in failures
                phase='PASS' if ok else 'UNCONFIRMED' if action=='estop' else 'ABORTED'
                ctl=Client(legacy.Case('period_1008_d22_'+kind,320,chunk=64,phase=phase),mode)
                lines=ctl.run(w)
                end=ctl.states[-1][1]
                edges=[tuple(map(int,l.split()[1:])) for l in lines if l.startswith('EDGE85 ')]
                assert 1<=len(edges)<=2 and edges[0][-1]==15
                if len(edges)==2:
                    assert edges[1][1]==max(0,edges[0][1]-edges[0][3])
                if action.startswith('cut'):
                    n=int(action[3:])
                    assert edges[0][2:4]==(n-1,1) and edges[1][2:4]==(n,0)
                writes=prev.outputs(lines)
                s=prev.samples(lines)
                a,b=s[3098],s[3198]
                assert end['phase']==phase and end['reason']==failures.get(action,'')
                assert writes[-1][1:]==(0,0)
                moment=''
                if ok:
                    moment=3198 if action=='whole' else 3203 if action=='limit' else 3199
                    trace=series(ctl,lines)
                    if action=='whole':
                        control=trace
                        state=s[3198]
                    else:
                        assert a[:2]==b[:2] and b[2:4]==(a[0]+1,1)
                        assert a[4:8]==b[4:8] and b[-1]==15
                        assert s[moment-1][2] and not any(3198<=t<moment for t,_,_ in writes)
                    assert trace==control and writes[-1][0]==6338
                    assert s[moment][0]==a[0]+1 and s[moment][1]==state[1]+moment-3198
                    assert s[moment][2:]==state[2:] and s[moment][-1]==16
                    assert trace[15][:2]==(340,310) and trace[15][2:4]==state[6:8]
                    if mode=='PI':
                        assert state[4:6]==(-2000000,4000000)
                else:
                    assert end['updates']==15 and writes[-1][0]==(3204 if action=='late' else 3198)
                    assert not any(t>=3198 and (l or r) for t,l,r in writes)
                rows.append(dict(mode=mode,case=kind,parsed=edges[0][2],queued=edges[0][3],
                                 phase=phase,reports=end['updates'],reason=end['reason'],
                                 commit_ms=moment,zero_ms=writes[-1][0],
                                 pwm16=state[6:8] if ok else '',integral16=state[4:6] if ok else ''))
    test.table(out,'replay84_at87',rows)
    print('84',len(rows))


def replay86(src,out):
    # Place invalid input or a cancel exactly after the second drain too.
    rows=[]
    with TemporaryDirectory() as tmp:
        w=Path(tmp)
        with patch.object(diag,'usb_monitor'):
            hw.setup(w,src)
        host=w/'stm.c'
        raw=c.change(host.read_text(),'    if (strstr(scenario,"_cancel")) *rx=0x18;',r'''    if (strstr(scenario,"_cancel") ||
        (strstr(scenario,"_veto") && to_stm.offset==48U)) *rx=0x18;
    if (strstr(scenario,"_corrupt") && to_stm.offset==48U) *rx='X';''')
        anchor='        #include "step.inc"'
        raw=c.change(raw,anchor,anchor+r'''
        if (step>=5597U && step<=5604U)
            printf("SAMPLE81 %u %u %u %u %u %ld %ld %d %d %u %u\n",step,
                   (unsigned)preview.seq,(unsigned)s_last_cmd_ms,
                   (unsigned)speed.waiting_keep,(unsigned)speed.held,
                   (long)speed.ctl.integral[0],(long)speed.ctl.integral[1],
                   speed.loop.result.pm[0],speed.loop.result.pm[1],
                   (unsigned)speed.loop.window_ms,(unsigned)reports69);''')
        anchor='        unsigned take=available(&to_stm);'
        raw=c.change(raw,anchor,anchor+r'''
        if (step>=5599U && strstr(scenario,"_wait") &&
            step < 5598U+(unsigned)atoi(strstr(scenario,"_wait")+5)) take=0;''')
        host.write_text(raw)
        diag.usb_monitor(w)
        for mode in test.TAGS:
            kinds=['full','one','both','two','late','cancel','two_veto','two_corrupt']
            kinds += [f'late_wait{n}' for n in range(2,7)]
            for action in kinds:
                ok=action not in ('cancel','two_veto','two_corrupt','late_wait6')
                phase='PASS' if ok else 'ABORTED'
                cli=Client(legacy.Case('period_1008_'+action,320,chunk=64,phase=phase),mode)
                lines=cli.run(w)
                end=cli.states[-1][1]
                writes=prev.outputs(lines)
                edges=[tuple(map(int,l.split()[1:])) for l in lines if l.startswith('EDGE86 ')]
                trace=diag.trace(cli,lines)
                why=diag.fields(trace)['why'] if trace['usb_line'] else ''
                if action.startswith('two'):
                    assert edges==[(0,54,46,1,39),(1,53,47,1,39)]
                assert end['phase']==phase and writes[-1][1:]==(0,0)
                s=prev.samples(lines)
                if ok:
                    values=series(cli,lines)
                    if action=='full':
                        ref=values
                        finished=s[5598]
                    assert values==ref and writes[-1][0]==6338 and not why
                    delay=0 if action in ('full','one','both') else int(action[-1]) if '_wait' in action else 1
                    for t in range(5598,5598+delay):
                        assert s[t][:2]==s[5597][:2] and s[t][4:8]==s[5597][4:8]
                        assert s[t][-1]==39 and s[t][2:4]==(s[5597][0]+1,1)
                        assert not any(ts==t for ts,_,_ in writes)
                    assert s[5598+delay][2:]==finished[2:] and s[5598+delay][0]==finished[0]
                    assert values[39][:2]==(310,320)
                    if mode=='P':
                        assert values[39]==(310,320,71,70,6600)
                else:
                    delay=''
                    assert writes[-1][0]==(5604 if action=='late_wait6' else 5598)
                    assert end['updates']==39 and not any(t>=5598 and (l or r) for t,l,r in writes)
                    if action=='late_wait6':
                        assert why=='timeout' and diag.fields(trace)['age_ms']=='6'
                    elif action!='cancel':
                        assert why=='prefix'
                rows.append(dict(mode=mode,case=action,parsed=edges[-1][2],queued=edges[-1][3],
                                 phase=phase,reports=end['updates'],reason=end['reason'],usb_why=why,
                                 hold_ms=delay,zero_ms=writes[-1][0],
                                 pwm40=values[39][2:4] if ok else '',integral40=finished[4:6] if ok else ''))
    test.table(out,'replay86_at87',rows)
    print('86',len(rows))


def faults87(src,out):
    # Faults before, during, and at the expiry of a pending update.
    rows=[]
    cases={
        'wrong': (3198,'rx_update'), 'badseq': (3198,'rx_update'),
        'break': (3199,'rx_update'),'badarm': (3201,'stm_rejected'),
        'cancel': (3199,'speed_tag'),'estop': (3199,'bad_tel'),
        'uart': (3199,'bad_tel'),'expiry': (3199,'bad_tel'),
        'twice': (3304,'rx_update'),'tail': (3204,'rx_update'),
        'late': (3204,'rx_update'),'release': (3203,'released'),
        'one': (6338,''),'limit': (6338,''),'normal': (6338,''),
        'invalid':(3199,'invalid_abort'),'stalled':(3199,'invalid_abort'),
        'reverse':(3199,'invalid_abort'),'disarm':(3199,'speed_tag'),
        'dropped':(3199,'bad_tel'),'txfault':(3199,'ack_timeout'),
        'changed_cps':(3203,'invalid_abort')
    }
    with TemporaryDirectory() as tmp:
        w=Path(tmp)
        prev.fixture(w,src)
        step=w/'step.inc'
        anchor='    encoder_speed_log_process();'
        step.write_text(c.change(step.read_text(),anchor,anchor+r'''
    if (step==3203U && speed.waiting_keep && strstr(scenario,"_changed_cps")) ++s_left_cps;
    if (step==3199U && speed.waiting_keep) {
        if (strstr(scenario,"_invalid")) s_encoder_sample.valid=false;
        if (strstr(scenario,"_stalled")) s_left_cps=0;
        if (strstr(scenario,"_reverse")) s_right_cps=-10;
        if (strstr(scenario,"_disarm")) feed("\x18\nDISARM,seq=1135672566\n");
        if (strstr(scenario,"_dropped")) s_rx_rb.drop_count++;
        if (strstr(scenario,"_txfault")) s_tx_fault=1;
    }'''))
        prev.instrument(w)
        for mode in test.TAGS:
            for action,(stop,reason) in cases.items():
                phase='PASS' if stop==6338 else 'UNCONFIRMED' if action in ('estop','txfault') else 'ABORTED'
                prefix='period_1008_w3195_' if action=='release' else 'period_1008_d24_'
                if action=='changed_cps': prefix+='limit_'
                cls=prev.Release if action=='release' else Client
                cli=cls(legacy.Case(prefix+action,320,chunk=64,phase=phase),mode)
                lines=cli.run(w)
                writes=prev.outputs(lines)
                end=cli.states[-1][1]
                s=prev.samples(lines)
                assert writes[-1]==(stop,0,0), (action,writes[-1])
                assert end['phase']==phase and end['reason']==reason,(action,phase,end['phase'],end['reason'])
                if phase=='PASS':
                    series(cli,lines)
                else:
                    assert not any(t>=stop and (l or r) for t,l,r in writes)
                    assert end['updates']==(16 if action=='twice' else 15)
                if action=='release':
                    assert old.times(lines,'DISARM,')==[3202]
                if action in ('late','tail'):
                    assert s[3203][:2]==s[3098][:2] and s[3203][2] and s[3204][2:8]==(0,)*6
                rows.append(dict(mode=mode,case=action,phase=end['phase'],reason=end['reason'],
                                 reports=end['updates'],zero_ms=stop))
    test.table(out,'faults87',rows)
    print('faults87',len(rows))


def repeated(src,out):
    # Repeated collisions in one 5 s run. Preserve the real ESP schedule,
    # vary only transport delays of already transmitted KEEP messages.
    rows=[]
    with TemporaryDirectory() as tmp:
        w=Path(tmp)
        prev.build(w,src)
        esp=w/'esp.c'
        esp.write_text(c.change(esp.read_text(),'    s_wifi_uart_next_seq = (uint32_t)(s_stm_startup.ping_seq + 1U);',
                                '    s_wifi_uart_next_seq = 1615680110U;'))
        host=w/'stm.c'
        anchor='    q->length=n; q->offset=0; q->since=step; q->delay=delay;'
        raw=c.change(host.read_text(),anchor,anchor+r'''
    if (q==&to_stm && strstr(bytes,"DUTY_KEEP,") && step>=1658U && step<6298U &&
        !strncmp(scenario,"series_",7)) {
        unsigned until=(6298U-step)%100U;
        unsigned part=(unsigned)atoi(scenario+7);
        if (until>=part && until<=40U && part>0U) q->delay=until-part;
    }''')
        anchor='        #include "step.inc"'
        raw=c.change(raw,anchor,'        unsigned was_waiting=speed.waiting_keep;\n'+anchor+r'''
        if (!was_waiting && speed.waiting_keep)
            printf("WAIT87 %u %u %u\n",step,(unsigned)s_line_len,(unsigned)reports69);
        if (was_waiting && !speed.waiting_keep)
            printf("APPLY87 %u %u\n",step,(unsigned)reports69);''')
        host.write_text(raw)
        old.compile_pair(w)
        for mode in test.TAGS:
            for goal in (280,300,320,-280,-300,-320):
                for part in range(5):
                    ctl=Client(legacy.Case(f'series_{part}',goal,chunk=64),mode)
                    lines=ctl.run(w)
                    end=ctl.states[-1][1]
                    assert end['phase']=='PASS' and end['updates']==47 and end['index']==2
                    assert end['fresh'] and not any(end[k] for k in ('left','right','lc','rc'))
                    actual=tuple(prev.drive(lines,i) for i in range(1,48))
                    if part==0:
                        ref=actual
                    assert actual==ref
                    holds=[tuple(map(int,l.split()[1:])) for l in lines if l.startswith('WAIT87 ')]
                    done=[tuple(map(int,l.split()[1:])) for l in lines if l.startswith('APPLY87 ')]
                    writes=prev.outputs(lines)
                    assert len(holds)==len(done) and (not part or len(holds)>=5),(part,holds)
                    for (t,n,r),(t2,r2) in zip(holds,done):
                        assert 1<=t2-t<=5 and r2==r+1
                        assert not any(t<=at<t2 for at,_,_ in writes)
                    # HAL_Delay advances the MCU clock independently from host steps.
                    start,stop=[int(l.split('t_ms=')[1]) for l in lines if l.startswith('RX ') and 'DUTY_POINT,' in l]
                    assert stop-start==5000 and writes[-1][1:]==(0,0)
                    assert 0<writes[-1][0]-writes[0][0]<=5000
                    assert all(0<abs(l)<=100 and 0<abs(r)<=100 and l*goal>0 and r*goal>0
                               for _,l,r in writes[:-1])
                    rows.append(dict(mode=mode,goal=goal,part=part,holds=len(holds),phase=end['phase'],
                                     reports=end['updates'],zero_ms=writes[-1][0]))
    test.table(out,'repeated87',rows)
    print('repeated',len(rows),'total holds',sum(r['holds'] for r in rows))


def main():
    if not __debug__:
        raise SystemExit('Enable assertions')
    ap=argparse.ArgumentParser()
    ap.add_argument('--installed',action='store_true',help='Check a user-saved STM32 change')
    ap.add_argument('--suite',choices=['full','timing','replays','guards'],default='full')
    args=ap.parse_args()
    src=sources(args.installed)
    out=OUT/'installed' if args.installed else OUT
    out.mkdir(exist_ok=True,parents=True)
    if args.suite in ('full','timing'):
        regression(src,out)
        sweep87(src,out)
        for name in ('alignment','browser','faults','normal','last_order','rejected','release','timing'):
            p=out/(name+'.csv')
            assert p.read_bytes()==(old.OUT/'installed'/p.name).read_bytes(),name
        print('8 unchanged tables match gate 79')
    if args.suite in ('full','replays'):
        replay82(src,out)
        replay84(src,out)
        replay86(src,out)
    if args.suite in ('full','guards'):
        faults87(src,out)
        repeated(src,out)
    if args.suite=='full':
        tables={}
        for p in sorted(out.glob('*.csv')):
            with p.open() as handle:
                tables[p.name]=sum(1 for _ in csv.DictReader(handle))
        assert len(tables)==14 and sum(tables.values())==2220
        if args.installed:
            for name in tables:
                assert (out/name).read_bytes()==(OUT/name).read_bytes(),name
        else:
            (out/'expected.json').write_text(json.dumps(prev.digests(src),indent=2)+'\n')
        print('Rows by table:',tables)
        print('PC only',sum(tables.values()),'checks passed')


if __name__=='__main__':
    main()
