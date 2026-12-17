"""Compare P with one incomplete KEEP during a PWM change. No board I/O."""
import sys
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[3]/'03_Firmware/tests/speed_start_75'))
from check75 import test, c, Client, legacy, outputs


def setup(work):
    test.build(work)
    host=work/'stm.c'
    # Same simulated speed transition for control and delayed cases.
    src = c.change(host.read_text(),'            if (CASE("change") && age>500) {',
                    '''            if ((CASE("guard") || CASE("baseline")) && age>700) {
                l=210U+(age-700U)*36U/100U;
                r=224U+(age-700U)*26U/100U;
            }
            if (CASE("change") && age>500) {''')
    src = c.change(src, '    q->length=n; q->offset=0; q->since=step; q->delay=delay;', '''
    q->length=n; q->offset=0; q->since=step; q->delay=delay;
    if (q==&to_stm && step==2009 && CASE("guard") && strstr(bytes,"DUTY_KEEP,"))
        q->delay=88;
    ''')
    src = c.change(src, '        if (old!=level || last_right!=right) {', '''
        if (s_line_len && preview.phase==PREVIEW_CLOSED && old)
            printf("PENDING step=%u bytes=%u\\n",step,(unsigned)s_line_len);
        if (old!=level || last_right!=right) {''')
    host.write_text(src)
    modules=sorted(c.ESP.parent.glob('wifi_control_*.c'))
    subprocess.run([*c.FLAGS,'-I.', '-I',c.CORE/'Inc','-I',c.ESP.parent,
                    'esp.c','stm.c',c.CORE/'Src/duty_trial.c',c.CORE/'Src/speed_controller.c',
                    *modules,'-o','pair'],cwd=work,check=True,timeout=40)


if __name__=='__main__':
    results=[]
    with TemporaryDirectory() as tmp:
        w=Path(tmp)
        setup(w)
        for goal in (300,280,320):
            for name,phase in [('baseline','PASS'),('guard','ABORTED')]:
                client=Client(legacy.Case(name,goal,chunk=9,phase=phase),'P')
                lines=client.run(w)
                end=client.states[-1][1]
                pwm=outputs(lines)
                pending=[l for l in lines if l.startswith('PENDING ')]
                print(goal,name,end['phase'],end['reason'],end['updates'],pending)
                assert end['phase']==phase and end['fresh'] and pwm[-1][1:]==(0,0)
                assert all(end[k]==0 for k in ('left','right','lc','rc'))
                if name=='guard':
                    assert pending and end['reason']=='model_guard' and end['updates']==4
                    assert any('DUTY_ABORT,' in l and 'code=2,sides=0' in l for l in lines)
                else:
                    assert not pending and end['updates']==47
                results.append(dict(goal=goal,mode='P',pm=pwm[0][1],case=name,
                                    reports=end['updates'],phase=phase,reason=end['reason'],
                                    pending=' '.join(pending),final_zero=True))
    test.table(HERE,'pc_guard',results)
