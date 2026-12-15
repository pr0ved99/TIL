"""SENSOR-LINK-50: create two host-only translation units in a temporary directory."""
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
PREV=HERE.parent/'esp_duty_firmware_candidate'
sys.path.insert(0,str(PREV))
from compose import change, c_function, ESP, TARGET, page
from pc import native, owner, web, FLAGS


def block(s,start,end,new):
    a=s.index(start)
    b=s.index(end,a)
    return change(s,s[a:b],new)


def adapt_stm(w):
    runner=owner.native_stm(w)
    protocol=w/'uart_mvp_protocol.c'
    src=protocol.read_text()
    model=(HERE/'stm_model.inc').read_text()
    fn=c_function(src,'preview_poll')
    src=change(src,fn,model)
    src=change(src,'        preview_ack(m->seq, "DUTY_START", now);',
               '        printf("BEGIN %u\\n",now);\n        preview_ack(m->seq, "DUTY_START", now);')
    anchor='static bool preview_message(const duty_msg_t *m, uint32_t now)'
    src=change(src,anchor,'static int16_t model_update(duty_trial_t *, const duty_input_t *, uint32_t);\n'
               'static void report_failure(const duty_trial_t *,uint32_t);\n'+anchor)
    src=change(src,'static bool preview_intercept(const char *line, size_t len,',
               '#ifdef TMR_REST_PROOF\nstatic bool quiet_echo(const char *,size_t,duty_msg_t *);\n#endif\n'
               'static bool preview_intercept(const char *line, size_t len,')
    src=change(src,'    bool decoded = duty_uart_parse(line, len, &m);',
               '''    bool decoded = duty_uart_parse(line, len, &m);
#ifdef TMR_REST_PROOF
    if (!decoded) decoded=quiet_echo(line,len,&m);
#endif''')
    src=change(src,'        preview.trial = check;',
               '        if (check.phase==DUTY_ABORT) report_failure(&check,now);\n        preview.trial = check;')
    src=change(src,'(void)duty_trial_update(&check, &in, now);',
               '(void)model_update(&check, &in, now);')
    protocol.write_text(src)
    # Drain mock USB each turn instead of accumulating a full multi-minute trace.
    runner=change(runner,'        progress();','        usb[0]=0;\n        progress();')
    runner=change(runner,'step<2200','step<(unsigned)atoi(argv[10])')
    runner=change(runner,'trace=atoi(argv[10])!=0;', 'trace=false;')
    runner=change(runner,'ms=CASE("tick_wrap")','ms=CASE("quiet_wrap") ? UINT32_MAX-2450U : CASE("tick_wrap")')
    runner=change(runner,'assert(keep_count==2 && app_tx==7 && seen_result==1 && stop_sent);',
                  'assert(keep_count>=2 && app_tx==keep_count+5 && seen_result==1 && stop_sent);')
    runner=change(runner,'    if (result) ++seen_result;',r'''    if (result) ++seen_result;
    if (!strncmp(uart,"DUTY_QUIET,",11)) {
        if (CASE("quiet_missing")) uart[0]=0;
        if (CASE("quiet_arm")) replace_once(uart,"arm=73","arm=74");
        if (CASE("quiet_index")) replace_once(uart,",i=2,",",i=3,");
        if (CASE("quiet_since")) replace_once(uart,"since=","since=1");
        if (CASE("quiet_duplicate")) { char b[128]; strcpy(b,uart); strcat(uart,b); }
    }
    if (!strncmp(uart,"DUTY_POINT,",11)) {
        if (strstr(uart,",i=2,")) {
            if (CASE("skip")) uart[0]=0;
            if (CASE("number")) replace_once(uart,",i=2,",",i=3,");
            if (CASE("value")) replace_once(uart,"value=2,","value=3,");
            if (CASE("point_arm")) replace_once(uart,"arm=73","arm=72");
            if (CASE("point_time")) replace_once(uart,"t_ms=","t_ms=1");
            if (CASE("duplicate")) { char b[128]; strcpy(b,uart); strcat(uart,b); }
        }
    }''')
    runner=change(runner,'        if (step==selected_ms+200U) {','''        if (step==2750U) {
            if (CASE("late_estop")) estop=1;
            if (CASE("late_encoder")) --htim3.counter;
            if (CASE("late_rx")) uart_mvp_on_uart_error(&huart1);
        }
        if (step==selected_ms+200U) {''')
    runner=change(runner,'        if (CASE("no_keep") && keep) return n;',
                  '        if (CASE("no_keep") && keep) return n;\n'
                  '        if (CASE("echo_missing") && keep && strstr(bytes,",quiet=")) return n;\n'
                  '''        if (CASE("echo_bad") && keep && strstr(bytes,",quiet=")) {
            char corrupt[96];
            strcpy(corrupt,bytes);
            strstr(corrupt,",quiet=")[7]='9';
            enqueue(&to_stm,corrupt,(unsigned)n,0);
            return n;
        }
'''
                  '        if (CASE("late_ack_loss") && keep && keep_count==14U) return n;')
    runner=change(runner,'        if (CASE("tel_lost") && tel && start_sent && !stop_sent) uart[0]=0;',
                  '        if (CASE("tel_lost") && tel && step>=2600U && !stop_sent) uart[0]=0;')
    runner=change(runner,'    if (result) ++seen_result;', '''    if (result) ++seen_result;
    if (CASE("bad_abort") && !strncmp(uart,"DUTY_ABORT,",11))
        replace_once(uart,"arm=73","arm=74");''')
    (w/'stm.c').write_text(runner)


