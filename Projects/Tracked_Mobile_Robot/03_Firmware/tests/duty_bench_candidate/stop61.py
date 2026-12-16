"""SENSOR-LINK 61. Replay stop windows in a temporary native host build only."""
import argparse
from collections import Counter
import csv
import gzip
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from unittest.mock import patch

import timing57
from trace58 import summarize
import verify

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LOGS = ROOT/'assets/logs/sensor_design'
OUT = LOGS/'2026-12-16_sensor_link_61'
GLOBS = {53:'run*.jsonl.gz', 54:'board/bench*.jsonl.gz', 55:'left_forward/left.jsonl.gz',
         59:'left_forward/observer.jsonl.gz', 60:'observer.jsonl.gz'}
ESP = verify.ESP
SOURCE = (HERE/'stop61.c.in').read_text()
NATIVE = verify.native
BASE = (300, 1)
PROPOSED = (500, 2)


def capture(file, number):
    if number != 59:
        timing57.check_hash(file, file.parent/('raw.sha256' if number==53 else 'evidence.sha256'))
    with gzip.open(file, 'rt') as stream:
        rows = list(map(json.loads,stream))
    starts = [i for i,(_,_,r) in enumerate(rows) if r.get('phase')=='RUNNING']
    if not starts:
        return None
    states = [r for _,_,r in rows[starts[0]:] if r.get('kind')=='pv_state']
    final = states[-1]
    assert final['phase'] in ('ABORTED','PASS','UNCONFIRMED')
    assert len({(r['boot'],r['session'],r['owner'],r['sel'],r.get('target')) for r in states})==1
    # Isolate the last ARMED -> matching DISARM command. A previous DISARM
    # can still be reported while the next ARM is pending.
    tel = {}
    max_key = -1
    for _,_,x in rows[starts[0]:]:
        if x.get('source')!='STM_UART':
            continue
        if x['boot_id']!=final['boot'] or x['tel_count']<max_key:
            break
        max_key = x['tel_count']
        prev = tel.setdefault(max_key,x)
        assert all(prev[k]==x[k] for k in timing57.KEYS)
        assert timing57.esp_rx(prev)==timing57.esp_rx(x)
    armed = max(k for k,x in tel.items() if x['state']=='ARMED')
    seq = tel[armed]['encoder_arm_seq']
    if not seq:   # ARM invalidates the previous encoder sample until a new read.
        seq = tel[armed]['last_seq']
    k0 = next(k for k,x in tel.items() if k>armed and x['reason']=='DISARM'
              and x['state']=='DISARMED' and x['last_seq']==seq+4094)
    before = tel[k0-1]
    group = [tel[k] for k in range(k0,k0+8)]
    assert all(x['stm_connected'] and not x['stm_stale'] and x['encoder_valid'] and
               x['state']=='DISARMED' and x['reason']=='DISARM' and x['last_seq']==seq+4094 and
               x['encoder_arm_valid'] and x['encoder_arm_seq']==seq and
               x['stm_t_ms']-x['encoder_t_ms']<=20 and
               not any(x[k] for k in ('left_pwm','right_pwm','vx_mmps','w_mradps')) for x in group)
    assert all(b['stm_t_ms']-a['stm_t_ms']==100 for a,b in zip(group,group[1:]))
    first = group[0]
    rx = [timing57.esp_rx(x)-timing57.esp_rx(first) for x in group]
    assert all(a<b for a,b in zip(rx,rx[1:]))
    stamp = None
    if number in (59,60):
        report = summarize(rows)
        assert report==json.loads((file.parent/'decoded.json').read_text())
        stamp = report['timing']
        assert stamp['arm_seq']==seq and first['stm_t_ms']==stamp['off_stm']
        assert stamp['off_esp']==timing57.esp_rx(first)
        assert 0<stamp['write_to_ack_ms']<=stamp['write_to_off_ms']<300
    def zero(x):
        return not x['left_cps'] and not x['right_cps']
    def counts(x):
        return (x['left_count'],x['right_count'])
    one = next(i for i,x in enumerate(group) if zero(x))
    pair = next(i for i in range(1,len(group)) if zero(group[i-1]) and
                zero(group[i]) and counts(group[i-1])==counts(group[i]))
    later = lambda i: any(not zero(x) or counts(x)!=counts(group[i]) for x in group[i+1:])
    name = str(number)+'-'+file.name.split('.')[0].removeprefix('run').removeprefix('bench')
    return dict(id=name, file=file, target=final.get('target') or 0, final=final['phase'],
                reason=final['reason'], group=group, before=before, rx=rx, stamp=stamp,
                one=one, pair=pair, after1=later(one), after2=later(pair),
                counter_change=any((x['err'],x['drop'])!=(before['err'],before['drop']) for x in group))


