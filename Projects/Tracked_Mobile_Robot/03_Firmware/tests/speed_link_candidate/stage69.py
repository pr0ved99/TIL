"""Use one temporary directory for the native pair. Never write to either firmware tree."""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'speed_handoff_candidate'))
from check_p68 import integrate, PREV, HERE as HANDOFF
from verify import build as baseline, FLAGS, change, CORE, ESP


def stm(w):
    fn = w/'functions.inc'
    key = '    uart_mvp_set_encoder_sample(\n'
    fn.write_text(change(fn.read_text(), key, '''
    stamp68(now_ms, s_encoder_tim3.last_sample_ms, s_encoder_tim5.last_sample_ms);
''' + key))
    path = w/'uart_mvp_protocol.c'
    assert path.read_bytes() == (CORE/'Src'/path.name).read_bytes()
    integrate(path, True)
    # Retain the signed one-step launch of 68. Permit all three targets tested
    # by 67. The target is latched at selection, not taken from a later HOLD.
    h = (HANDOFF/'handoff68.inc').read_text()
    h = change(h, 'speed.target == p->direction * 320',
               'target69(speed.target) && (speed.target > 0 ? 1 : -1) == p->direction')
    h = change(h, 's->target != t->plan.direction * 320',
               '!target69(s->target) || s->target != tag69 || (s->target > 0 ? 1 : -1) != t->plan.direction')
    h = change(h, '        reject_speed(t, speed_failure(out.status));', '''
        reject_speed(t, speed_failure(out.status));
        for (unsigned i=0; i<2; ++i) {
            if (out.status == P67_LOST_MOTION &&
                (!in->cps[i] || in->count[i] == s->loop.baseline[i]))
                t->fault_sides |= 1U<<i;
            if (out.status == P67_DIRECTION && (t->plan.direction>0 ?
                in->cps[i]<0 || in->count[i]<s->loop.last.count[i] :
                in->cps[i]>0 || in->count[i]>s->loop.last.count[i]))
                t->fault_sides |= 1U<<i;
        }''')
    (w/'handoff68.inc').write_text(h)
    code = path.read_text()
    key = 'static void preview_ack('
    code = change(code, key, '#include "stm69.inc"\n' + key)
    code = change(code, '    send_ack(seq, type);\n}', '    ack69(seq, type);\n}')
    code = change(code, '        send_ack(m->seq, "DUTY_LIFTED");',
                  '        ack69(m->seq, "DUTY_LIFTED");')
    code = change(code, 'static bool preview_message(const duty_msg_t *m, uint32_t now)',
                  'static bool preview_message(const duty_msg_t *m, uint32_t now, int goal)')
    code = change(code, '        bench_index=0;', '''        tag69 = goal;
        reports69 = 0;
        speed = (speed68_t){.enabled=goal!=0, .target=goal, .arm=m->arm_seq};
        bench_index=0;''')
    code = change(code, '''    bool decoded = duty_uart_parse(line, len, &m) || bench_echo(line,len,&m);
    if (decoded && preview_message(&m, now)) return true;''', '''
    int goal = 0;
    const char *body = prefix69(line, &goal);
    size_t skip = body ? (size_t)(body-line) : len;
    bool decoded = body && skip < len &&
        (duty_uart_parse(body, len-skip, &m) ||
         (goal == tag69 && bench_echo(body,len-skip,&m)));
    if (decoded && (m.type == DUTY_MSG_SELECT || goal == tag69) &&
        preview_message(&m, now, goal)) return true;''')
    key = '        if (!apply68(next, proposed, now)) return;'
    code = change(code, key, key + '\n        report69(now);')
    assert code.count('uart_sendf("DUTY_') == 6
    path.write_text(code.replace('uart_sendf("DUTY_', 'reply69("DUTY_'))


