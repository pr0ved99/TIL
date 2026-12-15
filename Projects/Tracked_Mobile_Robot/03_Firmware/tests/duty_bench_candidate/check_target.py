"""Exercise target selection and cross-checks in the served JS with no network."""
from pathlib import Path
from tempfile import TemporaryDirectory
from verify import ESP, page, web

def check(chrome, html, target, fault):
    chrome.page(html)
    js=chrome.evaluate
    js("""window.ready={kind:'pv_state',boot:4,session:8,owner:0,sel:0,target:0,
       phase:'READY',ticket:8,level:0,index:0,fresh:true,sides:0,reason:'',
       proposed:0,left:0,right:0,lc:0,rc:0};
       sim.at=50;sim.receive(ready);""")
    assert js("$('arm').disabled && $('target').value===''")
    js(f"""$('target').value='{target}'; $('mode').value='RDOWN'; $('dir').value='R';
       $('lo').value=56; $('hi').value=59; $('form').dispatchEvent(new Event('input'));
       $('arm').click(); sim.at=70;""")
    assert js("$('form').disabled && $('plan').textContent.includes('−59‰')")
    chrome.key('KeyS')
    js("""sim.at=80;sim.receive({kind:'pv_ack',boot:4,session:8,q:1,accepted:true})""")
    active, idle_cps = ('left', 'rc') if target == 1 else ('right', 'lc')
    bad = {'wrong_side':'target:3-'+str(target),
           'wrong_pwm':'right:-59,left:-59',
           'idle_speed':f'{active}:-59,{idle_cps}:10',
           'opposite':f'{active}:59'}[fault]
    js(f"""sim.at=100; sim.receive({{...ready,ticket:12,phase:'RUNNING',owner:8,
        sel:1,target:{target},index:1,level:-59,{bad}}})""")
    operations=js("sim.out.map(x=>x.split(',')[1])")
    assert operations==[['','LEFT','RIGHT'][target],'RELEASE'], operations
    assert js("$('arm').disabled && !$('phase').textContent.includes('완료')")
    print(target, fault, operations)
    chrome.key('KeyS',False)

if __name__=='__main__':
    with TemporaryDirectory() as d, web.Chrome(Path(d)) as chrome:
        for side in (1,2):
            for error in ('wrong_side','wrong_pwm','idle_speed','opposite'):
                check(chrome,page(ESP.read_text()),side,error)
