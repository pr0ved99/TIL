"""Reviewable edits to the 92 installed baseline. No path writes to either board."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "pair_direction_91"))
from candidate91 import base, STM, ESP, OUT as LOG91

OUT = LOG91.with_name("2026-12-18_sensor_link_96")
FILES = (STM, ESP, base.HDR, base.HEADER, base.MAIN)


def installed():
    return {p: p.read_text() for p in FILES}


def baseline():
    recorded = json.loads((LOG91/"candidate_hashes.json").read_text())
    for line in (LOG91.with_name("2026-12-17_sensor_link_92")/"local_build.sha256").read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        if Path(name).name in recorded:
            recorded[Path(name).name] = digest
    src = installed()
    if base.prev.digests(src) != recorded:
        raise ValueError("Source differs from the 92 baseline. Check --saved before regenerating.")
    return src


# Reuse the tagged SELECT, START, KEEP, ACK and result path. "12" is an opaque
# two-byte identifier, never a numeric input from the browser.
COMMON = '''/* FF/RR/RF/FR stay at 90 permille. "12" is forward only for one second. */
enum { PAIR_FORWARD_12 = 5, FORWARD_12_PM = 120 };

static const char *tracks91(unsigned id)
{
    static const char *const allowed[] = {"", "FF", "RR", "RF", "FR", "12"};
    return id <= PAIR_FORWARD_12 ? allowed[id] : "";
}

static unsigned parse91(const char *text)
{
    for (unsigned i = 1; i <= PAIR_FORWARD_12; ++i)
        if (!strncmp(text, tracks91(i), 2)) return i;
    return 0;
}

static bool opposite91(unsigned id)
{
    return id == 3U || id == 4U;
}

static int left91(unsigned id)
{
    return id == 1U || id == 4U || id == PAIR_FORWARD_12 ? 1 : -1;
}

static uint16_t pair_level96(unsigned id)
{
    if (id == PAIR_FORWARD_12) return FORWARD_12_PM;
    return id >= 1U && id <= 4U ? 90U : 0U;
}'''


def js(s):
    return '\n'.join("    " + json.dumps(line+"\n", ensure_ascii=False) for line in s.splitlines())


# Old inclusive line ranges. Descending order keeps the following anchors valid.
EDITS = {
 STM: [
  (1625, 1640, "preview_poll · 첫 유지 요청과 방금 승인한 출력값을 쓰기 직전에 다시 확인한다. 0 요청이 우선이다.",
'''        if (value!=old) {
            if (!value) motor_output_stop_all();
            else if ((preview.pair91 && (preview.seq <= preview.arm + 2U ||
                      value != pair_level96(preview.pair91) * left91(preview.pair91))) ||
                     value < -100 || value > (preview.pair91 == PAIR_FORWARD_12 ? FORWARD_12_PM : 100) ||
                     !preview_live(HAL_GetTick()) ||
                     motor_output_set_signed(duty_output(next.plan.target,0,value),
                                             right91(duty_output(next.plan.target,1,value)))!=HAL_OK) {
                bench_fault(DUTY_OUTPUT,0U,now);
                return;
            }
            preview.trial=next;
            if (!preview_live(HAL_GetTick())) {
                preview_close();
                return;
            }
        } else preview.trial=next;'''),
  (1494, 1498, "preview_message · 두 궤도 전진, 고정값 한 단계만 허용한다. 일반 시험은 기존 100‰ 상한을 유지한다.",
'''        const uint16_t limit = pair ? pair_level96(pair) : 100U;
        if (pair && (!limit || speed.enabled || m->plan.target != DUTY_BOTH ||
            m->plan.mode != DUTY_DOWN || m->plan.direction != left91(pair) ||
            m->plan.low != limit || m->plan.high != limit || m->plan.step != 1U)) return false;
        if (!speed_plan_ok(m)) return false;
        if (!duty_trial_begin(&preview.trial, &m->plan, limit, &in, now)) return false;'''),
  (933,955, "tracks91부터 left91까지 · 두 보드가 같은 표로 시험 번호와 방향, 고정 듀티를 해석한다.", COMMON)
 ],
 ESP: [
  (4526,4527,"pv_parse · 허용된 시험 번호로 값을 정한다. 추가 숫자나 시간은 받지 않는다.",
'''        const uint16_t level = pair_level96(id);
        msg.plan = (dp_plan_t){.mode=DP_DOWN, .direction=left91(id), .pair91=id,
                              .target=DP_BOTH, .low=level, .high=level, .step=1U};'''),
  (3843,3843,"dp_begin · 전용 계획만 120‰를 허용한다. 위의 dp_search_valid 검사와 함께 사용한다.",
'''        !plan.low || plan.low > plan.high ||
        plan.high > (plan.pair91 == PAIR_FORWARD_12 ? FORWARD_12_PM : 100) ||'''),
  (3820,3823,"dp_search_valid · 같은 번호로 모드, 양쪽 선택, 방향, 고정값을 다시 확인한다.",
'''    if (plan.pair91) {
        const uint16_t level = pair_level96(plan.pair91);
        return level && !plan.speed_cps && !plan.ctl && plan.mode == DP_DOWN &&
               plan.target == DP_BOTH && plan.direction == left91(plan.pair91) &&
               plan.low == level && plan.high == level && plan.step == 1U;
    }'''),
  (3794,3816,"tracks91부터 left91까지 · STM32의 공통 코드와 동일하다.",COMMON),
  (693,699,"configure · 이 시험에서는 방향과 출력 편집을 숨긴다.",
js("""    const pair=$('test').value==='pair';
    const fixed=pair || $('test').value==='forward12';
    $('pairFields').hidden=$('tracks').disabled=!pair;
    if(!pair)$('tracks').value='';
    $('dir').parentElement.hidden=fixed;
    $('target').parentElement.hidden=$('mode').parentElement.hidden=speed || fixed;
    $('lo').closest('.row').hidden=speed || fixed;
    if(fixed){""")),
  (473,473,"controls · 두 궤도의 요청값과 W 키를 표시한다.",
js("""    $('plan').textContent=($('test').value==='pair' || $('test').value==='forward12')?""")),
  (375,378,"fresh · 전용 시험에서만 +120/+120 보고를 받는다. outputMatches의 정확한 일치 검사도 유지한다.",
js("""  const fresh=()=>state && now()-last>=0 && now()-last<150 && state.fresh &&
    ((Math.abs(state.left)<=100 && Math.abs(state.right)<=100) ||
     (selection && picked && picked.tracks==='12' && state.left===120 && state.right===120)) &&
    (selection && (state.phase==='RUNNING' || state.phase==='STOPPING')
      ? outputMatches(state) : !state.left && !state.right && !state.lc && !state.rc);""")),
  (339,339,"plan · 표식 12는 두 궤도 전진, +120‰ 한 단계로 고정한다.",
js("""function plan(){
  if($('test').value==='forward12'){
    return {tracks:'12',key:'W',d:'F',value:120,other:120,lo:120,hi:120,step:1,
            m:'DOWN',target:0,down:true,restart:false,seek:false};
  }""")),
  (298,298,"시험 종류 · 방향 시험과 별개로 전진 전용 항목을 추가한다.",
js("""<option value="pair">양쪽 방향 시험 · 9% · 1초</option>
<option value="forward12">양쪽 전진 측정 · 12% · 1초</option>""")),
  (290,290,"상단 제목 · 이전 탭을 구별한다.",
js("""<header><span>TMR　/　SENSOR-LINK 96</span><span id="source">모터 구동 · 공중 고정 전용</span></header>"""))
 ]
}


def sources():
    src = baseline()
    for path, edits in EDITS.items():
        lines = src[path].splitlines(keepends=True)
        boundary = len(lines)
        for start, end, _, replacement in edits:
            assert 0 < start <= end < boundary
            lines[start-1:end] = [replacement + '\n']
            boundary = start
        src[path] = ''.join(lines)
    return src


def guide(src):
    assert src == sources()
    notes = ['# SENSOR-LINK-96 · 양쪽 전진 12% 1초 후보', '',
        'PC 모의 검증용이다. [결과와 범위](README.md)를 참고한다. 보드에 적용하거나 구동하지 않았다.',
        '원본은 92회차 저장본이다. 파일마다 아래쪽 행부터 위로 교체하면 이후 원본 행 번호가 유지된다. '
        '각 범위의 첫 줄과 마지막 줄을 모두 포함한다. 두 보드의 표식이 같아야 동작한다.', '']
    for path, edits in EDITS.items():
        notes += ['## ' + path.name, '']
        draft = path.read_text().splitlines(True)
        for a,b,why,block in edits:
            anchor = path.relative_to(base.c.ROOT)
            notes += [f'### [원본 {a}~{b}행](../../../../{anchor}#L{a})', '', why, '', '~~~c', block, '~~~', '']
            draft[a-1:b] = [block+'\n']
        assert ''.join(draft) == src[path]
    (OUT/'blocks.md').write_text('\n'.join(notes))
    (OUT/'candidate_hashes.json').write_text(json.dumps(base.prev.digests(src), indent=2)+'\n')


if __name__ == "__main__":
    if sys.argv[1:] != ['--saved']:
        raise SystemExit("Use check96.py to test before generating blocks, or candidate96.py --saved to compare.")
    expected = json.loads((OUT/'candidate_hashes.json').read_text())
    actual = base.prev.digests(installed())
    changed = [k for k in expected if expected[k] != actual.get(k)]
    if changed:
        raise SystemExit('후보와 다른 파일 · '+', '.join(changed))
    print("저장본과 PC 검증 후보 일치. 두 보드 빌드와 실물 확인은 별도.")
