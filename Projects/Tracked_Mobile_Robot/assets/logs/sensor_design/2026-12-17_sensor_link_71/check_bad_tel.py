"""Host only. Run the deployed source in a temporary HAL and inspect the first DRIVE/TEL."""
import csv
from zipfile import ZipFile
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]/'03_Firmware/tests/speed_mode_candidate'))
import check_applied as ca
c = ca.c


def prepare(root):
    # Recreate the historical host fixture exactly as check_applied.check does.
    # Keep this experiment replayable after the proposed edit is applied.
    archive = root / 'archived'
    with ZipFile(c.OUT/'TMR_70_replacements.zip') as z:
        for row in (c.OUT/'outputs.sha256').read_text().splitlines():
            name = row.split('  ',1)[1]
            path = archive/name
            assert path.resolve().is_relative_to(archive)
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(z.read('replacement/'+name))
    files = ca.matched_files(archive, 'outputs.sha256')
    for path,text in files.items():
        current = (c.ROOT/path).read_text()
        if current != text:
            assert path == c.STM_DIR/'Src/uart_mvp_protocol.c' and current == proposal(text),path
    old = root / 'old'
    for path in (c.STM_DIR/'Src', c.STM_DIR/'Inc', c.ESP_FILE.parent):
        shutil.copytree(c.ROOT/path, old/path, ignore=shutil.ignore_patterns('wifi_link_config.h'))
    for path in files:
        shutil.copyfile(archive/path,old/path)
    subprocess.run(['git','apply','--reverse','-p1',c.OUT/'review.diff'],cwd=old,check=True)
    assert len(ca.matched_files(old, 'inputs.sha256')) == 4

    def baseline(work):
        with patch.object(c.verify,'CORE',old/c.STM_DIR), patch.object(c.verify,'ESP',old/c.ESP_FILE):
            return c.verify.build(work)

    with patch.object(c.prior, 'baseline',baseline):
        work,_ = c.rebuild(root,files)
    return work


def compile_host(root, work):
    core = root / c.STM_DIR
    modules = sorted(c.ESP.parent.glob('wifi_control_*.c'))
    subprocess.run([*c.FLAGS, '-I.', '-I',core/'Inc','-I',c.ESP.parent,
                    'esp.c','stm.c',core/'Src/duty_trial.c',core/'Src/speed_controller.c',
                    *modules,'-o','pair'],cwd=work,check=True,timeout=40)


def proposal(source):
    source = c.change(source, '''static void send_tel(void){
    uint32_t now_ms = HAL_GetTick();''', '''static void send_tel(void){
    uint32_t now_ms = HAL_GetTick();
    s_last_tel_ms = now_ms;''')
    source = c.change(source, '''    /* Publish the same encoder snapshot in this poll. The regular TEL
     * scheduler runs immediately after preview_poll and resets its epoch. */
    s_last_tel_ms = now - TEL_PERIOD_MS;''','''    /* If a periodic TEL already used this tick, schedule the new snapshot
     * for the next tick. Never delay the control loop or invent a timestamp. */
    const uint32_t defer_ms = (s_last_tel_ms == now) ? 1U : 0U;
    s_last_tel_ms = now - TEL_PERIOD_MS + defer_ms;''')
    return c.change(source, '''        s_last_tel_ms = HAL_GetTick();
        send_tel();''', '''        send_tel();''')


def run(root, w):
    # An encoder poll reads the previous tick. The periodic UART poll then
    # sees the next tick, as does the next pass of the main loop. HAL time
    # never goes backwards. No received/sent fields are edited.
    step = w/'step.inc'
    original = step.read_text()
    step.write_text(c.change(original, '    uart_mvp_process();', '''
    if (!strncmp(scenario,"edge_",5) && ms==2699U+100U*(unsigned)(scenario[5]-'1')) {
        ++ms;
        uart_mvp_process();
        --ms; /* the host for-loop advances to the same tick on the next pass */
    } else uart_mvp_process();'''))
    src = w/'uart_mvp_protocol.c'
    rows, excerpt = [], []
    for version in ('original','candidate'):
        new = version=='candidate'
        if new:
            src.write_text(proposal(src.read_text()))
        compile_host(root,w)
        for mode in ('OFF','P','PI'):
            for goal in (300,-300):
                for n in range(8):
                    label = 'edge_'+str(n) if n else 'steady'
                    phase = 'PASS' if new or not n else 'ABORTED'
                    cli = c.check70.Client(c.check70.legacy.Case(label,goal=goal,phase=phase),mode)
                    lines = cli.run(w)
                    end = cli.states[-1][1]
                    assert end['phase']==phase and end['updates']==(7 if phase=='PASS' else n), end
                    assert end['reason']==('' if phase=='PASS' else 'bad_tel'),end
                    assert end['fresh'] and all(end[k]==0 for k in ('lc','rc','left','right'))
                    assert sum(l.startswith('TX ') and 'DISARM,' in l for l in lines)==1
                    times = [int(l.split('TEL,t_ms=')[1].split(',')[0]) for l in lines
                             if l.startswith('RX ') and ' TEL,t_ms=' in l]
                    dup = [b for a,b in zip(times,times[1:]) if b<=a]
                    assert dup == ([] if phase=='PASS' else [2600+100*n]), (n,dup)
                    rows.append([version,mode,goal,n,phase,end['reason'],end['updates'],end['index'],len(dup)])
                    if goal==300 and mode=='OFF' and n==1:
                        excerpt.append(version+' (host, simulated motors)')
                        excerpt.extend(x for x in lines if x.startswith(('RX ','TX ','OUTPUT '))
                                       and 1680<int(x.split()[1])<1800)
                        excerpt.append(lines[-1])
        print(version,len(rows),'cumulative host runs',flush=True)
    step.write_text(original)
    out = root/'reports'
    c.check70.exercise(w,out)
    c.phase70.phase_test(w,root/c.STM_DIR,out/'phase.csv')
    for name in ('modes','changes','faults','phase','restart'):
        assert (out/(name+'.csv')).read_bytes()==(c.OUT/(name+'.csv')).read_bytes(),name
    assert len(ca.matched_files(root/'archived','outputs.sha256'))==6
    with (HERE/'timing_cases.csv').open('w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow('version,mode,goal,edge_number_0_is_control,phase,reason,updates,index,nonincreasing_tel'.split(','))
        writer.writerows(rows)
    (HERE/'timing_example.txt').write_text('\n'.join(excerpt)+'\n')
    print('5 archived host tables match. Archive verified, host-only runs.')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    with TemporaryDirectory(prefix='tmr71-host-') as folder:
        root=Path(folder)
        run(root,prepare(root))
