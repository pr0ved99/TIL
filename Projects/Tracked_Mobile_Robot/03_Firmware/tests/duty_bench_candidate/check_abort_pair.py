"""Delay a real mock-tab request past an ABORTED transition on a PC-only C pair."""
import json
from pathlib import Path
from select import select
from subprocess import PIPE, Popen
from tempfile import TemporaryDirectory

from verify import build, web


def check(w, chrome, html, case, tagged):
    js = chrome.evaluate
    chrome.page(html)
    js("""$('target').value='2'; $('mode').value='DOWN'; $('dir').value='R';
        $('lo').value=91; $('hi').value=93; $('step').value=1;
        $('form').dispatchEvent(new Event('input'))""")
    args = [w/'pair', 'stall_right', 1, -1, 91, 93, 1, 860, 64, 'ABORTED', 7500, 2]
    outputs, replies = [], []
    delayed = terminal = title = None
    follow = None
    valid = case in ('hold', 'release', 'both')
    marked = tagged and valid
    with Popen(list(map(str, args)), cwd=w, stdin=PIPE, stdout=PIPE, bufsize=0) as p:
        try:
            while True:
                if not select([p.stdout], [], [], 4)[0]:
                    raise TimeoutError(case)
                line = p.stdout.readline().decode().strip()
                if not line:
                    break
                kind, _, data = line.partition(' ')
                if kind == 'OUTPUT':
                    outputs.append(int(data.split()[-1]))
                if kind == 'ACK':
                    ack = json.loads(data)
                    assert ack['finished_sel'] == 0
                    if not terminal:
                        assert ack['accepted'] and not ack.get('aborted_sel')
                        js(f'sim.receive({data})')
                        continue
                    assert not ack['accepted'] and not title
                    replies.append((ack['q'], ack.get('aborted_sel')))
                    js(f'sim.receive({data})')
                    if case == 'both' and ack['q'] == q:
                        assert ack.get('aborted_sel', 0) == int(marked)
                        continue
                    assert ack['q'] == q + int(case=='both')
                    assert ack.get('aborted_sel', 0) == int(marked and case!='both'), ack
                    before = js("$('phase').textContent")
                    assert before == ('중단 결과 확인 중' if marked else '결과 미확인'), before
                    js(f'sim.at+=1;sim.receive({terminal});sim.tick()')
                    title, again, extra = js("[$('phase').textContent,!$('again').hidden,sim.out.splice(0)]")
                    assert title == ('중단 · 정지 확인' if marked else '결과 미확인'), title
                    assert again == marked
                    # An invalid HOLD causes an immediate release; no new drive requests.
                    assert all(s.startswith('BV,RELEASE,') for s in extra) and len(extra) <= 1
                    if marked:
                        assert not extra
                    if case in ('hold', 'both') and marked:
                        assert js("document.querySelectorAll('details pre').length===1")
                        assert js("document.querySelector('details pre').textContent.split('\\n').length===20")
                        print(js("document.querySelector('details pre').textContent"))
                if kind != 'STATE':
                    continue
                ts, raw = data.split(' ', 1)
                t, state = int(ts), json.loads(raw)
                out = []
                if terminal:
                    assert title and state['phase'] == 'ABORTED'
                    js(f'sim.at={t};sim.receive({raw});sim.tick()')
                    assert js("!sim.out.length && $('arm').disabled")
                elif state['phase'] == 'ABORTED':
                    assert state['reason'] == 'stopped' and state['level'] == -92
                    assert not any(state[k] for k in ('ticket','left','right','lc','rc'))
                    assert delayed and 0 < t-start < 150 and state['fresh']
                    terminal = raw
                    js(f'sim.at={t}')
                    out = [delayed, follow] if follow else [delayed]
                elif case != 'release' or t != 2660:
                    # For RELEASE, omit one repeated state to shift the last HOLD 60 ms.
                    js(f'sim.at={t};sim.receive({raw});sim.tick()')
                    if t == 860:
                        js("$('arm').click()")
                        chrome.key('KeyS')
                    elif t > 860 and (t-860) % 360 == 0:
                        chrome.key('KeyS', True, True)
                    if state['phase'] == 'STOPPING' and case == 'release':
                        chrome.key('KeyS', False)
                    out = js("sim.out.splice(0)")
                    if state['phase'] == 'STOPPING':
                        assert not delayed and len(out) == 1
                        start, delayed = t, out.pop()
                        assert delayed.startswith('BV,' + ('RELEASE' if case=='release' else 'HOLD') + ',')
                        q = int(delayed.split(',q=')[1].split(',')[0])
                        if case == 'both':
                            chrome.key('KeyS', False)
                            follow, = js('sim.out.splice(0)')
                            assert follow.startswith('BV,RELEASE,') and f'q={q+1},' in follow
                        elif case == 'selection':
                            delayed = delayed.replace('sel=1', 'sel=2')
                        elif case == 'ticket':
                            delayed = delayed.replace(f"k={state['ticket']},", 'k=10000,')
                        elif case == 'skip':
                            delayed = delayed.replace(f'q={q},', f'q={q+1},')
                            q += 1
                p.stdin.write((''.join(s+'\n' for s in out)+'\n').encode())
            assert p.wait(timeout=3) == 0 and title
            assert outputs == [-93, -92, 0], outputs
            assert len(replies) == (2 if case=='both' else 1)
            print(case, '(q, aborted_sel)', replies, before, '->', title, outputs)
        finally:
            if p.poll() is None:
                p.kill()
            chrome.key('KeyS', False)


if __name__ == '__main__':
    with TemporaryDirectory() as tmp:
        w = Path(tmp)
        html = build(w)
        tagged = 'SENSOR-LINK 55' in html
        with web.Chrome(w) as chrome:
            for case in ('hold', 'release', 'selection', 'ticket', 'skip', 'both'):
                check(w, chrome, html, case, tagged)
