"""Offline Chromium with a local in-memory transport. No real WebSocket or robot."""
from datetime import datetime, timezone, timedelta
from playwright.sync_api import sync_playwright
from candidate import HERE, candidate, split_page, html
from historical import windows

stub="""<script>
class Offline {
 static OPEN=1;
 constructor(){this.sent=[];this.readyState=1;window.fixture=this;}
 send(t){this.sent.push(t);}
 receive(data){this.onmessage({data:JSON.stringify(data)});}
 close(){this.readyState=3;}
}
window.WebSocket=Offline;
</script>"""
sample=next(windows())['frames'][0]['status']
idle=dict(sample,state='DISARMED',reason='DISARM',encoder_arm_valid=False,encoder_arm_seq=0,stm_age_ms=0)
with sync_playwright() as engine:
    browser=engine.chromium.launch(channel='chrome',headless=True,chromium_sandbox=True)
    page=browser.new_page(offline=True,viewport={'width':1100,'height':820})
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('websocket',lambda ws:errors.append('real socket'))
    page.on('request',lambda r:errors.append(r.url))
    when=datetime(2026,12,15,tzinfo=timezone.utc)
    page.clock.install(time=when)
    page.clock.pause_at(when+timedelta(seconds=1))
    doc=html(split_page(candidate())[1]).replace('<head>','<head>'+stub,1)
    page.set_content(doc)
    page.evaluate('fixture.onopen()')
    page.evaluate('s=>fixture.receive(s)',idle)
    page.evaluate("""()=>fixture.receive({kind:'control_state',boot_id:boot,session_id:1,phase:'IDLE',
        owner_session:0,control_id:0,ticket:1,purpose:'ARM',ttl_ms:150,zero_only:false})""")
    page.evaluate("document.querySelector('.eyebrow').textContent='PC 모의 화면 · 로봇 연결 없음'")
    page.evaluate("document.fonts.ready")
    assert page.locator('#slow_mode').input_value()=='manual'
    assert not page.locator('#slow_panel').is_visible()
    for width in (360,390,920,1100):
        page.set_viewport_size({'width':width,'height':820})
        for mode in ('start','reduce'):
            page.select_option('#slow_mode',mode)
            assert page.locator('#arm').is_disabled()
            for sign in ('-1','1'):
                page.select_option('#slow_dir',sign)
                for level in ('34','40','50','60','67','80'):
                    page.select_option('#slow_level',level)
                    assert page.locator('#arm').is_enabled()
                    plan=page.locator('#slow_plan').text_content()
                    assert ('먼저' in plan)==(mode=='reduce') and str(int(sign)*int(level))+' mm/s' in plan
                    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                    assert not page.locator('#manual_grid').is_visible()
                    assert page.locator('#distance_50').is_disabled()
        page.select_option('#slow_mode','manual')
        assert page.locator('#manual_grid').is_visible()
    page.select_option('#slow_mode','reduce')
    page.select_option('#slow_dir','1')
    page.select_option('#slow_level','50')
    assert page.evaluate('fixture.sent')==['HELLO']
    page.screenshot(path=HERE/'preview.png',clip={'x':0,'y':0,'width':1100,'height':790})
    page.click('#arm')
    assert page.evaluate("fixture.sent.at(-1).startsWith('ARM,')")
    page.evaluate("""()=>{window.ack=(cmd,id)=>fixture.receive({kind:'command_result',boot_id:boot,
      session_id:1,cmd,request_id:id,seq:100+id,control_id:1,status:'OK'});
      window.ticket=(n,phase='ACTIVE')=>fixture.receive({kind:'control_state',boot_id:boot,session_id:1,
      phase,owner_session:1,control_id:1,ticket:n,purpose:'CMD',ttl_ms:150,zero_only:false});
      ack('ARM',1);ticket(2,'ZERO_PENDING');}""")
    for i in range(4):
        if i:
            page.clock.run_for(100)
            page.evaluate('()=>{const n=pending.id;ack("CMD",n);ticket(n+1)}')
        page.evaluate('s=>fixture.receive(s)',dict(sample,tel_count=101+i,stm_t_ms=10000+100*i,
            encoder_t_ms=10000+100*i,encoder_arm_seq=101,command_age_ms=0,stm_age_ms=0))
        if i==0:
            page.clock.run_for(20)
            page.evaluate("ack('CMD',2);ticket(3)")
    assert page.evaluate('slowRun.rest')==4
    page.keyboard.down('w')
    assert page.evaluate("slowRun.stage==='HIGH'")
    page.clock.run_for(80)
    assert page.evaluate("fixture.sent.at(-1).includes('vx_mmps=100,')")
    page.keyboard.up('w')
    assert page.evaluate("slowRun.stage==='RELEASE'")
    page.evaluate("ack('CMD',pending.id);ticket(40)")
    page.clock.run_for(80)
    assert page.evaluate("fixture.sent.at(-1).includes('vx_mmps=0,')")
    page.evaluate("ack('CMD',pending.id)")
    assert page.evaluate("fixture.sent.at(-1).startsWith('DISARM,')&&slowRun.stage==='END'")
    assert not errors,errors
    browser.close()
print('Offline Chromium: 24 options x 4 widths, trusted W press/release, zero ACK and DISARM. No network.')
