"""Vary the simulated 100 ms TEL schedule independently of the encoder clock."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess

from stage70 import ESP, FLAGS, change
from check70 import Client, legacy, TAGS, table


def phase_test(w, core, outfile):
    host = (w/'stm.c').read_text()
    # Shift the ordinary TEL scheduler before the first correction.
    # The encoder clock and the production rejection rules are unchanged.
    host = change(host,'        progress();','''        if (step == 1400 && !strncmp(scenario,"offset_",7))
            s_last_tel_ms -= (uint32_t)atoi(scenario+7);
        progress();''')
    host = change(host,'    assert(!strcmp(expected,outcome));',
                  '''    assert(!strcmp(expected,"PROBE"));
    assert(!strcmp(outcome,"PASS") || !strcmp(outcome,"ABORTED"));''')
    # Emulate crossing a millisecond boundary between sampling and the
    # UART poll. The next loop starts at the same tick, never earlier.
    step = (w/'step.inc').read_text()
    step = change(step, '    uart_mvp_process();', '''    if (speed.tracking && speed.loop.window_ms != s_encoder_sample.sample_ms &&
        s_encoder_sample.sample_ms == ms && clocks68.tim3_ms == ms &&
        !strcmp(scenario, "tick_boundary") && (reports69%2U)==0U) {
        puts("TICK_BOUNDARY");
        ++ms;
        uart_mvp_process();
        --ms;  /* host for-loop advances to this tick on the next iteration */
    } else uart_mvp_process();''')
    (w/'phase.c').write_text(change(host,'#include "step.inc"',step))
    modules=sorted(ESP.parent.glob('wifi_control_*.c'))
    subprocess.run([*FLAGS,'-I.', '-I',core/'Inc','-I',ESP.parent,'esp.c','phase.c',
                    core/'Src/duty_trial.c',core/'Src/speed_controller.c',*modules,'-o','phase'],
                   cwd=w,check=True,timeout=40)
    (w/'pair').rename(w/'original')
    (w/'phase').rename(w/'pair')
    rows=[]
    try:
        for offset in (0,1,4,5,10,15,20,35,50,65,80,90,99,"tick_boundary"):
            for mode in TAGS:
                c=Client(legacy.Case(offset if isinstance(offset,str) else f'offset_{offset}',phase='PROBE'),mode)
                lines=c.run(w)
                crosses = lines.count("TICK_BOUNDARY")
                assert crosses == (4 if offset=="tick_boundary" else 0), (offset,crosses)
                end=c.states[-1][1]
                steps=[int(line.split(' ')[1]) for line in lines if line.startswith('OUTPUT ')]
                assert steps and end['fresh'] and all(end[k]==0 for k in ('lc','rc','left','right'))
                assert sum(l.startswith('TX ') and 'DISARM,' in l for l in lines)==1
                rows.append(dict(offset_request_ms=offset,mode=mode,verdict=end['phase'],
                                 reason=end['reason'],updates=end['updates'],tick_crossings=crosses))
    finally:
        (w/'pair').unlink()
        (w/'original').rename(w/'pair')
    table(outfile.parent, outfile.stem, rows)
    return rows


if __name__=='__main__':
    from candidate70 import render,rebuild,STM_DIR,OUT
    from collections import Counter
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        w,_=rebuild(root,render(root/'modules'))
        rows=phase_test(w,root/STM_DIR,OUT/'phase.csv')
        print(Counter((r['verdict'],r['reason']) for r in rows))