def adapt_esp(src):
    # Reserve a disjoint stop sequence before admitting the plan.
    # The reservation is local to the one-shot PC process.
    src=change(src,'    int expected;\n    const char *failure;', '''    int expected;
    uint32_t point_tick, points, keeps, sides, since;
    bool quiet, echoed;
    int point_value;
    uint64_t point_at;
    const char *failure;''')
    src=change(src,'base > UINT32_MAX - 6U','base > UINT32_MAX - 4095U')
    src=change(src,'i <= 6; ++i','i <= 4095; ++i')
    src=change(src,'return dp.base + (dp.phase >= DP_STOP ? 6U : (unsigned)(dp.phase - DP_SELECT));',
               '''if (dp.phase>=DP_STOP) return dp.base+4095U;
    if (dp.phase==DP_KEEP1) return dp.base+4U+dp.keeps;
    return dp.base+(unsigned)(dp.phase-DP_SELECT);''')
    src=change(src,'dp.base + 6U','dp.base + 4095U')
    src=change(src,'seq - 6U; /* dp_seq reserves base+6 for the stop. */','seq - 4095U;')
    anchor='static void dp_expire(uint64_t now)'
    src=change(src,anchor,(HERE/'esp_points.inc').read_text()+'\n'+anchor)
    src=change(src,'                     dp_type(), seq, arm);',
               r'''                     dp_type(), seq, arm);
#ifdef TMR_REST_PROOF
        if (dp.phase==DP_KEEP1 && dp.quiet && !dp.echoed) {
            n=snprintf(line,sizeof line,
                "DUTY_KEEP,seq=%" PRIu32 ",arm=%" PRIu32 ",quiet=%" PRIu32 ",since=%" PRIu32 "\n",
                seq,arm,dp.points,dp.since);
            dp.echoed=true;
        }
#endif''')
    src=change(src,'else if (dp.phase >= DP_KEEP1 && now - dp.start_at >= 550U) dp_cancel("result_timeout");',
        '''else if (dp.phase>=DP_KEEP1 && now-(dp.points ? dp.point_at : dp.start_at)
             >=point_deadline()+150U) dp_cancel("point_timeout");''')
    src=block(src,'    if (dp.phase == DP_KEEP1 || dp.phase == DP_KEEP2) {','    char line[WIFI_CONTROL_UART_FRAME_SIZE];',
        '''    if (dp.phase==DP_KEEP1) {
        keep_due(now);
        if (dp.phase==DP_RESULT || (dp.phase==DP_KEEP1 && now-dp.sent_at<120U)) return;
    }

''')
    src=change(src,'    if (dp.phase == DP_RESULT) {',r'''    if (!strncmp(line,"DUTY_ABORT,",11)) {
        accept_abort(line,tick);
        return;
    }
#ifdef TMR_REST_PROOF
    if (!strncmp(line,"DUTY_QUIET,",11)) {
        accept_quiet(line,tick);
        return;
    }
#endif
    if (!strncmp(line,"DUTY_POINT,",11)) {
        accept_point(line,tick,now);
        return;
    }
    if (dp.phase == DP_RESULT) {''')
    src=change(src,'dp.base+1U, dp.base+5U, dp.expected, tick);',
               'dp.base+1U, dp.base+3U+dp.keeps, dp.expected, tick);')
    src=change(src,'tick - dp.start_tick < 400U || tick - dp.start_tick >= 550U ||',
               '''dp.points!=count_points() || dp.point_value!=0 ||
            !interval_ok(tick) ||''')
    src=change(src,'        dp.phase = (dp_phase_t)(dp.phase + 1);',
               '''        if (dp.phase==DP_KEEP1) ++dp.keeps;
        else dp.phase = (dp_phase_t)(dp.phase + 1);''')
    src=change(src,'    int proposed;\n    const char *reason;', '''    int proposed;
    unsigned index, sides;
    int level;
    const char *reason;''')
    src=change(src,'    pv_public.phase = dp.phase;', '''    pv_public.phase = dp.phase;
    pv_public.index=dp.points;
    pv_public.sides=dp.sides;
    pv_public.level=dp.point_value;''')
    src=change(src,r'\"proposed\":%d,\"reason\":', r'\"proposed\":%d,\"index\":%u,\"level\":%d,\"sides\":%u,\"reason\":')
    src=change(src,'pv_public.proposed,reason,fresh?', 'pv_public.proposed,pv_public.index,pv_public.level,pv_public.sides,reason,fresh?')
    return src


def build(w, *, proof=False):
    src=ESP.read_text()
    assert ESP.read_bytes()==TARGET.read_bytes()
    fixture=owner.host(src)
    unit=native(adapt_esp(src),fixture)
    # Invoke the actual broadcast pump at 20 ms; a new offer appears every 60 ms.
    unit=change(unit,'now%(IS("loop") || IS("cut") ? 20 : 50)==0','now%20==0')
    unit=change(unit,'if (!mock_ws_output[0] && (IS("loop") || IS("cut"))) return;',
                'if (!mock_ws_output[0]) return;')
    unit=change(unit,'printf("STATE %s\\n",state);','printf("STATE %llu %s\\n",(unsigned long long)mock_now_ms,state);')
    (w/'esp.c').write_text('#include "core/Inc/duty_trial.h"\n'+unit)
    adapt_stm(w)
    modules=sorted(ESP.parent.glob('wifi_control_*.c'))
    extra=['-DTMR_REST_PROOF=1'] if proof else []
    subprocess.run(FLAGS+extra+['-DTMR_PC_SEQUENCE=1','-I.', '-I'+str(ESP.parent),
                          'esp.c','stm.c','core/Src/duty_trial.c',*modules,'-o','pair'],
                   cwd=w,check=True,timeout=25)
