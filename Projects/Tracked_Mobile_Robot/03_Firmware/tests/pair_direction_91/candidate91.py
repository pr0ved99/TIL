"""SENSOR-LINK-91. Assemble a bounded host-only candidate from installed sources.
This module has no write/apply path into either board project.
"""
import json
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'speed_guard_77'))
import check87 as base
from check87 import c, STM, ESP

OUT = base.OUT.with_name('2026-12-17_sensor_link_91')
# Use a closed alphabet. Zero is the existing unmarked duty or speed protocol.
COMMON = r'''/* One fixed 90 permille, one-second lifted trial. First letter is left. */
static const char *tracks91(unsigned id)
{
    static const char *const allowed[] = {"", "FF", "RR", "RF", "FR"};
    return id < 5U ? allowed[id] : "";
}

static unsigned parse91(const char *text)
{
    for (unsigned i = 1; i <= 4; ++i)
        if (!strncmp(text, tracks91(i), 2)) return i;
    return 0;
}

static bool opposite91(unsigned id)
{
    return id == 3U || id == 4U;
}

static int left91(unsigned id)
{
    return id == 1U || id == 4U ? 1 : -1;
}

'''


def edit(source, before, after):
    if source.count(before) != 1:
        raise ValueError((before,source.count(before)))
    return source.replace(before,after)


def stm(s):
    s = edit(s,'    duty_trial_t trial;\n} preview;', '''    duty_trial_t trial;
    unsigned pair91;
} preview;

''' + COMMON + '''static int16_t right91(int16_t level)
{
    return opposite91(preview.pair91) ? (int16_t)-level : level;
}''')
    s = edit(s,'    return duty_output(t->plan.target, side, t->request);',
             '''    int16_t level = duty_output(t->plan.target, side, t->request);
    return side == 1U ? right91(level) : level;''')
    s = edit(s, '    return (duty_input_t){', '    duty_input_t sample = {')
    s = edit(s, '        .permitted = preview_live(now)\n    };', '''        .permitted = preview_live(now)
    };
    /* Keep TEL physical. Only the private comparison sample uses the left axis. */
    if (opposite91(preview.pair91)) {
        if (sample.count[1] == INT64_MIN || sample.cps[1] == INT32_MIN ||
            sample.applied[1] < -90 || sample.applied[1] > 90) {
            sample.valid = false;
        } else {
            sample.count[1] = -sample.count[1];
            sample.cps[1] = -sample.cps[1];
            sample.applied[1] = right91(sample.applied[1]);
        }
    }
    return sample;''')
    s = edit(s, '    if (tag69) uart_sendf(', '''    if (preview.pair91) uart_sendf("B1%s,%s", tracks91(preview.pair91), text);
    else if (tag69) uart_sendf(''')
    s = edit(s, 'if (!tag69 || !strcmp(type, "CMD"))', 'if ((!tag69 && !preview.pair91) || !strcmp(type, "CMD"))')
    s = edit(s, 'uint32_t now, int goal, char mode)', 'uint32_t now, int goal, char mode, unsigned pair)')
    s = edit(s, '        tag69 = goal;', '''        preview.pair91 = pair;
        tag69 = goal;''')
    s = edit(s, '        if (!speed_plan_ok(m)) return false;', '''        if (pair && (speed.enabled || m->plan.target != DUTY_BOTH ||
            m->plan.mode != DUTY_DOWN || m->plan.direction != left91(pair) ||
            m->plan.low != 90U || m->plan.high != 90U || m->plan.step != 1U)) return false;
        if (!speed_plan_ok(m)) return false;''')
    s = edit(s, '''    char mode;
    const char *body = prefix69(line, &goal, &mode);''', '''    unsigned pair = 0;
    char mode = 0;
    const char *body;
    if (len >= 2 && !memcmp(line, "B1", 2)) {
        pair = len > 5 && line[4] == ',' ? parse91(line + 2) : 0;
        body = pair ? line + 5 : NULL;
    } else {
        body = prefix69(line, &goal, &mode);
    }''')
    s = edit(s, '''         (goal == tag69 && bench_echo(body,len-skip,&m)));
    if (decoded && (m.type == DUTY_MSG_SELECT || (goal == tag69 && mode == mode70)) &&
        preview_message(&m, now, goal, mode)) return true;''', '''         (pair == preview.pair91 && goal == tag69 && mode == mode70 &&
          bench_echo(body,len-skip,&m)));
    if (decoded && (m.type == DUTY_MSG_SELECT ||
        (pair == preview.pair91 && goal == tag69 && mode == mode70)) &&
        preview_message(&m, now, goal, mode, pair)) return true;''')
    s = edit(s,'            else if (value < -100 || value > 100 || !preview_live(HAL_GetTick()) ||',
             '''            else if ((preview.pair91 && (preview.seq <= preview.arm + 2U ||
                      value != 90 * left91(preview.pair91))) ||
                     value < -100 || value > 100 || !preview_live(HAL_GetTick()) ||''')
    return edit(s,'duty_output(next.plan.target,1,value))!=HAL_OK','right91(duty_output(next.plan.target,1,value)))!=HAL_OK')


