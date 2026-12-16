"""Replay 04/10 through the deployed page's connection callbacks, offline only."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from check_abort_order import CASES, history, replay
from check_next_screen import ESP, MOCK, span, web

BOARD = ESP.parents[3] / 'assets/logs/sensor_design/2026-12-16_sensor_link_55/board'


def main():
    measured = json.loads((BOARD/'page.json').read_text())
    src = span(ESP.read_text(), 'static const char PAGE[] =', '#else\nstatic const char PAGE[] =')
    html = ''.join(json.loads(line.strip().removesuffix(';')) for line in src.splitlines()[1:])
    assert sha256(html.encode()).hexdigest() == measured['page_sha256']
    assert measured['source_matched'] and measured['bin_matched'] and 'SENSOR-LINK 55' in html
    assert html.count('new WebSocket(') == 1 and html.count('connectPreview();') == 1
    # Register the fake WebSocket before the page loads. Only mock messages are used.
    html = html.replace('<script>', MOCK+'<script>', 1)
    html += """<script>
    trace.ws.onopen();
    const sim={get at(){return trace.ms},set at(t){trace.ms=t},
        receive:inject,tick:()=>trace.tick(),get out(){return trace.frames.slice(1)}};
    </script>"""
    with gzip.open(BOARD/'wait.jsonl.gz','rt') as f:
        captured = [x for _,_,x in map(json.loads, f) if x.get('kind') == 'pv_state']
    assert captured and all(x['phase']=='WAIT' and not x['offered'] for x in captured)
    # The read-only recorder replaces tickets with a presence flag. No ticket was offered.
    with TemporaryDirectory() as tmp, web.Chrome(Path(tmp)) as c:
        c.page(html)
        for row in captured:
            c.evaluate('trace.ms+=60;inject('+json.dumps(dict(row, ticket=0))+')')
        assert c.evaluate("""$('phase').textContent==='상태 대기' && $('arm').disabled &&
            $('pwm').textContent==='0‰ / 0‰' && trace.frames.join()==='HELLO'""")
        print('offline WAIT, 0/0, arm locked, recorded states', len(captured))
        for n, side, index, duty in ((4,1,55,46), (10,2,48,-53)):
            rows = history(n,side,index,duty)
            for case in CASES:
                replay(c,html,n,rows,case)
                assert c.evaluate("trace.opened===1 && trace.frames[0]==='HELLO'")
                c.evaluate("document.querySelector('details summary').click()")
                assert c.evaluate("""document.querySelector('details').open &&
                    document.querySelector('details pre').offsetHeight>0""")
        print('OK offline WAIT +', 2*len(CASES), 'replays with mock WebSocket and visible log')


if __name__ == '__main__':
    main()
