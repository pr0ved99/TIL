"""Drive the real embedded page with simulated time and the isolated C fixture."""
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Timer

from browser72 import web
from ground119 import metrics, recover


def trial(w, browser, page, goal, seconds, limit, action='normal', motion='W', turn_pm=90):
    browser.page(page)
    js = browser.evaluate
    assert js("!plan() && $('arm').disabled && !sim.out.length")
    js(f"$('surface').value='carpet';$('goal').value='{goal}';$('seconds').value='{seconds}';")
    lifted = motion == 'L'
    if motion != 'W':
        if lifted:
            motion = 'A'
            assert js("$('liftTurn').disabled")
            js("$('surface').value='air';$('surface').dispatchEvent(new Event('input',{bubbles:true}))")
            assert js("!$('liftTurn').disabled")
            js("$('motion').value='L';$('motion').dispatchEvent(new Event('input',{bubbles:true}))")
            assert js("!plan() && !$('liftCheck').hidden && $('arm').disabled")
            assert js("$('lifted').click(); plan().liftedTurn && plan().launch.join()==='-95,90'")
            for surface in ('carpet', 'marble'):
                assert js(f"$('surface').value='{surface}'; !plan()")
            js("$('surface').value='air'")
        else:
            js(f"$('motion').value='{motion}';$('motion').dispatchEvent(new Event('input',{{bubbles:true}}))")
            if 'SENSOR-LINK 176' in page:
                assert js("!$('pivotForm').hidden && plan().value===turnPm")
                for invalid in ('', '0', '201', '-1', '1.5', '0110', '1e2', '1000'):
                    assert js(f"$('pivotPm').value='{invalid}'; !plan()")
                js(f"$('pivotPm').value='{turn_pm}';$('powerAttempt').value='first'")
        assert js("$('goal').disabled && $('seconds').disabled && plan().goal===400 && plan().seconds===5")
        assert js(f"plan().key==='{motion}'")
        js("$('goal').value='500'")
        assert js("!plan()")
        js("$('goal').value='400'")
    assert js('plan().limit') == limit
    for invalid in ('0', '-1', '1.5', '0100', '1e2', str(limit+1)):
        assert js(f"$('limit').value='{invalid}'; !plan()")
    custom = action == 'shorter'
    if custom:
        limit = 750
    js(f"$('limit').value='{limit if custom else ''}'; $('form').dispatchEvent(new Event('input'))")
    if lifted:
        assert js("!plan() && !$('lifted').checked")
        js("$('lifted').click()")
        assert js("$('plan').textContent.includes('−95‰ / +90‰')")
    assert js(f"plan().limit==={limit} && $('plan').textContent.includes('{seconds}초 · {limit}카운트')")
    scenario = {300:'match300',400:'match400',500:'equal'}[goal]
    if action in ('late_pair', 'no_right'):
        scenario = action
    phase = 'PASS' if action in ('normal', 'one_gap') else 'ABORTED'
    args = [w/'pair', scenario, 1, 1, 70, 70, 1, 860, 64, phase, 4600, 0]
    events, sent = [], []
    up = changed = False
    with subprocess.Popen(list(map(str,args)), cwd=w, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True) as proc:
        timer = Timer(30, proc.kill)
        timer.start()
        try:
            for line in proc.stdout:
                kind, _, body = line.strip().partition(' ')
                if kind == 'ACK':
                    events.append(json.loads(body))
                if kind != 'STATE':
                    continue
                t, state = body.split(' ', 1)
                t, x = int(t), json.loads(state)
                events.append(dict(source='STM_UART', boot_id=x['boot'], uptime_ms=t))
                n = x.get('updates')
                if n == 4 and not changed and action == 'launch':
                    x['launch'] = [-90, 90]
                    changed = True
                if n == 4 and not changed and action in ('seconds','limit','goal','motion'):
                    x[action] = 'W' if action == 'motion' else x[action]-1
                    changed = True
                if action == 'one_gap' and n == 20 and not changed:
                    # Omit only one state frame. A 100 ms burst also loses multiple tickets.
                    changed = True
                elif action != 'burst' or n != 20:
                    events.append(x)
                js(f'sim.at={t};{json.dumps(events)}.forEach(sim.receive);sim.tick()')
                events.clear()
                if t == 860:
                    assert js("!$('arm').disabled && !sim.out.length")
                    js("$('arm').click()")
                    assert js("['goal','seconds','limit'].every(id=>$(id).matches(':disabled'))")
                    if 'SENSOR-LINK 176' in page and motion != 'W' and not lifted:
                        assert js("$('pivotPm').matches(':disabled') && $('powerAttempt').matches(':disabled')")
                        js("$('pivotPm').value='12';$('powerAttempt').value='repeat'")
                    # Even a programmatic edit after arming cannot change this selection.
                    js("$('seconds').value=''; $('goal').value=''; $('limit').value='10'")
                    browser.key('Key'+motion)
                elif t > 860 and (t-860)%360 == 0 and not up:
                    browser.key('Key'+motion, repeat=True)
                if not up and ((n == 22 and action == 'keyup') or
                               x['phase'] in ('PASS','ABORTED','UNCONFIRMED')):
                    browser.key('Key'+motion, False)
                    up = True
                frames = js('sim.out.splice(0)')
                sent.extend(frames)
                proc.stdin.write(''.join(f+'\n' for f in frames)+'\n')
                proc.stdin.flush()
            assert proc.wait() == 0, (action, js("[$('phase').textContent,$('hint').textContent]"), sent[-2:])
        finally:
            timer.cancel()
            if proc.poll() is None:
                proc.kill()
    direction, label = {'W':('F','GROUND'),'A':('A','LEFT'),'D':('D','RIGHT')}[motion]
    initial = 90 if motion == 'W' or lifted else turn_pm
    launch = '95/90,ctl=PI_AIR_LEFT' if lifted else f'{initial},ctl=PI_{label}'
    if not lifted and motion != 'W' and 'SENSOR-LINK 176' in page:
        launch += '_START'
    assert sent[0].endswith(f',d={direction},cps={goal},sec={seconds},limit={limit},start={launch}')
    assert sum(frame.startswith('BV,GROUND,') for frame in sent) == 1
    js('sim.lost()')
    marker = '' if motion == 'W' else motion + '-'
    site = 'air' if lifted else 'carpet'
    if lifted:
        marker += 'lift-'
    assert js(f"$('saveTrialLog').download.startsWith('ground119-{site}-{marker}{goal}cps-{seconds}s-{limit}ct-')")
    data = js("""(()=>{
        let text;
        const make=window.Blob;
        window.Blob=function(parts,opts){text=parts[0];return new make(parts,opts)};
        $('saveTrialLog').onclick();
        window.Blob=make;
        return JSON.parse(text);
    })()""")
    expected_ui = next(v for v in (176, 169, 159, 150, 145, 133) if f'SENSOR-LINK {v}' in page)
    if expected_ui in (169, 176):
        assert data['startPm'] == initial
    if expected_ui in (145, 150, 159, 169, 176):
        assert data['motion'] == motion
    assert data['ui'] == expected_ui and data['telemetry'] and not data['overflow']
    assert not any('ticket' in x for _,x in data['states'])
    if action == 'burst':
        meta, _ = recover(data)
        assert meta['terminal'] == data['result']['phase'] == 'UNCONFIRMED'
        assert not meta['final_zero_confirmed']
    elif action in ('seconds','limit','goal','motion','launch'):
        assert changed and data['result']['phase'] == 'UNCONFIRMED'
        try:
            recover(data)
        except ValueError:
            pass
        else:
            raise AssertionError('accepted mismatched profile')
    else:
        meta, rows = recover(data)
        assert (meta['goal'],meta['seconds'],meta['limit']) == (goal,seconds,limit)
        assert meta['terminal'] == phase and meta['final_zero_confirmed']
        if expected_ui == 176 and motion != 'W' and not lifted:
            assert meta['powerAttempt'] == 'first' and meta['launchSamples']
            assert meta['piReported'] == bool(rows) and meta['startPm'] == turn_pm
            assert js(f"$('saveTrialLog').download.includes('-{turn_pm}pm-first-')")
            if phase == 'PASS':
                assert meta['firstPIAppliedMs'] < 500
                assert meta['firstPICps'] == ([-400, 400] if motion == 'A' else [400, -400])
        if phase == 'PASS':
            assert len(rows) == seconds*10-3 and metrics(rows, goal, motion)['mae_cps'] == [0,0]
        else:
            expected = {'late_pair': 'launch_timeout', 'no_right': 'no_start', 'shorter': 'ground_distance'}
            assert meta['reason'] == expected.get(action, 'released')
            if action in ('late_pair', 'no_right'):
                assert not rows and meta['firstPIAppliedMs'] is None
                assert ('PI 출력' if action == 'late_pair' else '출발 실패') in data['result']['hint']
        if lifted:
            assert meta['liftedTurn'] and meta['launch'] == [-95, 90]
            if phase == 'PASS':
                assert js("$('value').textContent==='−95‰ / +90‰'")
                check_launch_log(data)
    print('browser', 'lifted A' if lifted else motion, goal, seconds, limit, action, data['result']['phase'])


