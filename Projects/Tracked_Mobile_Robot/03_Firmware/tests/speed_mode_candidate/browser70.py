"""Headless, isolated Chrome on a pipe. No board/browser network transport."""
from argparse import ArgumentParser
import json
from pathlib import Path
from subprocess import Popen, PIPE, STDOUT
from tempfile import TemporaryDirectory
from threading import Timer

from stage70 import build, OUT
from page70 import page70
from check70 import TAGS, table
from verify import web


def configure(browser, mode, goal):
    js = browser.evaluate
    js("""window.choose=(id,v)=>{
      $(id).value=v;$('form').dispatchEvent(new Event('input'));
    };choose('mode','SEEK');choose('test','speed');""")
    assert js("""!$('dir').disabled && !$('speedFields').hidden && $('arm').disabled &&
              $('target').parentElement.hidden && $('lo').closest('.row').hidden && !plan()""")
    js(f"choose('ctl','{mode}')")
    assert js("!plan() && $('arm').disabled")
    js(f"choose('goal','{abs(goal)}');choose('dir','{'F' if goal>0 else 'R'}')")
    assert js("plan().goal") == goal and js("plan().ctl") == mode
    js("choose('test','duty')")
    assert js("""$('dir').disabled && $('dir').value==='R' && $('speedFields').hidden &&
                 !$('ctl').value && !$('goal').value && !plan()""")
    js(f"""choose('mode','DOWN');choose('test','speed');choose('ctl','{mode}');
        choose('goal','{abs(goal)}');choose('dir','{'F' if goal>0 else 'R'}')""")
    assert js("!sim.out.length && $('arm').disabled && !document.querySelector('script[src]')")


