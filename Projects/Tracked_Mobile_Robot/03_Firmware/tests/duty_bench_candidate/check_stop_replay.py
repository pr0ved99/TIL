"""Replay the observer's reverse sweeps through the UI in a networkless Chrome test.
Synthetic inputs: owner session, initial ticket & ACK, compressed times. This tests
rendering of the recorded state sequence, not the original operator's socket.
"""
import gzip
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from verify import ESP, page, web


def replay(chrome, html, path, side, final, expected):
    with (gzip.open(path, 'rt') if path.suffix == '.gz' else path.open()) as stream:
        rows = [x for _, _, x in map(json.loads, stream)
                if x.get('kind') == 'pv_state' and x['phase'] in
                ('RUNNING', 'STOPPING', 'UNCONFIRMED', 'ABORTED', 'PASS')]
    assert rows[-1]['phase'] == final
    assert all(r['sel'] == 1 and r['target'] == side and r['owner'] == rows[0]['owner']
               and r['boot'] == rows[0]['boot'] for r in rows)
    # Replace observer session with owner session in the mock and disable HOLD tickets.
    for row in rows:
        row.update(session=row['owner'], ticket=0)
    chrome.page(html)
    js = chrome.evaluate
    js(f"""$('target').value='{side}'; $('mode').value='DOWN'; $('dir').value='R';
        $('lo').value=35; $('hi').value=65; $('step').value=1;
        $('form').dispatchEvent(new Event('input'));
        window.init={{boot:{rows[0]['boot']},session:{rows[0]['owner']}}};
        sim.at=50; sim.receive({{...init,kind:'pv_state',owner:0,sel:0,target:0,phase:'READY',
          proposed:0,index:0,level:0,sides:0,reason:'',fresh:true,left:0,right:0,lc:0,rc:0,ticket:20}});
        $('arm').click(); sim.at=60;""")
    chrome.key('KeyS')
    js("sim.at=70;sim.receive({...init,kind:'pv_ack',q:1,accepted:true});")
    for i in range(0, len(rows), 50):
        js("for (const x of "+json.dumps(rows[i:i+50])+") {sim.at+=0.25;sim.receive(x)}")
    title, hint, hidden, locked = js("[$('phase').textContent,$('hint').textContent,"
                                      "$('again').hidden,$('arm').disabled]")
    print(path.name, final, title, hint, "next_hidden", hidden, "arm_locked", locked)
    assert title == expected and hidden == (final == 'UNCONFIRMED') and locked
    chrome.key('KeyS', False)


if __name__ == '__main__':
    html = page(ESP.read_text())
    with TemporaryDirectory() as tmp, web.Chrome(Path(tmp)) as chrome:
        for n, side, final, title in ((2, 1, 'ABORTED', '중단 · 정지 확인'),
                                      (3, 2, 'UNCONFIRMED', '정지 미확인')):
            path = Path(sys.argv[1])/f'run{n:02d}.jsonl'
            replay(chrome, html, path if path.exists() else path.with_suffix('.jsonl.gz'),
                   side, final, title)
