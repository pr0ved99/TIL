"""In-memory UART + host C. Never write into a board project or open a device."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import argparse
import csv
import hashlib
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FW = HERE.parents[1]
sys.path.insert(0, str(HERE.parent/'split_pi_107'))
import check107 as previous
from check107 import base, Case, Client, ForwardPI, installed, run
from room02_profile import at, profile

MODE = 'PI_ROOM'


def read_sources(guide):
    expected = {}
    text = {}
    for row in (HERE/'sources.txt').read_text().splitlines():
        before, after, name = row.split()
        expected[name] = after
        if guide:
            raw = subprocess.check_output(['git', 'show', 'b758f0e4:./'+name], cwd=FW)
            assert hashlib.sha256(raw).hexdigest() == before, name
        else:
            raw = (FW/name).read_bytes()
        text[name] = raw.decode().splitlines(keepends=True)
    if guide:
        for block in (HERE/'README.md').read_text().split('\n### ')[1:]:
            match = re.search(r'\[(\d+)(?:~(\d+))?행\]\(../../([^#]+)#L(\d+)\) 교체', block)
            assert match and match[1] == match[4], block[:100]
            code, = re.findall(r'```c\n(.*?)```', block, re.S)
            text[match[3]][int(match[1])-1:int(match[2] or match[1])] = code.splitlines(keepends=True)
    result = {}
    for name, lines in text.items():
        code = ''.join(lines)
        raw = code.encode()
        if hashlib.sha256(raw).hexdigest() != expected[name]:
            # Allow a missing final LF in a hand-entered file. Test the actual bytes.
            assert not guide and not raw.endswith(b'\n'), name
            assert hashlib.sha256(raw + b'\n').hexdigest() == expected[name], name
            print('Missing final LF:', name, file=sys.stderr)
        result[FW/name] = code
    return result


def instrument(work):
    # The host fixture excludes server_start. Supply a chunk sink in place of HTTP.
    esp = work/'esp.c'
    src = esp.read_text()
    change = base.c.change
    src = change(src, 'static unsigned mock_lock_depth;', r'''static unsigned mock_lock_depth;
static FILE *sink114;
static esp_err_t httpd_resp_send_chunk(httpd_req_t *req,const char *data,int len) {
    (void)req;
    CHECK(!mock_lock_depth && sink114);
    if (!data) return len == 0 ? ESP_OK : ESP_FAIL;
    CHECK(len>0 && fwrite(data,1,(size_t)len,sink114)==(size_t)len);
    return ESP_OK;
}''')
    src = change(src, '    printf("OBSERVER %s\\n",view);', r'''    printf("OBSERVER %s\n",view);
    sink114=fopen("record.csv","w");
    CHECK(sink114);
    const bool exported=preview_owner.plan.ctl==MODE114_ROOM && dp.corrections &&
                         (dp.phase==DP_PASS || dp.phase==DP_ABORTED);
    CHECK((room114_get(NULL)==ESP_OK)==exported);
    CHECK(!fclose(sink114));
    sink114=NULL;''')
    src = change(src, '    char state[448], line[320];', '''    char state[448], line[320];
    if (!preview_owner.finished) CHECK(room114_get(NULL) != ESP_OK);''')
    esp.write_text(src)
    stm=work/'stm.c'
    stm.write_text(change(stm.read_text(), 'ms=CASE("tick_wrap")',
                          'ms=CASE("in_run_wrap") ? UINT32_MAX-4000U : CASE("tick_wrap")'))
    lanes = work/'lanes69.inc'
    lanes.write_text(change(lanes.read_text(), 'enqueue(&to_stm,body,strlen(body),0);', """
    unsigned delay = !strncmp(scenario,"phase_",6) && strstr(body,"DUTY_START,") ?
                     (unsigned)atoi(scenario+6) : 0U;
    enqueue(&to_stm,body,strlen(body),delay);"""))
    lanes.write_text(change(lanes.read_text(), '        if (drive && reports69==10) {', '''
        if (drive && reports69==10) {
            if (CASE("wrong_id")) mutate(uart,",id=0,",",id=1,");
            if (CASE("wrong_left")) {char *x=strstr(uart,",lg="); assert(x); x[4]='9';}
            if (CASE("wrong_right")) mutate(uart,",rg=500,",",rg=499,");
            if (CASE("wrong_time")) {char *x=strstr(uart,",at="); assert(x); x[4]='9';}'''))


def build(work, sources):
    files = installed()
    files.update(sources)
    for path, source in sources.items():
        if path.name.startswith('speed_controller.'):
            (work/path.name).write_text(source)
    native_run = subprocess.run

    def host(args, *rest, **kwargs):
        original = FW/'stm32_uart_mvp/Core/Src/speed_controller.c'
        if original in args:
            instrument(work)
            args = [work/original.name if p == original else p for p in args]
        return native_run(args, *rest, **kwargs)

    with patch.object(subprocess, 'run', host):
        page = base.prev.build(work, files)
    assert "connect-src 'none'" in page and 'WebSocket(' not in page and 'SENSOR-LINK 114' in page
    for path, source in sources.items():
        if path.name != 'wifi_link_main.c':
            assert (work/path.name).read_text() == source
        else:
            assert '.uri = "/api/room02.csv", .method = HTTP_GET, .handler = room114_get' in source
    return page


class WrapClient(Client):
    def message(self, t, x):
        from dataclasses import replace
        # The harness argv uses relative time. STATE and HOLD use absolute time.
        if self.case.at == 845:
            self.case = replace(self.case, at=845 + 2**32 - 1001)
        return super().message(t, x)


def verify_table(work, sources):
    """Read the exact two pure helpers in isolation and compare at all edges."""
    plan = profile()
    for p, src in sources.items():
        if p.name not in ('speed_controller.h', 'wifi_link_main.c'):
            continue
        begin = src.index('typedef struct { uint16_t id, left, right; } room_goal_t;')
        end = src.index('\n}', begin) + 2
        helper = '#include <stdint.h>\n#include <stdio.h>\n' + src[begin:end]
        (work/'table.c').write_text(helper + r'''
int main(void) {
    for (unsigned i=0; i<=5001; ++i) {
        room_goal_t x = room114(i);
        printf("%u %u %u\n", (unsigned)x.id, (unsigned)x.left, (unsigned)x.right);
    }
}
''')
        subprocess.run(['gcc', '-std=c11', '-Wall', '-Werror', 'table.c', '-o', 'table'],
                       cwd=work, check=True)
        rows = subprocess.check_output([work/'table'], text=True).splitlines()
        assert len(rows) == 5002
        for ms, line in enumerate(rows):
            q = at(plan, ms)
            assert tuple(map(int, line.split())) == ((q.number, *q.pair) if q else (0, 0, 0))
    worst = ('DRIVE,arm=4294967295,lc=2147483647,rc=2147483647,lp=100,rp=100,'
             'id=172,lg=500,rg=500,at=4294967295,t_ms=4294967295')
    assert len(worst)<128 and len('N,5,500,47,'+worst+'\n')<512
    print('Both C tables vs archived goals, 0..5001 ms OK')


def exported(work):
    with (work/'record.csv').open() as stream:
        return [{k: v if k=='phase' else int(v) for k,v in r.items()} for r in csv.DictReader(stream)]


def normal(work, name, chunk=64):
    case = Case(name, 500, at=845 if name == 'esp_wrap' else 860, chunk=chunk)
    client = (WrapClient if name == 'esp_wrap' else Client)(case, MODE)
    lines = client.run(work)
    rows = exported(work)
    final = client.states[-1][1]
    assert final['phase']=='PASS' and final['index']==2 and final['fresh']
    assert final['ctl']==MODE and final['updates']==len(rows)==47
    assert all(final[k]==0 for k in ('left','right','lc','rc'))
    writes = base.test.outputs(lines)
    assert writes[0][1:]==(90,90) and writes[-1][1:]==(0,0)
    # HAL_Delay advances the mock STM clock during zero PWM and DIR setup.
    assert 4998 <= writes[-1][0]-writes[0][0] <= 5000
    assert all(0<=v<=100 for _,l,r in writes for v in (l,r))
    first, last = [int(s.split('t_ms=')[1]) for s in lines if s.startswith('RX ') and 'DUTY_POINT,' in s]
    assert (last-first) % 2**32 == 5000
    wire = [s.split(' ',2)[2] for s in lines if s.startswith('RX ') and ',DRIVE,' in s]
    assert len(wire)==len(rows)
    model, plan, hit = ForwardPI(), profile(), False
    states = [[0, 0, 500, 500, 0]]
    for i,(r,frame) in enumerate(zip(rows,wire),1):
        fields=frame.split(',')
        assert fields[:5]==['N','5','500',str(i),'DRIVE']
        x={k: int(v) for k,v in (kv.split('=') for kv in fields[5:])}
        assert (r['n'],r['count'],r['phase'],r['first_ms'])==(i,len(rows),'PASS',first)
        assert [r[k] for k in ('boot','session','sel','arm')]==[final['boot'],final['owner'],final['sel'],x['arm']]
        ms = (x['t_ms']-first) % 2**32
        applied = (x['at']-first) % 2**32
        assert (r['ms'], r['applied_ms'])==(ms, applied) and 300<=ms<=applied<5000
        assert applied-ms<=20 and (i==1 or 100<=ms-rows[i-2]['ms']<=120)
        q=at(plan, ms)
        assert (r['source'], r['goal_L'], r['goal_R'])==(x['id'],x['lg'],x['rg'])==(q.number,*q.pair)
        assert (r['cps_L'],r['cps_R'])==(x['lc'],x['rc'])
        model.receive(ms,ms,q.pair)
        assert model.update(ms,(x['lc'],x['rc']))==(x['lp'],x['rp'])==(r['pm_L'],r['pm_R'])
        assert not model.closed
        hit |= q.number==169
        states.append([ms, q.number, *q.pair, int(hit)])
    for _,state in client.states:
        if state.get('ctl') == MODE:
            assert state['path'] == states[state['updates']]
    for side in 'LR':
        assert final['cap'+side] == sum(r['pm_'+side]==100 for r in rows)
    if name=='phase_80':
        assert not hit and min(r['goal_R'] for r in rows)==243
    if name=='phase_50':
        assert hit and rows[-1]['source']==171
    if name=='in_run_wrap':
        assert first>last
    if name=='tick_boundary':
        assert any(r['applied_ms']>r['ms'] for r in rows)
    print(name, chunk, 'PASS, 47 DRIVE and CSV rows match PC reference, last', final['path'])


def faults(work):
    cases = [('release','released'), ('no_right','no_start'), ('late_stall','stopped'),
             ('reverse','reverse'), ('mode_keep','stm_rejected'), ('mode_start','stm_rejected'),
             ('mode_drive','speed_tag'), ('no_keep','ack_timeout'), ('stop_tel_lost','stop_timeout'),
             ('late_estop','stm_rejected'), ('drop_report','bad_tel'), ('phase_75','rx_start')]
    cases += [(name,'speed_report') for name in ('wrong_id','wrong_left','wrong_right','wrong_time')]
    cases += [(name,'speed_tag') for name in ('duplicate','skip','extra','padded')]
    for name, reason in cases:
        phase = 'UNCONFIRMED' if name in ('stop_tel_lost','late_estop') else 'ABORTED'
        client=Client(Case(name,500,phase=phase),MODE)
        lines=client.run(work)
        state=client.states[-1][1]
        assert (state['phase'], state['reason'])==(phase,reason), (name, state)
        writes=base.test.outputs(lines)
        assert not writes or writes[-1][1:]==(0,0)
        if name=='phase_75':
            assert not writes
        log=exported(work)
        assert len(log)==(0 if phase=='UNCONFIRMED' else state['updates'])
        assert all(r['phase']==phase and r['n']==i for i,r in enumerate(log,1))
        if name.startswith('wrong_') or name in ('duplicate','skip','padded'):
            assert state['updates']==9
        print(name,phase,reason,'exported',len(log))
    for goal,start in [(-500,90),(320,90),(280,70),(230,70),(500,70),(500,100)]:
        run(work,'invalid500',goal,MODE,'IDLE',start)
    print('6 invalid starts rejected, no output')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--guide',action='store_true',help='reconstruct in a temporary folder')
    args=parser.parse_args()
    if not __debug__:
        raise RuntimeError('Assertions required')
    src=read_sources(args.guide)
    print('Input:', '114 guide on b758f0e4' if args.guide else 'saved files')
    with TemporaryDirectory() as tmp:
        work=Path(tmp)
        verify_table(work,src)
        build(work,src)
        for name in ('steady','tick_boundary','tick_wrap','in_run_wrap','esp_wrap','phase_50','phase_80'):
            normal(work,name)
        normal(work,'steady',9)
        faults(work)
        for mode,tag,floor in previous.PROFILES:
            for chunk in (64,9):
                previous.check_normal(work,mode,tag,floor,chunk)
            previous.check_faults(work,mode)
            print(mode,'17 regression cases OK')
        for goal in (280,300,320,-280,-300,-320):
            for mode in ('OFF','P','PI'):
                run(work,goal=goal,mode=mode)
        run(work)
        print('19 equal-target regression cases OK')


if __name__=='__main__':
    main()
