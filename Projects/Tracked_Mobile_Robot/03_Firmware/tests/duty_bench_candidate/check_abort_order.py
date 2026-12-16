"""Replay 54's recorded states with synthetic tab timing and ACKs. PC only."""
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from check_abort_reply import PATH
from verify import ESP, page, web

# Only an independent, matching, fresh, stopped ABORTED may confirm an early stop.
GOOD = '중단 · 정지 확인'
BAD = '결과 미확인'
CASES = {
    'hold': ('reply();finish()', GOOD),
    'release': ('reply();finish()', GOOD),
    'terminal_first': ('finish();reply()', GOOD),
    'both_ok': ('reply();sim.at+=148;reply({q:3,aborted_sel:0});sim.at+=1;finish()', GOOD),
    'both_timeout': ('reply();sim.at+=148;reply({q:3,aborted_sel:0});sim.at+=2;finish()', BAD),
    'both_bad_q': ('reply();reply({q:4,aborted_sel:0});finish()', BAD),
    'both_conflict': ('reply();reply({q:3,finished_sel:1,aborted_sel:0});finish()', BAD),
    'both_false_first': ('reply({aborted_sel:0});reply({q:3});finish()', BAD),
    'late_terminal_first': ('sim.at+=150;finish();reply()', BAD),
    'accepted': ('reply({accepted:true,aborted_sel:0});finish()', GOOD),
    '149ms': ('reply();sim.at+=149;finish()', GOOD),
    '150ms': ('reply();sim.at+=150;finish()', BAD),
    'old_state': ('sim.at+=100;reply();sim.at+=50;finish()', BAD),
    'old_ack': ('sim.at+=150;reply();finish()', BAD),
    'missing_state': ('reply();sim.at+=150;sim.tick()', BAD),
    'untagged': ('reply({aborted_sel:0});finish()', BAD),
    'ack_sel': ('reply({aborted_sel:2});finish()', BAD),
    'ack_type': ("reply({aborted_sel:'1'});finish()", BAD),
    'conflict': ('reply({finished_sel:1});finish()', BAD),
    'accepted_tag': ('reply({accepted:true});finish()', BAD),
    'wrong_q': ('reply({q:3});finish()', BAD),
    'dup': ('reply();reply();finish()', BAD),
    'boot': ('reply();finish({boot:1})', '연결 종료'),
    'session': ('reply();finish({session:1})', '연결 종료'),
    'owner': ('reply();finish({owner:1})', BAD),
    'selection': ('reply();finish({sel:2})', BAD),
    'target': ('reply();finish({target:0})', BAD),
    'level': ('reply();finish({level:50})', BAD),
    'index': ('reply();finish({index:1})', BAD),
    'bad_progress': ('reply();finish({index:61,level:40})', BAD),
    'proposed': ('reply();finish({proposed:100})', BAD),
    'ticket': ('reply();finish({ticket:21})', BAD),
    'empty_reason': ("reply();finish({reason:''})", BAD),
    'sides': ('reply();finish({sides:4})', BAD),
    'stale': ('reply();finish({fresh:false})', BAD),
    'left': ('reply();finish({left:1})', BAD),
    'right': ('reply();finish({right:-1})', BAD),
    'lc': ('reply();finish({lc:-10})', BAD),
    'rc': ('reply();finish({rc:10})', BAD),
    'pass': ("reply();finish({phase:'PASS'})", BAD),
    'stopping': ("reply();finish({phase:'STOPPING'})", BAD),
    'unconfirmed': ("reply();finish({phase:'UNCONFIRMED'})", '정지 미확인'),
}


def history(number, target, index, level):
    rows = []
    with gzip.open(PATH/f'bench{number:02d}.jsonl.gz', 'rt') as f:
        for _, _, x in map(json.loads, f):
            if x.get('kind') != 'pv_state' or x['phase'] not in ('RUNNING','STOPPING','ABORTED'):
                continue
            assert x['target'] == target and x['sel'] == 1 and x['owner'] != x['session']
            rows.append(dict(x, session=x['owner'], ticket=0))
            if x['phase'] == 'ABORTED':
                break
    last = rows[-1]
    assert (last['phase'],last['index'],last['level'],last['reason']) == ('ABORTED',index,level,'stopped')
    assert rows[-2]['phase'] == 'STOPPING'
    return rows


def replay(c, html, number, rows, case):
    side = rows[-1]['target']
    key, direction, select = ('KeyW','F','LEFT') if side == 1 else ('KeyS','R','RIGHT')
    c.page(html)
    js = c.evaluate
    js(f"""$('target').value='{side}';$('mode').value='DOWN';$('dir').value='{direction}';
        $('lo').value=40;$('hi').value=100;$('step').value=1;
        $('form').dispatchEvent(new Event('input'));
        window.base={{boot:{rows[0]['boot']},session:{rows[0]['owner']}}};
        sim.at=50;sim.receive({{...base,kind:'pv_state',owner:0,sel:0,target:0,phase:'READY',
        proposed:0,index:0,level:0,sides:0,reason:'',fresh:true,left:0,right:0,lc:0,rc:0,ticket:20}});
        $('arm').click();sim.at=60""")
    c.key(key)
    js("""sim.at=70;sim.receive({...base,kind:'pv_ack',q:1,accepted:true,finished_sel:0,aborted_sel:0})""")
    # Compress all intermediate states. Issue exactly one final HOLD or RELEASE.
    for i in range(0, len(rows)-2, 100):
        chunk = rows[i:min(i+100, len(rows)-2)]
        js('for(const row of '+json.dumps(chunk)+'){sim.at+=0.25;sim.receive(row)}')
    js('sim.at+=1;sim.receive('+json.dumps(dict(rows[-2],ticket=0 if case=='release' else 21))+')')
    if case == 'release' or case.startswith('both_'):
        c.key(key, False)
    js('window.endRow='+json.dumps(rows[-1]))
    js("""window.finish=(x={})=>sim.receive({...endRow,...x});
        window.reply=(x={})=>sim.receive({...base,kind:'pv_ack',q:2,accepted:false,finished_sel:0,aborted_sel:1,...x})""")
    actions, expected = CASES[case]
    js(actions)
    c.key(key, False)
    title,again,locked,log,ops = js("""[$('phase').textContent,!$('again').hidden,$('arm').disabled,
        document.querySelector('details pre')?.textContent,sim.out.map(s=>s.split(',')[1])]""")
    assert title == expected and locked and again == (title==GOOD), (case,title,log)
    assert ops[:2] == [select,'RELEASE' if case=='release' else 'HOLD']
    assert ops[2:] in ([], ['RELEASE'])
    if case.startswith('both_'):
        assert ops[2:] == ['RELEASE']
    elif title == GOOD:
        assert len(ops) == 2
    assert log and len(log.splitlines()) <= 20 and 'ticket' not in log and 'ACK q=' in log
    if case in ('hold','release','terminal_first','untagged'):
        assert ('ABORTED sel=' in log and (log.index('ACK q=2') < log.index('ABORTED sel=')) ==
                (case != 'terminal_first')), log
    if case == 'hold':
        print(log)
    print(f'bench{number:02d}',case,title)


if __name__ == '__main__':
    html = page(ESP.read_text())
    assert 'SENSOR-LINK 55' in html, 'Use review55.py for the staged version'
    with TemporaryDirectory() as tmp, web.Chrome(Path(tmp)) as c:
        for n, target, index, level in ((4,1,55,46),(10,2,48,-53)):
            rows = history(n,target,index,level)
            for case in CASES:
                replay(c,html,n,rows,case)