def esp(w):
    path = w/'esp.c'
    code = path.read_text()
    key = '    uint16_t low, high, step; /* 1 = 0.1 percentage point */'
    code = change(code, key, key + '\n    int speed_cps;')
    key = '    uint32_t base, arm_tick, start_tick, last_ack_tick, last_tel_tick, drop, err;'
    code = change(code, key, key + '''
    unsigned corrections;
    uint32_t corrected_at;
    bool witnessed;
    int32_t left, right, previous_left, previous_right, lc, rc;''')
    key = 'static bool dp_search_valid(dp_plan_t plan)\n{'
    code = change(code, key, '#include "wire69.h"\n' + key + '''
    if (plan.speed_cps)
        return target69(plan.speed_cps) && plan.mode==DP_DOWN && plan.target==DP_BOTH &&
            plan.direction==(plan.speed_cps>0 ? 1 : -1) &&
            plan.low==70 && plan.high==70 && plan.step==1;''')

    # Separate socket request. The existing owner, ticket, session and lease
    # checks remain the only admission path.
    key = '    if (pv_take(&p,"BV,SELECT")) msg.op=PV_SELECT;'
    code = change(code, key, '''    bool speed = pv_take(&p,"BV,SPEED");
    if (speed || pv_take(&p,"BV,SELECT")) msg.op=PV_SELECT;''')
    key = '    if (msg.op == PV_SELECT) {\n        if (pv_take(&p,",m=UP"))'
    code = change(code, key, '''    if (speed) {
        int dir;
        uint32_t goal;
        if (pv_take(&p,",d=F")) dir=1;
        else if (pv_take(&p,",d=R")) dir=-1;
        else return false;
        if (!pv_number(&p,",cps=",&goal) || goal>320U) return false;
        msg.plan=(dp_plan_t){.mode=DP_DOWN, .direction=dir, .low=70, .high=70, .step=1,
                             .target=DP_BOTH, .speed_cps=dir*(int)goal};
        if (!goal || !dp_search_valid(msg.plan)) return false;
    } else if (msg.op == PV_SELECT) {
        if (pv_take(&p,",m=UP"))''')
    key = '    dp.sent_at = now;\n    dp.waiting = true;'
    code = change(code, key, '''    if (dp.plan.speed_cps && (dp.phase==DP_SELECT || dp.phase==DP_START ||
        dp.phase==DP_KEEP1 || dp.phase==DP_KEEP2) && n>0 && (size_t)n<sizeof line) {
        char original[sizeof line];
        memcpy(original,line,(size_t)n+1);
        n = snprintf(line,sizeof line,"P,%d,%s",dp.plan.speed_cps,original);
    }
''' + key)
    key = 'static void dp_reply(const char *line, uint64_t now)'
    code = change(code, key, '''static bool dp_output_matches(const stm_telemetry_t *, int);
#include "esp69.inc"
''' + key)
    key = '    if (!stm_parse_u32_field(line, "t_ms=", &tick)) {'
    code = change(code, key, '''    if (dp.plan.speed_cps && !strncmp(line,"ERR,",4)) {
        dp_cancel("stm_rejected");
        return;
    }
    line = unwrap69(line);
    if (!line) {
        dp_cancel("speed_tag");
        return;
    }
''' + key)
    key = '    if (!strncmp(line,"DUTY_ABORT,",11)) {'
    code = change(code, key, '''    if (dp.plan.speed_cps && !strncmp(line,"DRIVE,",6)) {
        if (!drive69(line,tick)) dp_cancel("speed_report");
        return;
    }
''' + key)
    key = '    dp.points=index;'
    code = change(code, key, '''    if (dp.plan.speed_cps && index==2 && (!dp.corrections || !dp.witnessed)) {
        dp_cancel("no_speed_report");
        return;
    }
''' + key)
    key = '    bool matches=dp_output_matches(t,expected);'
    code = change(code, key, key + '''
    if (dp.plan.speed_cps && dp.corrections && dp.points==1U && !stopping)
        matches = output69(t);
    if (dp.plan.speed_cps && dp.corrections && dp.points==2U &&
        dp.point_tick-t->t_ms<=50U && dp.point_tick!=t->t_ms && !stopping)
        matches = output69(t);''')
    key = '    dp.last_tel_tick = t->t_ms;'
    code = change(code, key, """    if (dp.plan.speed_cps && dp.corrections && dp.points==1U &&
        !stopping && t->encoder_t_ms==dp.corrected_at) dp.witnessed=true;
""" + key)
    # No changes to DISARM ACK, zero-output deadlines or the two quiet reports.
    code = change(code, '    unsigned index, sides;', '    unsigned index, sides, corrections;')
    code = change(code, '    pv_public.index=dp.points;',
                  '    pv_public.index=dp.points;\n    pv_public.corrections=dp.corrections;')
    key = '    /* Copy only a completed trial for a non-owner. Format after unlocking. */'
    code = change(code, key, r'''    if (preview_owner.plan.speed_cps && len>0 && (size_t)len<size) {
        int more=snprintf(dst+len-1,size-(size_t)len+1,
            ",\"goal\":%d,\"updates\":%u}",preview_owner.plan.speed_cps,pv_public.corrections);
        if (more<=0 || (size_t)more>=size-(size_t)len+1) len=-1;
        else len+=more-1;
    }
''' + key)
    key = '    else CHECK(!pv_public.proposed);'
    code = change(code, key, key + r"""
    wifi_ws_session_t observer={.id=client->id+1U};
    char view[448];
    CHECK(pv_snapshot(&observer,view,sizeof view)>0);
    printf("OBSERVER %s\n",view);""")
    path.write_text(code)