def esp(s):
    s = edit(s,'    char ctl;\n} dp_plan_t;', '    char ctl;\n    unsigned pair91;\n} dp_plan_t;')
    s = edit(s, 'static bool dp_search_valid(dp_plan_t plan)\n{', COMMON + '''static bool dp_search_valid(dp_plan_t plan)
{
    if (plan.pair91)
        return plan.pair91 <= 4U && !plan.speed_cps && !plan.ctl && plan.mode == DP_DOWN &&
               plan.target == DP_BOTH && plan.direction == left91(plan.pair91) &&
               plan.low == 90U && plan.high == 90U && plan.step == 1U;''')
    s = edit(s, '    dp.sent_at = now;\n    dp.waiting = true;', '''    if (dp.plan.pair91 && (dp.phase==DP_SELECT || dp.phase==DP_START ||
        dp.phase==DP_KEEP1 || dp.phase==DP_KEEP2) && n>0 && (size_t)n<sizeof line) {
        char body[sizeof line];
        memcpy(body, line, (size_t)n + 1U);
        n = snprintf(line, sizeof line, "B1%s,%s", tracks91(dp.plan.pair91), body);
    }
    dp.sent_at = now;
    dp.waiting = true;''')
    s = edit(s, 'if (dp.plan.speed_cps && !strncmp(line,"ERR,",4))',
             'if ((dp.plan.speed_cps || dp.plan.pair91) && !strncmp(line,"ERR,",4))')
    s = edit(s, '    line = unwrap69(line);', '''    if (dp.plan.pair91 && dp.phase != DP_ARM && dp.phase != DP_ZERO &&
        dp.phase < DP_STOP) {
        if (strncmp(line, "B1", 2) || parse91(line + 2) != dp.plan.pair91 || line[4] != ',') {
            dp_cancel("pair_mismatch");
            return;
        }
        line += 5;
    }
    line = unwrap69(line);''')
    s = edit(s, '    case DP_BOTH: return t->left_pwm==level && t->right_pwm==level;',
             '''    case DP_BOTH: return t->left_pwm == level &&
                         t->right_pwm == (opposite91(dp.plan.pair91) ? -level : level);''')
    s = edit(s, '    if (speed || pv_take(&p,"BV,SELECT"))', '''    bool pair = !speed && pv_take(&p,"BV,PAIR1");
    if (pair || speed || pv_take(&p,"BV,SELECT"))''')
    s = edit(s, '    if (speed) {\n        int dir;', '''    if (pair) {
        if (!pv_take(&p,",tracks=")) return false;
        unsigned id = parse91(p);
        if (!id) return false;
        p += 2;
        msg.plan = (dp_plan_t){.mode=DP_DOWN, .direction=left91(id), .pair91=id,
                              .target=DP_BOTH, .low=90U, .high=90U, .step=1U};
    } else if (speed) {
        int dir;''')
    s = edit(s, '    } else if (!pv_number(&p,",sel=",&msg.selection) || !msg.selection) return false;',
             '''    } else if (!pv_number(&p,",sel=",&msg.selection) || !msg.selection) return false;
    if (msg.op == PV_HOLD && pv_take(&p,",tracks=")) {
        msg.plan.pair91 = parse91(p);
        if (!msg.plan.pair91) return false;
        p += 2;
    }''')
    s = edit(s, '    return preview_hold_locked(s,m->boot,m->session,m->selection,m->request);',
             '''    if (m->plan.pair91 != preview_owner.plan.pair91) return false;
    return preview_hold_locked(s,m->boot,m->session,m->selection,m->request);''')
    s = edit(s, '    if (preview_owner.plan.speed_cps && len>0 && (size_t)len<size) {', r'''    if (preview_owner.plan.pair91 && len>0 && (size_t)len<size) {
        int more=snprintf(dst+len-1,size-(size_t)len+1,
            ",\"tracks\":\"%s\"}",tracks91(preview_owner.plan.pair91));
        if (more<=0 || (size_t)more>=size-(size_t)len+1) len=-1;
        else len+=more-1;
    }
    if (preview_owner.plan.speed_cps && len>0 && (size_t)len<size) {''')
    return s


