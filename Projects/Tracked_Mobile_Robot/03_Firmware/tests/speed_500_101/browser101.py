"""Reuse the 5 s test's isolated Chrome and fake serial pair for +500 PI."""
import inspect
from pathlib import Path
from tempfile import TemporaryDirectory
from check101 import base, installed, OUT, sensors
import browser72


def choose_500(browser, mode, goal):
    js = browser.evaluate
    assert (mode,goal)==('PI',500)
    js("""window.selectField=(id,v)=>{
        $(id).value=v; $('form').dispatchEvent(new Event('input'))
    };selectField('test','speed');selectField('dir','F');
    window.option500=$('goal').querySelector('[value="500"]')""")
    for other in ('P','OFF'):
        js(f"selectField('ctl','PI'); selectField('goal','500'); selectField('ctl','{other}')")
        assert js("option500.disabled && !$('goal').value && !plan()")
        assert js("($('goal').value='500', !plan())")
        js("selectField('goal','')")
    js("selectField('ctl','PI'); selectField('goal','500'); selectField('dir','R')")
    assert js("option500.disabled && !$('goal').value && !plan()")
    assert js("($('goal').value='500', !plan())")
    js("selectField('goal','');selectField('dir','F');selectField('goal','500')")
    assert js("!option500.disabled && plan().key==='W' && plan().value===90 && !sim.out.length")
    assert js("$('plan').textContent") == 'PI · 양쪽 500 CPS · 출발 +90‰ · 5초'


def driver():
    # Keep the old end-to-end pass, release, focus loss and timeout assertions.
    change=base.c.change
    src=inspect.getsource(browser72.run)
    src=change(src,'SENSOR-LINK 72','SENSOR-LINK 101')
    src=change(src,"'change' if normal","'cap_right' if normal")
    src=change(src,"'extra_count','reverse_output'", "'extra_count','reverse_output','cap_missing','cap_excess','cap_decrease'")
    src=change(src,"if action=='changed_mode':","""if action=='cap_missing':
                            del x['capL']
                        elif action=='cap_excess':
                            x['capR']=41
                        elif action=='cap_decrease':
                            x['capR']=0
                        elif action=='changed_mode':""")
    src=change(src,"보고 {x['updates']}회","보고 {x['updates']}회 · 10% 출력 좌 0회 / 우 {x['updates']}회")
    src=change(src,'cps={abs(goal)},ctl={mode}','cps={abs(goal)},start=90,ctl={mode}')
    scope=dict(vars(browser72),configure=choose_500)
    exec(src,scope)
    return scope['run']


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    run=driver()
    with TemporaryDirectory() as tmp, TemporaryDirectory() as profile:
        w=Path(tmp)
        page=base.prev.build(w, installed())
        assert "connect-src 'none'" in page and 'WebSocket(' not in page
        sensors(w)
        with browser72.web.Chrome(Path(profile)) as browser:
            browser.resize(980,900)
            rows=[]
            for action in ('normal','keyup','space','blur','stop_tel_lost','changed_goal','changed_mode',
                           'extra_count','lost_count','reverse_output','cap_missing','cap_excess','cap_decrease'):
                row=run(w,browser,page,'PI',500,action)
                if action=='normal':
                    assert browser.evaluate("$('compare').textContent").endswith('보고 47회 · 10% 출력 좌 0회 / 우 47회')
                rows.append(row)
            base.test.table(OUT,'browser',rows)
            print('Offline Chrome',len(rows))