def run(w, browser, page, mode, goal, action, out):
    browser.page(page)
    js = browser.evaluate
    configure(browser, mode, goal)
    normal = action == 'normal'
    altered = action in ('changed_mode','changed_goal','lost_count','extra_count','reverse_output')
    name = 'change' if normal else ('stop_tel_lost' if action=='stop_tel_lost' else 'steady')
    phase = 'PASS' if normal else ('UNCONFIRMED' if action=='stop_tel_lost' else 'ABORTED')
    args = [w/'pair',name,1,1 if goal>0 else -1,70,70,1,860,64,phase,4600,0]
    key = 'KeyW' if goal>0 else 'KeyS'
    sent, events, writes, measures = [], [], [], set()
    changed = released = False
    result = None
    with Popen(list(map(str,args)), cwd=w, stdin=PIPE, stdout=PIPE, stderr=STDOUT, text=True) as p:
        timer = Timer(25, p.kill)
        timer.start()
        try:
            for line in p.stdout:
                kind, _, body = line.strip().partition(' ')
                if kind=='OUTPUT':
                    writes.append(list(map(int,body.split())))
                elif kind=='ACK':
                    events.append(json.loads(body))
                elif kind=='OBSERVER':
                    result = json.loads(body)
                elif kind=='STATE':
                    t, state = body.split(' ', 1)
                    t, x = int(t), json.loads(state)
                    if altered and not changed and x.get('updates')==2:
                        changed=True
                        if action=='changed_mode':
                            x['ctl']='OFF'
                        elif action=='changed_goal':
                            x['goal']=280
                        elif action=='lost_count':
                            x['updates']=0
                        elif action=='extra_count':
                            x['updates']=8
                        else:
                            x['right']=-70
                    events.append(x)
                    js(f"sim.at={t};{json.dumps(events)}.forEach(sim.receive); sim.tick()")
                    events=[]
                    if t==860:
                        assert js("!$('arm').disabled && !sim.out.length")
                        js("$('arm').click()")
                        assert js("""$('form').disabled && $('ctl').matches(':disabled') &&
                                    $('phase').textContent==='키 입력 대기' && !sim.out.length""")
                        browser.key(key)
                    elif t>860 and (t-860)%360==0 and not released:
                        browser.key(key, repeat=True)
                    if x.get('updates') and x['phase']=='RUNNING' and normal:
                        measures.add(x['updates'])
                        assert js("$('compare').textContent")==f"{mode}  /  {goal} CPS  /  보고 {x['updates']}회"
                        assert js("$('speed').textContent")==f"{x['lc']} / {x['rc']}"
                        assert js("$('pwm').textContent")==f"{x['left']}‰ / {x['right']}‰"
                        if goal==320 and mode=='PI' and x['updates']==5 and x['left']!=x['right'] and not (out/'screen.png').exists():
                            browser.screenshot(out/'screen.png')
                    if not released and x.get('updates')==2 and action in ('keyup','blur','space'):
                        if action=='keyup':
                            browser.key(key,False)
                        elif action=='blur':
                            js("window.dispatchEvent(new Event('blur'))")
                        else:
                            browser.key('Space')
                        released=True
                    if not released and x['phase'] in ('PASS','ABORTED','UNCONFIRMED'):
                        browser.key(key,False)
                        released=True
                    frames=js('sim.out.splice(0)')
                    sent.extend(frames)
                    p.stdin.write(''.join(f+'\n' for f in frames)+'\n')
                    p.stdin.flush()
                elif kind not in ('TX','RX',name):
                    raise AssertionError((action,line))
            assert p.wait()==0 and result, (action, p.returncode, result, writes)
        finally:
            timer.cancel()
            if p.poll() is None:
                p.kill()
    title, hint, hidden = js("[$('phase').textContent,$('hint').textContent,$('again').hidden]")
    # Wrong sign triggers RELEASE. A subsequent fresh ABORTED + zero pair
    # verifies that stop. A mismatched session plan has no verified result.
    mismatch = altered and action != 'reverse_output'
    expected = ('결과 미확인' if mismatch else '시험 완료 · 정지 확인' if normal else
                '정지 미확인' if phase=='UNCONFIRMED' else '중단 · 정지 확인')
    assert title == expected and hidden == (mismatch or phase=='UNCONFIRMED'), (action,title,hint,hidden)
    if action=='reverse_output':
        assert '출력 확인 실패' in hint and result['reason']=='released'
    assert result['phase']==phase and result['goal']==goal and result['ctl']==mode
    assert sent[0].startswith('BV,SPEED,') and sent[0].endswith(f'cps={abs(goal)},ctl={mode}')
    assert sum(f.startswith('BV,SPEED,') for f in sent)==1
    assert not any(f.startswith('BV,SELECT,') for f in sent)
    assert writes and writes[-1][1:]==[0,0]
    if normal:
        assert measures==set(range(1,8)) and not any('RELEASE' in f for f in sent)
    if altered or action in ('keyup','blur','space'):
        assert sent[-1].startswith('BV,RELEASE,') and sum('RELEASE' in f for f in sent)==1
    return dict(mode=mode,goal=goal,action=action,board=result['phase'],window=title,
                reason=hint,updates=result['updates'],final_zero=True)


def check(w, original_page, out):
    page=page70(original_page)
    out.mkdir(exist_ok=True, parents=True)
    (out/'screen.png').unlink(missing_ok=True)
    with TemporaryDirectory() as temp, web.Chrome(Path(temp)) as c:
        c.resize(980,900)
        rows=[run(w,c,page,m,g,'normal',out) for m in TAGS for g in (280,300,320,-280,-300,-320)]
        for name in ['keyup','blur','space','stop_tel_lost','changed_mode','changed_goal',
                     'lost_count','extra_count','reverse_output']:
            rows.append(run(w,c,page,'PI',320,name,out))
        table(out,'browser',rows)
        assert (out/'screen.png').is_file()
        print(c.version, len(rows), 'offline page checks OK')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    parser=ArgumentParser()
    parser.add_argument('--out', type=Path, default=OUT)
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        check(folder,build(folder),parser.parse_args().out)