def check_launch_log(data):
    # Replay the actual downloaded JSON. Reject mismatches even if the end says PASS.
    from copy import deepcopy
    def reject(log):
        try:
            recover(log)
        except ValueError:
            return
        raise AssertionError('accepted inconsistent lifted capture')

    for patch in ({'surface': 'carpet'}, {'launch': [-90, 90]}, {'motion': 'D'},
                  {'liftedTurn': False}, {'ui': 150}):
        reject(dict(data, **patch))
    for patch in ({'launch': [-90, 90]}, {'left': -90}, {'right': 95}):
        damaged = deepcopy(data)
        start = next(x for _, x in damaged['states'] if x['phase']=='RUNNING' and
                     x['fresh'] and not x['updates'] and x['left'])
        assert (start['left'], start['right']) == (-95, 90)
        start.update(patch)
        reject(damaged)


def check(w, page):
    with TemporaryDirectory() as temp, web.Chrome(Path(temp)) as browser:
        browser.resize(980,900)
        for goal in (300,400,500):
            trial(w, browser, page, goal, 2, 1100)
            trial(w, browser, page, goal, 5, goal*5+100)
        for action in ('shorter','one_gap','keyup','seconds','limit','goal','burst'):
            trial(w, browser, page, 400, 5, 2100, action)
        print(browser.version)