def initializer(run):
    def literal(x):
        text = timing57.tel_literal(x)
        return text[:-1]+f",.left_count={int(x['left_count'])},.right_count={int(x['right_count'])}"+"}"
    stamp,prev = run['stamp'],run['before']
    ack = stamp['ack_stm'] if stamp else run['group'][0]['encoder_t_ms']
    rx = ','.join(map(str,run['rx']))
    telem = ',\n'.join(map(literal,run['group']))
    return ('{'+f'"{run["id"]}",{run["target"]},{stamp["write_to_off_ms"] if stamp else 0},'
            f'{stamp["write_to_ack_ms"] if stamp else 0},{ack},{prev["err"]},{prev["drop"]},'
            f'{int(bool(stamp))},{int(run["final"]=="PASS")},'+'{'+rx+'},{'+telem+'}}')


def host_source(runs, *args, **kwargs):
    # For 300/1 the original dp_tel branch runs unmodified. The other modes
    # insert a separate proof check, without editing the dispatch or ACK code.
    source = NATIVE(*args, **kwargs)
    check,tests = SOURCE.split('/* HOST TESTS */')
    def sub(anchor, text):
        nonlocal source
        source = verify.change(source,anchor,text)
    sub('    const char *failure;\n} dp;', '''    const char *failure;
    bool zero61, off61;
    uint32_t tick61;
    int64_t l61, r61;
} dp;''')
    anchor = 'static void dp_expire(uint64_t now)\n{'
    sub(anchor,check+'\n'+anchor)
    sub('dp.waiting && now - dp.sent_at >= WIFI_CONTROL_STOP_CONFIRM_MS',
        'dp.waiting && now - dp.sent_at >= window61()')
    # Any rejected sample between two valid zeros must break the streak.
    anchor = '    uint32_t elapsed = t->t_ms - dp.last_tel_tick;'
    sub(anchor,'''    const bool previous61 = dp.zero61;
    dp.zero61 = false;
'''+anchor)
    anchor = '    if (dp.phase == DP_STOP_TEL && dp_zero(t) && !strcmp(t->state, "DISARMED") &&'
    sub(anchor,'''    if (dp.phase == DP_STOP_TEL && (need61 != 1 || limit61 != 300)) {
        dp.zero61 = previous61;
        if (observe61(t, now))
            dp.phase = dp.calculated && !dp.failure ? DP_PASS : DP_ABORTED;
        return;
    }
'''+anchor)
    tests = tests.replace('/* CAPTURES */',',\n'.join(map(initializer,runs)))
    anchor = 'void pc_launch(unsigned offset)\n{'
    sub(anchor, tests+'\n'+anchor+'''
    if (getenv("REPLAY61")) { experiment61(); exit(0); }''')
    return source


def proof61(trace, rows):
    """Independent check for the host experiment only. A late t58 alone is insufficient."""
    if len(rows)<2 or not (0 <= trace['write_to_ack_ms'] <= trace['write_to_off_ms'] < 300
                           and trace['write_to_end_ms'] < 500):
        return False
    a,b=rows[-2:]
    # ESP receipt time, STM report time, sample tick, sequence, counts, eligible.
    return (a[6]==b[6]==1 and a[3]==b[3]==trace['arm_seq']+4094
            and trace['ack_esp']<=a[0]<b[0]==trace['end_esp']
            and b[1]-a[1]==100 and a[4:6]==b[4:6]
            and all(0<=x[1]-x[2]<=20 and 0<=x[2]-trace['ack_stm']<500 for x in (a,b)))


