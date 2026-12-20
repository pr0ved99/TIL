"""Exercise the actual embedded UI offline with synthetic encoder data."""
from pathlib import Path
import json
from tempfile import TemporaryDirectory
from check150 import build, trial, tag
from browser133 import web
from motor_bench import recover, summarize


def operation(w, browser, page, spec, release=False):
    browser.page(page)
    js=browser.evaluate
    js("""$('surface').value='air';$('kind').value='U';
          $('pattern').value='C';$('pattern').dispatchEvent(new Event('input',{bubbles:true}))""")
    assert js("!plan() && $('arm').disabled && $('run').value==='10'")
    assert js("$('lifted').checked=true; plan().seconds===60")
    for field,value in [('surface','carpet'),('surface','marble'),('pm',49),('pm',121),
                        ('pm','90.5'),('run',4),('cycles',3),('pause',1),('pause',6)]:
        assert js(f"""(()=>{{let n=$('{field}'),v=n.value;n.value='{value}';
                  let invalid=!plan();n.value=v;return invalid}})()"""), (field,value)
    js(f"""$('side').value='{spec[3]}';$('kind').value='{spec[2]}';
            $('pattern').value='{spec[4]}';$('pattern').dispatchEvent(new Event('input',{{bubbles:true}}));
            $('run').value='{int(spec[8:10])}';$('pm').value='{int(spec[5:8])}';
            $('airGoal').value='{int(spec[5:8])}'""")
    assert js("!plan() && !$('lifted').checked")
    assert js(f"""$('lifted').click();plan().air==='{tag(spec)}'""")
    key='KeyS' if spec[4]=='R' else 'KeyW'
    sent=[]
    up=False

    def step(t,events):
        nonlocal up
        js(f'sim.at={t};{json.dumps(events)}.forEach(sim.receive);sim.tick()')
        if t==860:
            assert js("!$('arm').disabled")
            js("$('arm').click()")
            assert js("$('form').disabled")
            browser.key(key)
        elif release and not up and events[-1]['index']==2:
            browser.key(key,False)
            up=True
        elif t>860 and (t-860)%360==0 and not up:
            browser.key(key,repeat=True)
        frames=js('sim.out.splice(0)')
        sent.extend(frames)
        return frames

    trial(w,spec,'browser','ABORTED' if release else 'PASS',browser=step)
    assert sum(f.startswith('BV,AIR,') for f in sent)==1
    assert bool(sum(f.startswith('BV,RELEASE,') for f in sent))==release
    assert js("$('saveTrialLog').download.startsWith('motorbench-')")
    data=js("""(()=>{let text;const make=window.Blob;
        window.Blob=function(parts,opts){text=parts[0];return new make(parts,opts)};
        $('saveTrialLog').onclick();window.Blob=make;return JSON.parse(text)})()""")
    assert data['result']['verified'] and not data['overflow'],data['result']
    assert not any('ticket' in x for _,x in data['states'])
    print(data['result'],len(data['states']),flush=True)
    return data


if __name__=='__main__':
    with TemporaryDirectory() as tmp, TemporaryDirectory() as chrome:
        w=Path(tmp)
        page=build(w)
        with web.Chrome(Path(chrome)) as browser:
            browser.resize(980,900)
            for spec,release in [('MXUBC0901052',False),('MXPLC4001052',True),('MXPRR4003001',False)]:
                data=operation(w,browser,page,spec,release)
                meta,rows=recover(data)
                assert meta['terminal']==('ABORTED' if release else 'PASS')
                summary=summarize(meta,rows)
                assert len(summary)==(8 if spec[3]=='B' else 1)
                assert all(row['mean_after_1s']==400 for row in summary)
                for key,replacement in [('surface','marble'),('air',tag('MXULF0903001')),
                                        ('overflow',True),('seconds',999),('sel',7)]:
                    try:
                        recover(dict(data,**{key:replacement}))
                    except ValueError:
                        continue
                    raise AssertionError(key)
