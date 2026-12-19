"""In-memory serial transport, local page and an isolated Chrome session."""
import argparse
import inspect
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from check114 import MODE, base, build, read_sources
import browser72
import browser107


def configure(browser, mode, goal):
    if mode!=MODE:
        return browser107.configure(browser, mode, goal)
    js=browser.evaluate
    assert goal==500
    js("""$('test').value='room';$('form').dispatchEvent(new Event('input'))""")
    assert js("plan().room && plan().ctl==='PI_ROOM' && plan().key==='W' && plan().value===90")
    assert js("$('arm').disabled && $('dir').disabled && $('speedFields').hidden && !sim.out.length")
    assert js("$('plan').textContent")=="W · 출발 +90‰ · 5초 · ROOM-02 좌우 가변 PI · 143~172번"


def expected(mode, goal, x):
    if mode==MODE:
        _,n,l,r,hit=x['path']
        label=f'{n}번' if n else '준비 구간'
        prefix=f'PI · {label} · 목표 좌 {l} / 우 {r}'
        end=' · 230 선택' if hit else ' · 230 미선택'
    else:
        prefix=f"PI · 목표 좌 500 / 우 {x['goalR']}"
        end=''
    return f"{prefix} CPS  /  보고 {x['updates']}회 · 10% 출력 좌 {x['capL']}회 / 우 {x['capR']}회{end}"


def driver():
    change=base.c.change
    code=inspect.getsource(browser72.run)
    code=change(code,'SENSOR-LINK 72','SENSOR-LINK 114')
    code=change(code,'    assert js("$(\'plan\').textContent.endsWith(\' · 5초\')")','')
    code=change(code,"normal = action == 'normal'","normal = action in ('normal','phase_80')")
    code=change(code,"'change' if normal","('phase_80' if action=='phase_80' else 'steady') if normal")
    code=change(code,"'extra_count','reverse_output'","'extra_count','reverse_output','bad_path','missing_path'")
    code=change(code,"if action=='changed_mode':","""if action=='bad_path':
                            x['path'][1]=999
                        elif action=='missing_path':
                            del x['path']
                        elif action=='changed_mode':""")
    code=change(code,'f"{mode}  /  {goal} CPS  /  보고 {x[\'updates\']}회"','expected_label(mode,goal,x)')
    code=change(code,'cps={abs(goal)},ctl={mode}','cps={abs(goal)},start=90,ctl={mode}')
    scope=dict(vars(browser72),configure=configure,expected_label=expected)
    exec(code,scope)
    return scope['run']


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--guide',action='store_true')
    args=parser.parse_args()
    test=driver()
    with TemporaryDirectory() as temp, TemporaryDirectory() as chrome:
        work=Path(temp)
        page=build(work,read_sources(args.guide))
        with browser72.web.Chrome(Path(chrome)) as browser:
            browser.resize(980,900)
            if args.guide:
                folder=Path(__file__).resolve().parent
                blocks=re.findall(r'```c\n(.*?)```', (folder/'README.md').read_text(), re.S)
                browser.page((folder/'input.html').read_text())
                assert [b.rstrip() for b in blocks]==browser.evaluate(
                    "Array.from(document.querySelectorAll('code'), c=>c.textContent)")
                assert browser.evaluate("Array.from(blocks,(_,n)=>{show(n);return !blocks[n].hidden"
                                        " && select.selectedIndex===n}).every(Boolean)")
                print('Guide and copy controls match all', len(blocks), 'blocks')
            for mode in (MODE, *browser107.CHOICES):
                actions=('normal','phase_80','keyup','space','stop_tel_lost','changed_mode',
                         'bad_path','missing_path','extra_count') if mode==MODE else ('normal',)
                for action in actions:
                    row=test(work,browser,page,mode,500,action)
                    link=browser.evaluate("document.querySelector('a[download]')?.getAttribute('href') || ''")
                    show=(mode==MODE and action in ('normal','phase_80','keyup','space'))
                    assert link==('/api/room02.csv' if show else ''), (action,link)
                    if action=='phase_80':
                        assert '230 미선택' in browser.evaluate("$('compare').textContent")
                    print(mode, action, row['window'], row['updates'], 'CSV link', bool(link), flush=True)
