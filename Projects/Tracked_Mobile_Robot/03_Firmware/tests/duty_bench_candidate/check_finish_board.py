"""Send a final in-flight request to the native PC pair only, after a real model PASS."""
import json
from pathlib import Path
import select
from subprocess import PIPE, Popen
from tempfile import TemporaryDirectory

from verify import build


def test(w, case):
    cmd = [w/'pair', 'ok', 2, 1, 67, 75, 1, 860, 64, 'PASS', 20500]
    q = last = 0
    sent = done = False
    previous = None
    outputs = []
    with Popen(list(map(str, cmd)), cwd=w, stdin=PIPE, stdout=PIPE, bufsize=0) as proc:
        try:
            while True:
                if not select.select([proc.stdout], [], [], 3)[0]:
                    raise TimeoutError(case)
                line = proc.stdout.readline().decode().strip()
                if not line:
                    break
                kind, _, data = line.partition(' ')
                if kind == 'OUTPUT':
                    outputs.append(int(data.split()[-1]))
                if kind == 'ACK':
                    msg = json.loads(data)
                    if sent:
                        assert not msg['accepted'] and msg['q'] == q, msg
                        assert msg['finished_sel'] == (1 if case in ('hold','release') else 0), msg
                        done = True
                    else:
                        assert msg['accepted'] and not msg['finished_sel'], msg
                if kind != 'STATE':
                    continue
                t, raw = data.split(' ', 1)
                t, x = int(t), json.loads(raw)
                text = ''
                origin = f"b={x['boot']},s={x['session']}"
                if x['phase'] == 'PASS':
                    if not sent:
                        assert previous and previous['ticket'] and previous['index'] == 18
                        sent = True
                        q += 2 if case == 'skip' else 1
                        key = previous['ticket'] + (100 if case == 'ticket' else 0)
                        sel = 2 if case == 'selection' else 1
                        op = 'RELEASE' if case == 'release' else 'HOLD'
                        arg = '' if op == 'RELEASE' else f',k={key}'
                        text = f'BV,{op},{origin},q={q}{arg},sel={sel}'
                    assert x['index'] == 18 and x['fresh'] and not x['ticket']
                    assert not any(x[k] for k in ('left','right','lc','rc','level'))
                elif t == 860:
                    q, last = 1, t
                    text = f"BV,SELECT,{origin},q=1,k={x['ticket']},m=RESTART,d=F,lo=67,hi=75,step=1"
                elif q and x['ticket'] and t-last >= 100:
                    q += 1
                    last = t
                    text = f"BV,HOLD,{origin},q={q},k={x['ticket']},sel=1"
                previous = x
                proc.stdin.write(((text+'\n' if text else '')+'\n').encode())
            assert proc.wait(timeout=2) == 0 and done
            assert outputs == [v for p in range(67,76) for v in (p,0)]
            print(case, 'rejected after PASS, finished_sel', msg['finished_sel'], 'no extra PWM')
        finally:
            if proc.poll() is None:
                proc.kill()


if __name__ == '__main__':
    with TemporaryDirectory() as d:
        w = Path(d)
        build(w)
        for case in ('hold','release','selection','skip','ticket'):
            test(w,case)
