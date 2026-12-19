"""Check the saved 107 page in isolated Chrome with simulated serial input."""
from check107 import base, build, read_sources
from tempfile import TemporaryDirectory
from pathlib import Path
import inspect
import browser72

CHOICES={'PI_PAIR': ('split',320), 'PI_R280': ('split280',280), 'PI_R230': ('split230',230)}


def configure(browser, mode, goal):
    js=browser.evaluate
    key, floor=CHOICES[mode]
    assert goal==500
    js("window.pickTest=(kind)=>{$('test').value=kind;$('form').dispatchEvent(new Event('input'))}")
    js(f"pickTest('{key}')")
    assert js('plan().floor')==floor and js('plan().ctl')==mode
    assert js("plan().key==='W' && plan().value===90 && $('dir').disabled && $('speedFields').hidden")
    assert js("$('arm').disabled && !sim.out.length")
    assert f'오른쪽 500 → {floor} CPS' in js("$('plan').textContent")
    assert '출발 +90‰ · 5초' in js("$('plan').textContent")


def driver():
    change=base.c.change
    code=inspect.getsource(browser72.run)
    code=change(code,'SENSOR-LINK 72','SENSOR-LINK 107')
    code=change(code,'    assert js("$(\'plan\').textContent.endsWith(\' · 5초\')")','')
    code=change(code,"'change' if normal","'steady' if normal")
    code=change(code,"'extra_count','reverse_output'","'extra_count','reverse_output','wrong_right'")
    code=change(code,"if action=='changed_mode':","""if action=='wrong_right':
                            x['goalR'] += 1
                        elif action=='changed_mode':""")
    code=change(code,'f"{mode}  /  {goal} CPS  /  보고 {x[\'updates\']}회"',"""f"PI · 목표 좌 500 / 우 {x['goalR']} CPS  /  보고 {x['updates']}회 · 10% 출력 좌 {x['capL']}회 / 우 {x['capR']}회" """.strip())
    code=change(code,'cps={abs(goal)},ctl={mode}','cps={abs(goal)},start=90,ctl={mode}')
    scope=dict(vars(browser72),configure=configure)
    exec(code,scope)
    return scope['run']


def check(w,page):
    run=driver()
    with TemporaryDirectory() as profile, browser72.web.Chrome(Path(profile)) as browser:
        browser.resize(980,900)
        for mode in CHOICES:
            for action in ('normal','keyup','wrong_right','changed_mode'):
                row=run(w,browser,page,mode,500,action)
                print(mode,action,row['window'],row['updates'],flush=True)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    with TemporaryDirectory() as tmp:
        w = Path(tmp)
        check(w, build(w, read_sources(False)))