def page(s):
    h, begin, end = c.embedded(s)
    h = edit(h, 'SENSOR-LINK 77</span>', 'SENSOR-LINK 91</span>')
    h = edit(h, '<option value="speed">', '<option value="pair">양쪽 방향 시험 · 9% · 1초</option>\n<option value="speed">')
    h = edit(h, '<div id="speedFields" hidden>', '''<label id="pairFields" hidden>양쪽 방향<select id="tracks" autocomplete="off">
<option value="">선택</option><option value="FF">전진 · W</option>
<option value="RR">후진 · S</option><option value="RF">제자리 좌회전 · A</option>
<option value="FR">제자리 우회전 · D</option></select></label>
<div id="speedFields" hidden>''')
    h = edit(h, 'function plan(){', '''function plan(){
  if($('test').value==='pair'){
    const tracks=$('tracks').value;
    if(!['FF','RR','RF','FR'].includes(tracks))return null;
    const duty=ch=>ch==='F'?90:-90;
    return {tracks,key:({FF:'W',RR:'S',RF:'A',FR:'D'})[tracks],d:tracks[0],
            value:duty(tracks[0]),other:duty(tracks[1]),lo:90,hi:90,step:1,
            m:'DOWN',target:0,down:true,restart:false,seek:false};
  }''')
    h = edit(h, '  function outputMatches(x){', '''  function outputMatches(x){
    if(picked.tracks)return (x.left===0 && x.right===0) ||
      (x.left===picked.value && x.right===picked.other);''')
    h = edit(h, "    $('plan').textContent=$('test').value==='speed'?", """    $('plan').textContent=$('test').value==='pair'?
      (p?p.key+' · 왼쪽 '+signed(p.value)+' / 오른쪽 '+signed(p.other)+' · 1초':'양쪽 방향을 선택해 줘.'):
      $('test').value==='speed'?""")
    h = edit(h, "    if(x.target!==picked.target)", """    if(x.tracks!==picked.tracks)return invalid('좌우 방향 응답 불일치');
    if(x.target!==picked.target)""")
    h = edit(h, "send('HOLD',',k='+x.ticket+',sel='+selection);",
             "send('HOLD',',k='+x.ticket+',sel='+selection+(picked.tracks?',tracks='+picked.tracks:''));")
    h = edit(h, "    if(p.ctl){", """    if(p.tracks){
      send('PAIR1',',k='+state.ticket+',tracks='+p.tracks);
      return;
    }
    if(p.ctl){""")
    h = edit(h, """    $('target').parentElement.hidden=$('mode').parentElement.hidden=speed;
    $('lo').closest('.row').hidden=speed;""", """    const pair=$('test').value==='pair';
    $('pairFields').hidden=$('tracks').disabled=!pair;
    if(!pair)$('tracks').value='';
    $('dir').parentElement.hidden=pair;
    $('target').parentElement.hidden=$('mode').parentElement.hidden=speed || pair;
    $('lo').closest('.row').hidden=speed || pair;
    if(pair){
      $('seekNote').hidden=$('seekLog').hidden=true;
      $('stepTitle').textContent='왼쪽 / 오른쪽 요청';
      $('valueTitle').textContent='완료한 좌우 듀티';
      controls();
      return;
    }""")
    h = edit(h, "$('next').textContent=value?signed(value):'0‰';", """$('next').textContent=picked.tracks?
      (value?signed(value)+' / '+signed(picked.other):'0‰ / 0‰'):(value?signed(value):'0‰');""")
    h = edit(h, "if(!picked.seek)$('value').textContent=signed(x.proposed);",
             "if(!picked.seek)$('value').textContent=signed(x.proposed)+(picked.tracks?' / '+signed(picked.other):'');")
    h = edit(h,"  if(x.reason==='rx_start')", """  if(x.reason==='pair_mismatch')return '좌우 방향 응답 불일치';
  if(x.reason==='rx_start')""")
    literals='\n'.join('    '+json.dumps(line,ensure_ascii=False) for line in h.splitlines(keepends=True))
    result=s[:begin]+literals+';\n'+s[end:]
    assert c.embedded(result)[0]==h
    return result


def sources():
    src=base.sources(True)
    src[STM]=stm(src[STM])
    src[ESP]=page(esp(src[ESP]))
    return src
