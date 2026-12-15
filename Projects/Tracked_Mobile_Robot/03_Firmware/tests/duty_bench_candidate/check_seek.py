"""SENSOR-LINK-54. Synthetic encoder motion, no connected devices."""
from pathlib import Path
from tempfile import TemporaryDirectory

from verify import build, run, web, SEARCH, CORE, FLAGS
import subprocess


def plans(w,chrome,html):
    """Reject attempts to turn a different plan into a search on the MCU or page."""
    (w/'limits.c').write_text(r"""
#include <assert.h>
#include "duty_trial.h"

int main(void)
{
    duty_input_t in={.valid=true, .permitted=true};
    for (unsigned m=DUTY_SEEK; m<=DUTY_SEEK_STEP; m++) {
        duty_plan_t p={.mode=m,.direction=-1,.low=40,.high=100,.step=1,.target=DUTY_RIGHT};
        duty_plan_t bad[]={p,p,p,p,p,p};
        bad[0].target=DUTY_BOTH;
        bad[1].direction=1;
        bad[2].low=39;
        bad[3].high=101;
        bad[4].step=2;
        for (unsigned k=0;k<6;k++) {
            duty_trial_t t={0};
            assert(!duty_trial_begin(&t,&bad[k],k==5?99:100,&in,0));
            assert(t.phase==DUTY_ABORT && t.reason==DUTY_PLAN && !t.request);
        }
    }
}
""")
    subprocess.run(FLAGS+['-I'+str(CORE/'Inc'),'limits.c',CORE/'Src/duty_trial.c','-o','limits'],
                   cwd=w,check=True)
    subprocess.run([w/'limits'],cwd=w,check=True)
    print('STM32 plan guard PASS both directions, bounds, step and board limit')
    for mode in SEARCH:
        chrome.page(html)
        js=chrome.evaluate
        js(f"""$('target').value='0';$('mode').value='{mode}';
           $('form').dispatchEvent(new Event('input'));""")
        assert js("!plan() && !$('target').value && $('arm').disabled")
        js("$('target').value='1'")
        assert js("plan().value===-40 && plan().hi===100 && plan().step===1")
        for field,bad in [('target',0),('dir','F'),('lo',41),('hi',99),('step',2)]:
            assert js(f"(()=>{{const e=$('{field}'),prev=e.value;e.value='{bad}';const ok=!plan();e.value=prev;return ok}})()")
        js("$('mode').value='DOWN';$('form').dispatchEvent(new Event('input'))")
        assert js("plan().d==='F' && !plan().seek && !$('lo').disabled && sim.out.length===0")
        print('browser plan guard',mode,'PASS invalid profiles blocked, normal form restored')



def main():
    with TemporaryDirectory() as tmp:
        w=Path(tmp)
        html=build(w)
        with web.Chrome(w) as c:
            plans(w,c,html)
            for mode in SEARCH:
                for target in (1,2):
                    run(w,c,html,'seek_start',mode,-1,40,100,'PASS',target)
                run(w,c,html,'seek_none',mode,-1,40,100,'ABORTED',1)
                run(w,c,html,'seek_late',mode,-1,40,100,'PASS',2)
            run(w,c,html,'seek_retry','SSTEP',-1,40,100,'PASS',1)
            for case in ('seek_stall','seek_twitch','seek_reverse','seek_ack','seek_field',
                         'seek_result','keyup','lost','blur','space','idle_move','estop_run'):
                want='UNCONFIRMED' if case=='estop_run' else 'ABORTED'
                run(w,c,html,case,'SEEK',-1,40,100,want,2)
            for case in ('lost_quiet','lost_echo','keyup','idle_move'):
                run(w,c,html,case,'SSTEP',-1,40,100,'ABORTED',1)
            for target in (1,2):
                for mode in ('DOWN','RDOWN'):
                    run(w,c,html,'ok',mode,1,40,100,'PASS',target)


if __name__=='__main__':
    main()