def mock_observer(src):
    from check_trace58 import sample_observer
    anchor='    preview_tel_locked(&parsed);'
    src=verify.change(src,anchor,anchor+r'''
    if (dp.phase>=DP_STOP_TEL) {
        FILE *f=fopen("proof61.txt","a");
        assert(f);
        fprintf(f,"%" PRIu64 " %" PRIu32 " %" PRIu32 " %" PRIu32
                  " %" PRId64 " %" PRId64 " %d\n",wifi_control_now(),
                parsed.t_ms,parsed.encoder_t_ms,parsed.last_seq,parsed.left_count,parsed.right_count,
                parsed.encoder_valid && dp_zero(&parsed) && !strcmp(parsed.state,"DISARMED")
                && !strcmp(parsed.reason,"DISARM"));
        fclose(f);
    }''')
    return sample_observer(src)


def host(runs, browser):
    results,strict = {},{}
    with TemporaryDirectory() as temp:
        work = Path(temp)
        def temporary_source(*a,**kw):
            src=host_source(runs,*a,**kw)
            if browser:
                return mock_observer(src)
            return src
        with patch.object(verify,'native',temporary_source):
            html=verify.build(work)
        cmd = [str(work/'pair'),'ok','0','1','91','93','1','860','64','PASS','1','1']
        output = subprocess.check_output(cmd,cwd=work,env={'REPLAY61':'1'},text=True,timeout=15)
        assert output.count('FAULTS ')==1
        for line in output.splitlines():
            kind, name, *numbers = line.split()
            if kind=='FAULTS':
                print(line)
            elif kind=='STRICT':
                strict[name]=int(numbers[0])
            else:
                assert kind=='RUN'
                limit,needed,first,last,ok,total,late = map(int,numbers)
                results.setdefault((limit,needed),{})[name]=(first,last,ok,total,late)
        if browser:
            browser_tests(work,html)
    return results,strict


def browser_tests(work,html):
    # Keep Chrome's existing rendered page, owner protocol and UART pair. Each
    # terminal t58 is read from a mock observer, never from a board.
    cases = [('ok','PASS'), ('keyup','ABORTED'), ('blur','ABORTED'),
             ('space','ABORTED'), ('stop_ack_lost','UNCONFIRMED'),
             ('stop_tel_lost','UNCONFIRMED'), ('estop_run','UNCONFIRMED')]
    def exercise(directory,page):
        stats={}
        with verify.web.Chrome(directory) as chrome:
            for case, result in cases:
                log=directory/'observer.txt'
                log.unlink(missing_ok=True)
                proof=directory/'proof61.txt'
                proof.unlink(missing_ok=True)
                out=verify.run(directory,chrome,page,case,'DOWN',sign=1,lo=100,hi=100,
                               want=result,target=1)
                events=[]
                for line in log.read_text().splitlines():
                    t, raw=line.split(' ',1)
                    events.append((None,int(t)/1000,json.loads(raw)))
                last=events[-1][2]
                assert last['phase']==result
                trace=decode(last['t58'])
                try:
                    summarize(events)
                    reader='accepted'
                except ValueError as ex:
                    assert str(ex)=='confirmed result lacks timely proof'
                    reader='old_limit'
                if directory==work and result!='UNCONFIRMED':
                    tel=[list(map(int,line.split())) for line in proof.read_text().splitlines()]
                    tel=[r for r in tel if r[0]<=trace['end_esp']]
                    assert proof61(trace,tel), (case,trace,tel)
                    assert not proof61(trace,tel[-1:]) and not proof61(trace,tel[-1:]*2)
                    tel[-1][5]+=1
                    assert not proof61(trace,tel)
                stats[case]=(out,trace['write_esp'],trace['write_to_end_ms'],reader)
        return stats
    from check_trace58 import sample_observer
    from trace58 import decode
    standard=work/'standard'
    standard.mkdir()
    with patch.object(verify,'native',lambda *a,**kw:sample_observer(NATIVE(*a,**kw))):
        print('Browser, unchanged 300 ms / one report')
        baseline=exercise(standard,verify.build(standard))
    print('Browser, temporary 500 ms / stable pair')
    proposed=exercise(work,html)
    for case,result in cases:
        b,p=baseline[case],proposed[case]
        assert b[:2]==p[:2], (case,b,p)
        assert b[3]=='accepted'
        assert (p[3]=='old_limit')==(result!='UNCONFIRMED' and p[2]>=300)
        print('Browser',case,'identical output events and DISARM write at',p[1],
              'ms, verdict offset before/after:',b[2],p[2], 'legacy reader:',p[3])
    assert proposed['keyup'][3]=='old_limit'
    print('Host-only proof: 4 paired stops checked, 12 missing/duplicate/changed-count controls rejected.')


