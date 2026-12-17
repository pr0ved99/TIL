"""PC test of the 12% option. Commands stay within anonymous pipes and fake timers."""
import inspect
from tempfile import TemporaryDirectory
from unittest.mock import patch
from pathlib import Path
from candidate96 import OUT, STM, ESP, base, sources, installed, guide
import check91
from check91 import edit


def instrument(work):
    # Retain the older fault tests but set the observer to the new fixed value.
    # These are test fixture edits only. Neither peer's decision code is patched.
    with patch.object(base.old, 'compile_pair'):
        check91.instrument(work)
    host = work / 'stm.c'
    s = edit(host.read_text(), 'level>=-100 && level<=100', '(level==0 || level==120)')
    s = edit(s, 'abs(right)<=100 && (left || !right)', 'right==left')
    s = edit(s, 'assert(left==90*dir && right==90*right_dir);',
             'assert(left==120 && right==120 && dir==1 && right_dir==1);')
    host.write_text(s)
    lanes = work / 'lanes69.inc'
    s = edit(lanes.read_text(), 'mutate(body,"lo=90","lo=91"); mutate(body,"hi=90","hi=91");',
             'mutate(body,"lo=120","lo=121"); mutate(body,"hi=120","hi=121");')
    s = edit(s, 'if (start && CASE("start_range")) mutate(body,"lo=90","lo=89");',
             '''if (start && CASE("start_range")) mutate(body,"lo=120","lo=119");
            if (start && CASE("change_step")) mutate(body,"step=1","step=2");
            if (start && CASE("lower")) mutate(body,"lo=120,hi=120","lo=119,hi=119");
            if (start && CASE("ceiling")) mutate(body,"lo=120,hi=120","lo=200,hi=200");
            if (start && CASE("fallback")) mutate(body,"lo=120,hi=120","lo=90,hi=90");
            if (start && CASE("start_FF")) mutate(body,"B112,","B1FF,");
            if (keep && active && CASE("keep_FF")) mutate(body,"B112,","B1FF,");''')
    s = edit(s, '''else if (*p=='9') { mutate(uart,"right_pwm=90","right_pwm=-90"); dropped=true; }''',
             '''else if (*p=='1') { mutate(uart,"right_pwm=120","right_pwm=119"); dropped=true; }''')
    lanes.write_text(s)
    base.old.compile_pair(work)


def client():
    # Keep the 91 observer, browser key handling and stop checks. Replace the
    # expected values and stimulus for this new menu only, not its verdicts.
    s = inspect.getsource(check91.run)
    begin = s.index('        js("""window.pick91')
    end = s.index('    args=', begin)
    s = s[:begin] + '''        js("""$('test').value='forward12';$('form').dispatchEvent(new Event('input'))""")
        assert js("plan().key==='W' && plan().value===120 && plan().other===120")
        assert js("$('tracks').disabled && $('lo').closest('.row').hidden && $('dir').parentElement.hidden")
        assert js("$('plan').textContent")== "W · 왼쪽 +120‰ / 오른쪽 +120‰ · 1초"
''' + s[end:]
    s = edit(s, 'left,90,90,1,at', 'left,120,120,1,at')
    s = edit(s, '(90*left,90*right)', '(120,120)')
    s = edit(s, "final['proposed']==left*90", "final['proposed']==120")
    s = edit(s, "'bad_web':'FX'", """'bad_web':'FX','web_14':'14','web_20':'20','web_sign':'-12',
                             'web_long':'120','web_01':'01','web_time':'12,ms=5000'""")
    s = edit(s, "batch=[f'BV,PAIR1,{ticket},tracks={arg}']", """batch=[f'BV,PAIR1,{ticket},tracks={arg}']
                        if name=='legacy_120':
                            batch=[f'BV,SELECT,{ticket},m=DOWN,d=F,lo=120,hi=120,step=1']""")
    s = edit(s, "if name=='hold_plain': suffix=''", """if name=='hold_plain': suffix=''
                            if name=='switch_9' and writes: suffix=',tracks=FF'""")
    scope = dict(vars(check91), PAIRS={'12':(1,1,'KeyW')}, OUT=OUT)
    exec(s, scope)
    return scope['run']


INVALID = check91.INVALID + 'web_14 web_20 web_sign web_long web_01 web_time legacy_120'.split()
PRE = check91.PRE + 'change_step lower ceiling fallback start_FF'.split()
MID = check91.MID + ['keep_FF','switch_9']


def check():
    if not __debug__:
        raise SystemExit("Run without -O")
    src = sources()
    OUT.mkdir(parents=True, exist_ok=True)
    run = client()
    with TemporaryDirectory() as tmp:
        w = Path(tmp)
        page = base.prev.build(w,src)
        instrument(w)
        rows = []
        for at in (860,920,980,1040,1100):
            for chunk in (64,9):
                rows.append(run(w,'12','normal','PASS',chunk,at))
                assert rows[-1]['off_step']-rows[-1]['on_step']==998  # host steps, same as 91. run() also checks 1000 STM ms.
        print("Normal",len(rows),flush=True)
        for group,phase in ((INVALID,'IDLE'),(PRE+MID,'ABORTED'),(check91.UNCONFIRMED,'UNCONFIRMED')):
            for name in group:
                row = run(w,'12',name,phase,save=name in ('keep_FF','release','cut_link','ceiling'))
                assert bool(row['left']) == (name in MID + check91.UNCONFIRMED),row
                if name in ('wrong_left','wrong_right'): assert row['reason']=='reverse'
                if name in ('no_left','no_right'): assert row['reason']=='no_start'
                if name in ('stall_left','stall'): assert row['reason']=='stopped'
                if name=='cut_link': assert row['off_step']-row['on_step']<=300
                if name=='start_91': row['case']='start_121'
                rows.append(row)
            print(phase,len(group),flush=True)
        base.test.table(OUT,'cases',rows)
        with TemporaryDirectory() as profile, base.c.verify.web.Chrome(Path(profile)) as browser:
            browser.resize(980,900)
            results = []
            for name in ('normal','keyup','space','blur','changed_view','changed_sign','stop_tel_lost'):
                phase={'normal':'PASS','stop_tel_lost':'UNCONFIRMED'}.get(name,'ABORTED')
                results.append(run(w,'12',name,phase,browser=browser,page=page,save=name=='normal'))
            base.test.table(OUT,'browser',results)
            print('Offline Chrome',len(results),flush=True)
    mixed = []
    for peer in (STM, ESP):
        with TemporaryDirectory() as tmp:
            w = Path(tmp)
            base.prev.build(w,{**src,peer:peer.read_text()})
            row = run(w,'12','mixed','ABORTED' if peer==STM else 'IDLE')
            assert not row['left']
            row['old']=peer.name
            mixed.append(row)
    base.test.table(OUT,'mixed',mixed)
    print("Mixed builds blocked",len(mixed),flush=True)
    guide(src)


if __name__ == "__main__":
    check()
