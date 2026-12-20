"""Offline control tab in Chrome. Fake serial via the paired native fixture."""
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Timer

from browser72 import web
from ground119 import metrics, recover


def trial(w, browser, page, surface, action, goal):
    browser.page(page)
    js = browser.evaluate
    assert js("!plan() && $('arm').disabled && !sim.out.length")
    js(f"$('surface').value='{surface}'; $('surface').dispatchEvent(new Event('input',{{bubbles:true}}))")
    assert js("!plan() && $('arm').disabled")
    js(f"$('goal').value='{goal}'; $('goal').dispatchEvent(new Event('input',{{bubbles:true}}))")
    assert js(f"plan().goal==={goal} && $('plan').textContent.includes('{goal} CPS')")
    assert js("plan().ctl==='PI_GROUND' && $('arm').disabled && $('plan').textContent.includes('2초')")
    scenario = action if action in ('fast','skew','stop_tel_lost','far') else ('match400' if goal == 400 else 'equal')
    phase = 'UNCONFIRMED' if scenario == 'stop_tel_lost' else (
        'PASS' if action in ('normal','one_gap') else 'ABORTED')
    args = [w/'pair',scenario,1,1,70,70,1,860,64,phase,4600,0]
    events, sent, writes = [], [], []
    up = changed = False
    with subprocess.Popen(list(map(str,args)), cwd=w, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True) as p:
        timer = Timer(30, p.kill)
        timer.start()
        try:
            for line in p.stdout:
                kind, _, body = line.strip().partition(' ')
                if kind == 'OUTPUT':
                    writes.append(list(map(int, body.split())))
                elif kind == 'ACK':
                    events.append(json.loads(body))
                elif kind == 'STATE':
                    t, state = body.split(' ', 1)
                    t, x = int(t), json.loads(state)
                    # Native host exposes pv_state. Add a synthetic second stream on
                    # the same receiving function to exercise independent capture.
                    events.append(dict(source='STM_UART', boot_id=x['boot'], uptime_ms=t,
                                       left_count='0',right_count='0'))
                    n = x.get('updates')
                    if n == 4 and not changed and action == 'wrong_goal':
                        x['goal'] = 900-goal
                        changed = True
                    if n == 4 and not changed and action == 'conflict':
                        x['g'][2][2] += 1
                        changed = True
                    if n == 4 and not changed and action == 'identity':
                        x['g'][0] += 1
                        changed = True
                    if action == 'one_gap' and n == 4:
                        # Omit the most recent two-row snapshot for one report only.
                        changed = True
                    else:
                        events.append(x)
                    js(f"sim.at={t};{json.dumps(events)}.forEach(sim.receive);sim.tick()")
                    events = []
                    if t == 860:
                        assert js("!$('arm').disabled && !sim.out.length"),js("$('phase').textContent")
                        js("$('arm').click()")
                        assert js("$('form').disabled && $('phase').textContent==='키 입력 대기'")
                        assert js("$('goal').matches(':disabled')")
                        js(f"$('goal').value='{900-goal}'")
                        browser.key('KeyW')
                    elif t > 860 and (t-860)%360 == 0 and not up:
                        browser.key('KeyW',repeat=True)
                    if not up and n == 4 and action in ('keyup','blur'):
                        if action == 'keyup':
                            browser.key('KeyW',False)
                        else:
                            js("window.dispatchEvent(new Event('blur'))")
                        changed = up = True
                    if not up and x['phase'] in ('PASS','ABORTED','UNCONFIRMED'):
                        browser.key('KeyW',False)
                        up = True
                    frames = js('sim.out.splice(0)')
                    if frames:
                        sent.extend(frames)
                    p.stdin.write(''.join(f+'\n' for f in frames)+'\n')
                    p.stdin.flush()
            assert p.wait() == 0, (action,js("[$('phase').textContent,$('hint').textContent]"),sent[-2:])
        finally:
            timer.cancel()
            if p.poll() is None:
                p.kill()
    assert sent[0].startswith('BV,GROUND2,') and sent[0].endswith(f',d=F,cps={goal},start=90,ctl=PI_GROUND')
    assert len([f for f in sent if f.startswith('BV,GROUND2,')]) == 1
    assert writes[0][1:] == [90,90] and writes[-1][1:] == [0,0]
    if action in ('keyup','blur','identity','conflict','one_gap'):
        assert changed
    js('sim.lost()')
    assert js("!!document.querySelector('a[download]') && $('again').hidden && $('arm').disabled")
    payload = js("""(()=>{
        let content='';
        const make=window.Blob;
        window.Blob=function(parts,opts){content=parts[0];return new make(parts,opts)};
        document.querySelector('a[download]').onclick();
        window.Blob=make;
        return JSON.parse(content);
    })()""")
    assert payload['ui'] == 130 and payload['goal'] == goal
    assert js(f"$('saveTrialLog').download.startsWith('ground119-{surface}-{goal}cps-')")
    assert payload['surface'] == surface and not payload['overflow']
    assert payload['result']['phase'] == ('UNCONFIRMED' if action in ('identity','conflict','wrong_goal') else phase),payload['result']
    assert len(payload['telemetry']) > 0
    assert not any('ticket' in x for _,x in payload['states'])
    return payload



def check(w,page):
    with TemporaryDirectory() as temp, web.Chrome(Path(temp)) as browser:
        browser.resize(980,900)
        for goal in (400,500):
            for action in ('normal','fast','skew','far','keyup','blur','stop_tel_lost',
                           'identity','conflict','wrong_goal','one_gap'):
                surface = 'marble' if action=='normal' else ('air' if action=='one_gap' else 'carpet')
                data = trial(w,browser,page,surface,action,goal)
                if action in ('identity','conflict','wrong_goal'):
                    try:
                        recover(data)
                    except ValueError:
                        pass
                    else:
                        raise AssertionError('corrupt stream recovered')
                else:
                    meta, rows = recover(data)
                    assert meta['terminal'] == data['result']['phase']
                    assert meta['goal'] == goal
                    if action in ('normal','one_gap'):
                        assert len(rows) == 17 and metrics(rows, goal)['mae_cps'] == [0,0]
                    if action == 'fast':
                        assert not rows
                    if action == 'stop_tel_lost':
                        assert not meta['final_zero_confirmed'] and len(rows)==17
                print('browser',goal,action,data['result']['phase'])
        print(browser.version)
