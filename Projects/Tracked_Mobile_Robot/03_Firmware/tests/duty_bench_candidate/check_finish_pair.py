"""Delay a last message between the isolated browser and PC-only native pair."""
import json
from pathlib import Path
from select import select
from subprocess import PIPE, Popen
from tempfile import TemporaryDirectory

from verify import build, web


def run(w, chrome, html, delay):
    chrome.page(html)
    js = chrome.evaluate
    js("""$('target').value='0'; $('mode').value='RESTART'; $('lo').value=67; $('hi').value=75;
        $('form').dispatchEvent(new Event('input'))""")
    expiry = delay == 'EXPIRED'
    args = [w/'pair','ok',2,1,67,75,1,860,64,'ABORTED' if expiry else 'PASS',18800]
    request = reply = None
    completed = delayed = released = False
    trace = []
    with Popen(list(map(str, args)), cwd=w, stdin=PIPE, stdout=PIPE, bufsize=0) as p:
        try:
            while True:
                if not select([p.stdout], [], [], 4)[0]:
                    raise TimeoutError(delay)
                line = p.stdout.readline().decode().strip()
                if not line:
                    break
                kind, _, data = line.partition(' ')
                if kind == 'OUTPUT':
                    trace.append(int(data.split()[-1]))
                if kind == 'ACK':
                    x = json.loads(data)
                    if delayed and delay == 'ACK' and not completed:
                        assert not reply and x['accepted']
                        reply = x
                    else:
                        if completed:
                            assert not x['accepted'] and x['finished_sel'] == 1
                        js(f"sim.receive({data})")
                if kind != 'STATE':
                    continue
                ts, raw = data.split(' ', 1)
                t, state = int(ts), json.loads(raw)
                # Omit one repeat at zero to move the last HOLD to the next 60 ms slot.
                # A 120 ms gap stays inside the page's 150 ms state deadline.
                if delay == 'HOLD' and t == 14660:
                    assert state['index'] == 18 and not state['level']
                    p.stdin.write(b'\n')
                    continue
                js(f"sim.at={t};sim.receive({raw});sim.tick()")
                if t == 860:
                    js("$('arm').click()")
                    chrome.key('KeyW')
                elif t > 860 and (t-860)%360 == 0 and not released:
                    chrome.key('KeyW', True, True)
                stopping = state['phase'] == 'STOPPING' and state['index'] == 18
                if stopping and delay == 'RELEASE' and not released:
                    chrome.key('KeyW', False)
                    released = True
                out = js("sim.out.splice(0)")
                if completed:
                    assert not out, out
                if stopping and out and not delayed:
                    op = 'HOLD' if delay in ('ACK','EXPIRED') else delay
                    if out[-1].startswith('BV,'+op+','):
                        delayed = True
                        start = t
                        if delay != 'ACK':
                            request = out.pop()
                if expiry and state['phase'] == 'ABORTED' and not completed:
                    assert delayed and request and state['reason'] == 'hold_timeout',state
                    completed, elapsed = True, t - start
                if state['phase'] == 'PASS' and not completed:
                    assert delayed and not out
                    assert js("$('phase').textContent") == '마지막 응답 확인 중'
                    completed = True
                    elapsed = t - start
                    if delay == 'ACK':
                        assert reply
                        js(f"sim.receive({json.dumps(reply)})")
                    else:
                        assert request
                        out.append(request)
                p.stdin.write((''.join(s+'\n' for s in out)+'\n').encode())
            assert p.wait(timeout=2) == 0 and completed
            title = js("$('phase').textContent")
            if expiry:
                assert title == '중단 · 정지 확인', title
            else:
                assert title == ('시험 완료 · 정지 확인' if delay == 'ACK' else '보드 완료 · 정지 확인'), title
            assert trace == [value for v in range(67,76) for value in (v,0)]
            print(delay, elapsed, 'ms', title, len(trace), 'transitions', flush=True)
        finally:
            if p.poll() is None:
                p.kill()
            chrome.key('KeyW', False)


if __name__ == '__main__':
    with TemporaryDirectory() as tmp:
        w = Path(tmp)
        html = build(w)
        with web.Chrome(w) as chrome:
            for delay in ('ACK','HOLD','RELEASE','EXPIRED'):
                run(w,chrome,html,delay)
