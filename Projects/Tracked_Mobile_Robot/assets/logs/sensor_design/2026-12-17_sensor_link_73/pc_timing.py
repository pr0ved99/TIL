"""Reproduce two premature exits in the PC fixture. No port or board access."""
from pathlib import Path
import sys
import subprocess
from tempfile import TemporaryDirectory
from itertools import product

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '03_Firmware/tests/speed_five_seconds'))
from check72 import c, build, Client, legacy, outputs, table


def setup(w):
    build(w)
    f = w / 'stm.c'
    # Host clock advances one ms between the timestamp used in duty_trial_begin
    # and the START ack timestamp, then the next host step begins at that tick.
    src = c.change(f.read_text(), 'uint32_t HAL_GetTick(void) { return ms; }', '''
static unsigned simulated_tick(void);
uint32_t HAL_GetTick(void) { return simulated_tick(); }
''')
    src = c.change(src, '#include "uart_mvp_protocol.c"', '''#include "uart_mvp_protocol.c"
static unsigned simulated_tick(void) {
    return ms + (CASE("ack_boundary") && step==935 && preview.phase==PREVIEW_WAIT_KEEP);
}''')
    # Delay one UART message in transit, leaving its contents and the timeout intact.
    src = c.change(src, '    q->length=n; q->offset=0; q->since=step; q->delay=delay;', '''
    q->length=n; q->offset=0; q->since=step; q->delay=delay;
    if (q == &to_stm && step==1529 && CASE("rx_boundary") && strstr(bytes,"DUTY_KEEP,"))
        q->delay=68;
    ''')
    src = c.change(src, '        if (old!=level || last_right!=right) {', '''
        if (s_line_len && preview.phase==PREVIEW_CLOSED && old)
            printf("PENDING step=%u bytes=%u\\n",step,(unsigned)s_line_len);
        if (old!=level || last_right!=right) {''')
    f.write_text(src)
    modules = sorted(c.ESP.parent.glob('wifi_control_*.c'))
    subprocess.run([*c.FLAGS,'-I.', '-I',c.CORE/'Inc','-I',c.ESP.parent,
                    'esp.c','stm.c',c.CORE/'Src/duty_trial.c',c.CORE/'Src/speed_controller.c',
                    *modules,'-o','pair'],cwd=w,check=True,timeout=40)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    rows,trace=[],[]
    with TemporaryDirectory() as tmp:
        w=Path(tmp)
        setup(w)
        for name, mode in product(['steady','ack_boundary','rx_boundary'],['OFF','P','PI']):
            phase='PASS' if name=='steady' else 'ABORTED'
            client=Client(legacy.Case(name,300,chunk=9,phase=phase),mode)
            lines=client.run(w)
            result=client.states[-1][1]
            ticks=[int(l.split('t_ms=')[1]) for l in lines if 'type=DUTY_START,' in l or 'i=1,value=70' in l]
            output=outputs(lines)
            print(name,mode,result['reason'],ticks,output[-1],result['updates'])
            if mode=='OFF':
                trace.append(name)
                trace.extend(l for l in lines if l.startswith(('PENDING ','OUTPUT ')) or
                             'DUTY_ABORT,' in l or 'type=DUTY_START,' in l or 'DUTY_POINT,' in l)
            assert len(ticks)==2 and output[-1][1:]==(0,0)
            assert result['phase']==phase and result['fresh']
            assert all(result[k]==0 for k in ('left','right','lc','rc'))
            assert result['updates']==(47 if name=='steady' else 0)
            assert result['reason']=={'steady':'','ack_boundary':'point_mismatch',
                                      'rx_boundary':'model_guard'}[name]
            assert ticks[1]-ticks[0]==(399 if name=='ack_boundary' else 400)
            if name=='rx_boundary':
                assert any(line.startswith('PENDING step=1598 bytes=11') for line in lines)
                assert any('DUTY_ABORT,' in line and 'code=2,sides=0' in line for line in lines)
            rows.append(dict(test=name,mode=mode,ack_ms=ticks[0],first_pwm_ms=ticks[1],
                             diff_ms=ticks[1]-ticks[0],phase=phase,reason=result['reason'],
                             changes=result['updates'],output_off=True))
    table(HERE,'pc_timing',rows)
    (HERE/'pc_example.txt').write_text('\n'.join(trace)+'\n')