def main(folder,browser):
    runs,excluded,files=[],[],[]
    for n,pattern in GLOBS.items():
        for f in sorted((LOGS/f'2026-12-16_sensor_link_{n}').glob(pattern)):
            files.append(f)
            trial=capture(f,n)
            if trial is None:
                excluded.append(f.name)
            else:
                runs.append(trial)
    assert len(runs)==28 and len(excluded)==5
    assert [r['id'] for r in runs if r['stamp']]==['59-observer','60-observer']
    print('Scanned',len(files),'included',len(runs),'excluded (no RUNNING):',*excluded)
    print('Recorded terminal state:',dict(Counter(r['final'] for r in runs)))
    result,strict=host(runs,browser)
    analyze(folder,runs,result,strict,files)


def analyze(folder,runs,result,strict,files):
    folder.mkdir(parents=True,exist_ok=True)
    assert len(result)==8
    assert all(set(by_id)=={r['id'] for r in runs} for by_id in result.values())
    assert len(result[BASE])==len(runs)
    assert Counter(r['final'] for r in runs)=={'UNCONFIRMED':4,'ABORTED':23,'PASS':1}
    reappeared=[r['id'] for r in runs if r['after1']]
    assert reappeared==['54-05','54-07','54-10','54-11']
    assert not any(r['after2'] for r in runs)
    assert all(r['stamp'] or (result[BASE][r['id']][1]>=60)==(r['final']!='UNCONFIRMED') for r in runs)
    print('Within eight matching DISARM reports: subsequent nonzero CPS or count change',
          'after one zero:',reappeared,'after a stable pair: none')
    print('Sensitivity only, veto on err/drop change:',[k for k,v in strict.items() if v<0])
    print('Measured DISARM origin: 59, 60. First-report delay varied on the other 26.')
    print('window ms | zeros | old records confirmed at assumed delay ms 60 99 100 120 150 200 | 59 60 ms')
    scenarios=(60,99,100,120,150,200)
    matrix=[]
    detail=[]
    for (limit,hits),by_id in result.items():
        assert len(by_id)==len(runs)
        counts=[0]*len(scenarios)
        traced=[]
        for r in runs:
            name=r['id']
            at,max_delay,accepted,total,late=by_id[name]
            measured=r['stamp'] is not None
            index=r['one' if hits==1 else 'pair']
            offset=r['rx'][index]
            tick=r['stamp']['ack_stm'] if measured else r['group'][0]['encoder_t_ms']
            stm_in_time=r['group'][index]['stm_t_ms']-tick < limit
            # Independent calculation using the recorded spacings and the strict deadline.
            if measured:
                first=r['stamp']['write_to_off_ms']
                assert total==1 and at==(first+offset if stm_in_time and first+offset<limit else -1)
                if (limit,hits)==BASE:
                    assert at==r['stamp']['write_to_end_ms']
                traced.append(at)
            else:
                expected=min(300,max(0,limit-offset)) if stm_in_time else 0
                assert total==300 and accepted==expected,(name,limit,hits,accepted,expected)
                assert max_delay==accepted-1
                counts=[n+(delay<=max_delay) for n,delay in zip(counts,scenarios)]
            if (limit,hits)==PROPOSED:
                assert (strict[name]<0)==r['counter_change']
                if not measured:
                    assert (0<=late<=accepted)
            detail.append([name,limit,hits,at if measured else '',max_delay if not measured else '',
                           accepted,total,late if not measured and (limit,hits)==PROPOSED else ''])
        assert len(traced)==2
        matrix.append([limit,hits,*counts,*traced])
        print(limit,hits,'|',*counts,'|',*traced)
        if (limit,hits)==PROPOSED:
            assert traced==[191,361] and counts[:4]==[26,26,22,22]
        if (limit,hits)==BASE:
            assert counts[0]==22 and traced==[91,261]
    print('Times of -1 denote no confirmation. Scenarios are not probabilities.')
    print('At +60 ms the 300/1 model matches 26/26 recorded stop verdicts.')
    print('500/2: four older timeouts need the first matching report in 0..99 ms.')
    missed=[r['id'] for r in runs if r['final']=='UNCONFIRMED']
    assert all(result[PROPOSED][n][1]==99 and result[PROPOSED][n][4]==100 for n in missed)
    assert all(result[PROPOSED][n][4]>=100 for n in result[PROPOSED] if n[:2] not in ('59','60'))
    def save(file,header,rows):
        with (folder/file).open('w',newline='') as stream:
            writer=csv.writer(stream,lineterminator='\n')
            writer.writerow(header.split())
            writer.writerows(rows)
    save('windows.csv','limit_ms hits '+' '.join('of26_at_'+str(d)+'ms' for d in scenarios)+
         ' trial59_ms trial60_ms',matrix)
    save('sweep.csv','trial limit_ms hits exact_origin_verdict_ms max_assumed_first_delay_ms '
         'confirmed_cases cases confirmed_if_ACK_tick_at_first_report',detail)
    trials=[]
    for r in runs:
        trial=r['id']
        stamp=r['stamp']
        trials.append([trial,r['final'],r['reason'],stamp['write_to_off_ms'] if stamp else '',
                       r['rx'][r['one']],r['rx'][r['pair']],int(r['after1']),int(r['after2']),
                       int(r['counter_change']),result[BASE][trial][1] if not stamp else '',
                       result[PROPOSED][trial][1] if not stamp else '',r['file'].relative_to(ROOT)])
    save('trials.csv','trial recorded reason write_to_off_ms off_to_1st_zero_ms off_to_stable_pair_ms '
         'changed_after_first changed_after_pair err_or_drop_change max_delay_300_1_ms '
         'max_delay_500_2_ms source',trials)
    save('reports.csv','trial report relative_rx_ms stm_t_ms encoder_t_ms tel_count last_seq left_pwm '
         'right_pwm left_cps right_cps left_count right_count err drop',
         ([r['id'],i+1,r['rx'][i],*(x[k] for k in ('stm_t_ms','encoder_t_ms','tel_count','last_seq',
           'left_pwm','right_pwm','left_cps','right_cps','left_count','right_count','err','drop'))]
          for r in runs for i,x in enumerate(r['group'])))
    files += [r['file'].parent/'decoded.json' for r in runs if r['stamp']]
    files += [Path(__file__).resolve(),HERE/'stop61.c.in',HERE/'verify.py',HERE/'timing57.py',
              HERE/'trace58.py',HERE/'check_trace58.py',ESP,ESP.parent/'wifi_control_state.h',
              verify.CORE/'Src/duty_trial.c',verify.CORE/'Src/uart_mvp_protocol.c']
    (folder/'inputs.sha256').write_text(''.join(
        f'{sha256(f.read_bytes()).hexdigest()}  {f.relative_to(ROOT)}\n' for f in files))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run without -O.')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=OUT)
    parser.add_argument('--browser',action='store_true')
    args=parser.parse_args()
    main(args.output,args.browser)
