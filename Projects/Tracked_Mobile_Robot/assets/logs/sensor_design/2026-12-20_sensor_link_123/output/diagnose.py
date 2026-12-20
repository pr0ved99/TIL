"""Run the 119 native host fixture with a mock clock edge or a refused PWM write.
Only the temporary test translation unit is instrumented. No board I/O.
"""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT/'03_Firmware/tests/ground_pi_119'))
import check119 as test

# Interpose HAL calls around the temporary copy of the UART source. The clock
# advances once between preview_poll's decision and apply68's final check.
HOOK = r'''
static unsigned pwm_attempts, edges;
static uint32_t first_write;
static uint32_t simulated_tick(const char *caller) {
    if (pwm_attempts && !edges && !strcmp(caller, "apply68") &&
        ms-first_write == (CASE("mid_ms") ? 850U : CASE("early_ms") ? 1998U : 1999U) &&
        (CASE("last_ms") || CASE("last_equal") || CASE("mid_ms") || CASE("early_ms"))) {
        ++edges;
        printf("EDGE %u\n", ms-first_write);
        ++ms;
    }
    return HAL_GetTick();
}
static HAL_StatusTypeDef simulated_write(int16_t left, int16_t right) {
    if (!pwm_attempts) first_write=ms;
    ++pwm_attempts;
    if ((CASE("write_start") && pwm_attempts == 1U) ||
        (CASE("write_change") && pwm_attempts == 2U)) {
        printf("REFUSED %u %d %d\n",ms-first_write,(int)left,(int)right);
        return HAL_ERROR;
    }
    return motor_output_set_signed(left,right);
}
#define HAL_GetTick() simulated_tick(__func__)
#define motor_output_set_signed(l,r) simulated_write((l),(r))
#include "uart_mvp_protocol.c"
#undef HAL_GetTick
#undef motor_output_set_signed
'''


def instrument(work):
    original(work)
    path = work/'stm.c'
    text = test.base.c.change(path.read_text(), '#include "uart_mvp_protocol.c"', HOOK)
    text = test.base.c.change(text, 'if (CASE("equal")) l=r=age/2U;',
                              'if (CASE("equal") || CASE("last_equal")) l=r=age/2U;')
    path.write_text(text)


original = test.instrument


def main():
    if not __debug__:
        raise SystemExit('Assertions required')
    results = []
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        with patch.object(test, 'instrument', instrument):
            test.build(work, test.read_sources(False))
        for name, expected in [('steady','PASS'), ('mid_ms','PASS'),
                               ('early_ms','PASS'), ('last_ms','ABORTED'),
                               ('equal','PASS'), ('last_equal','ABORTED'),
                               ('write_start','ABORTED'), ('write_change','ABORTED')]:
            client = test.Ground(test.Case(name,500,phase=expected,chunk=64),test.MODE)
            lines = client.run(work)
            state = client.states[-1][1]
            writes = test.base.test.outputs(lines)
            markers = [s for s in lines if s.startswith(('EDGE ', 'REFUSED '))]
            aborts = [s for s in lines if s.startswith('RX ') and 'DUTY_ABORT,' in s]
            assert state['phase']==expected and state['fresh']
            assert all(state[k]==0 for k in ('left','right','lc','rc'))
            assert not writes or writes[-1][1:]==(0,0)
            assert len(markers)==int(name not in ('steady', 'equal'))
            if name in ('equal', 'last_equal'):
                assert state['updates']==17 and writes[0][1:]==(90,90) and len(writes)==2
                assert all(r[2:]==[500,500,90,90] for _,s in client.states for r in s.get('g',[])[2:])
            if expected=='ABORTED':
                assert state['updates'] == (0 if name.startswith('write_') else 17)
                assert state['reason']=='output' and len(aborts)==1 and 'code=6,sides=0,' in aborts[0]
            else:
                assert not aborts and state['updates']==17
            results.append(dict(case=name, injected=markers, phase=state['phase'], reason=state['reason'],
                                reports=state['updates'], pwm_changes=writes, abort=aborts, final_zero=True))
    print(json.dumps(results,indent=2))


if __name__=='__main__':
    main()
