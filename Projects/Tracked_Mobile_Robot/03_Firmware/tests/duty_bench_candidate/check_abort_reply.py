"""Replay the observed DOWN states on both tracks, varying the order of synthetic owner ACKs.

The observer did not receive owner ACKs. These cases demonstrate a possible
ordering, not the actual browser traffic. No live sockets or board access.
"""
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from verify import ESP, page, web

PATH = Path(__file__).resolve().parents[3] / 'assets/logs/sensor_design/2026-12-16_sensor_link_54/board'


def run(c, html, frames, reply):
    side = frames[-1]['target']
    direction, key = ('F', 'KeyW') if side == 1 else ('R', 'KeyS')
    op = 'LEFT' if side == 1 else 'RIGHT'
    c.page(html)
    js = c.evaluate
    js(f"""$('target').value='{side}'; $('mode').value='DOWN'; $('dir').value='{direction}';
        $('lo').value=40; $('hi').value=100; $('step').value=1;
        $('form').dispatchEvent(new Event('input'));""")
    js('window.init='+json.dumps(dict(boot=frames[0]['boot'], session=frames[0]['owner'])))
    js("""sim.at=50;sim.receive({...init,kind:'pv_state',owner:0,sel:0,target:0,phase:'READY',
        proposed:0,index:0,level:0,sides:0,reason:'',fresh:true,left:0,right:0,lc:0,rc:0,ticket:20});
        $('arm').click();sim.at=60""")
    c.key(key)
    js("sim.at=70;sim.receive({...init,kind:'pv_ack',q:1,accepted:true})")
    for i in range(0,len(frames)-1,50):
        chunk = frames[:-1][i:i+50]
        js("for(const x of "+json.dumps(chunk)+"){sim.at+=0.25;sim.receive(x)}")
    assert js("$('counter').textContent") == f"{frames[-1]['index']} / 62"
    assert js("sim.out.map(x=>x.split(',')[1])") == [op, "HOLD"]
    finish = 'sim.at+=10;sim.receive('+json.dumps(frames[-1])+')'
    ack = "sim.at+=10;sim.receive({...init,kind:'pv_ack',q:2,finished_sel:0,accepted:" + ('true' if reply=='accepted' else 'false') + '})'
    if reply=='terminal_first':
        js(finish)
        js(ack)
    else:
        js(ack)
        js(finish)
    title, hint, locked, ops = js("""[$('phase').textContent,$('hint').textContent,
        $('arm').disabled,sim.out.map(x=>x.split(',')[1])]""")
    print(reply,title,hint,ops)
    assert locked and ops.count(op)==1
    if reply=='rejected':
        assert title=='결과 미확인' and hint=='요청 거절 또는 응답 형식 오류'
    else:
        assert title=='중단 · 정지 확인'
    c.key(key,False)


def replay(c, path, side, index, duty):
    frames = []
    with gzip.open(path, 'rt') as f:
        for _, _, x in map(json.loads,f):
            if x.get('kind')!='pv_state' or x['phase'] not in ('RUNNING','STOPPING','ABORTED'):
                continue
            assert x['target']==side and x['sel']==1
            # Synthetic owner and one final hold ticket, compressed inter-frame times.
            x.update(session=x['owner'],ticket=21 if x['phase']=='STOPPING' else 0)
            frames.append(x)
            if x['phase']=='ABORTED':
                break
    assert frames[-1]['reason']=='stopped' and frames[-1]['phase']=='ABORTED'
    assert frames[-1]['index'] == index and frames[-1]['level'] == duty
    for reply in ('accepted','terminal_first','rejected'):
        run(c,page(ESP.read_text()),frames,reply)


if __name__=='__main__':
    with TemporaryDirectory() as tmp, web.Chrome(Path(tmp)) as c:
        replay(c, PATH / 'bench04.jsonl.gz', 1, 55, 46)
        replay(c, PATH / 'bench10.jsonl.gz', 2, 48, -53)