def fixture(w):
    path = w/'stm.c'
    code = path.read_text()
    # Retain both byte queues and the real HAL/ring-buffer RX callbacks.
    start, end = code.index('int pc_write('), code.index('int main(int argc')
    code = code[:start] + '#include "lanes69.inc"\n' + code[end:]
    code = change(code, '    for (step=0;', """    uint32_t start3=32768U, start5=0x80000000U;
    for (step=0;""")
    code = change(code, '            stop_sent=finished=', """            first_on=0;
            start3=htim3.counter;
            start5=htim5.counter;
            stop_sent=finished=""")
    a = code.index('        if (old && step%5U==0)')
    b = code.index('        if (huart1.busy && step==done)', a)
    code = code[:a] + '''        if (old) {
            unsigned age = step-first_on;
            unsigned l=age*30U/100U, r=age*32U/100U;
            if (CASE("change") && age>500) {
                l=150U+(age-500U)*36U/100U;
                r=160U+(age-500U)*26U/100U;
            }
            if (CASE("no_right")) r=0;
            if (CASE("stall") && age>500U) r=160U;
            if (CASE("reverse") && age>500U) r=160U-(age-500U)*32U/100U;
            if (CASE("estop_p") && age==480U) estop=1;
            htim3.counter=(start3-(uint32_t)dir*l)&65535U;
            htim5.counter=start5+(uint32_t)dir*r;
        }
''' + code[b:]
    code = change(code,'int old=0;', 'int old=0, last_right=0;')
    code = change(code,'        assert(left==(track==2?0:level) && right==(track==1?0:level));',
                  '''        assert(abs(right)<=100 && (left || !right));
        if (left) assert(left*dir>0 && right*dir>0);''')
    a = code.index('        if (old!=level)')
    b = code.index('        assert(!s_vx_mmps',a)
    code = code[:a] + r'''        if (old!=level || last_right!=right) {
            if (level && !old) {assert(!first_on); first_on=step;}
            printf("OUTPUT %u %d %d\n",step,left,right);
            last_right=right;
            old=level;
        }
''' + code[b:]
    path.write_text(code)


def build(w):
    # Also produces an unmodified control binary for ordinary-duty comparison.
    baseline(w)
    (w/'pair').rename(w/'control')
    stm(w)
    esp(w)
    fixture(w)
    modules = sorted(ESP.parent.glob('wifi_control_*.c'))
    subprocess.run([*FLAGS, '-DTMR_HOST_68', '-DHOST_SPEED69', '-I.', '-I', str(HERE),
                    '-I', str(HANDOFF), '-I', str(PREV), '-I', str(CORE/'Inc'),
                    '-I', str(ESP.parent), 'esp.c', 'stm.c', CORE/'Src/duty_trial.c',
                    PREV/'speed_p67.c', *modules, '-o', 'pair'], cwd=w, check=True, timeout=30)
