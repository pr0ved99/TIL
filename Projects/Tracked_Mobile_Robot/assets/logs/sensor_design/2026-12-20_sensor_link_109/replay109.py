"""Replay the last HOLD through ABORTED offline with a synthetic lead-in and a virtual clock."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT/'03_Firmware/tests/duty_bench_candidate'))
from verify import web


def page():
    path = '03_Firmware/esp32_wifi_link/main/wifi_link_main.c'
    src = subprocess.check_output(['git','show','ac29b823:./'+path], cwd=ROOT, text=True)
    block = src.split('static const char PAGE[] =', 1)[1].split('\n#else', 1)[0]
    html = ''.join(json.loads(s.strip().removesuffix(';')) for s in block.splitlines() if s.strip())
    expected = json.loads((HERE.parent/'2026-12-20_sensor_link_107/build.json').read_text())
    assert sha256(html.encode()).hexdigest() == expected['page_sha256']
    html = html.split('<script>\n// The ESP serves')[0] + web.PORT + '</html>'
    html = html.replace("connect-src 'self'", "connect-src 'none'")
    assert 'WebSocket(' not in html and "connect-src 'none'" in html
    return html


def run(c):
    c.page(page())
    js = c.evaluate
    js("""$('test').value='split280'; $('form').dispatchEvent(new Event('input'));
        window.base={boot:4128868457,session:1};
        window.ack=q=>sim.receive({...base,kind:'pv_ack',q,accepted:true,finished_sel:0,aborted_sel:0});
        window.ready={...base,kind:'pv_state',target:0,owner:0,sel:0,phase:'READY',proposed:0,
            index:0,level:0,sides:0,reason:'',fresh:true,left:0,right:0,lc:0,rc:0,ticket:20};
        sim.at=137115; sim.receive(ready); $('arm').click(); sim.at=137127.5;""")
    c.key('KeyW')
    # Reconstruct a valid selection and 18 HOLDs. Earlier reports are synthetic.
    js("""ack(1);
        window.drive={...ready,phase:'RUNNING',owner:1,sel:1,index:1,level:90,ctl:'PI_R280',
            goal:500,left:90,right:90,lc:500,rc:320,capL:0};
        for(let i=1;i<=18;i++){
            sim.at=137127.5+120*i;
            if(i%6===0)window.dispatchEvent(new KeyboardEvent('keydown',{code:'KeyW',repeat:true}));
            const n=Math.max(0,i-6);
            sim.receive({...drive,ticket:20+i,goalR:500-15*n,updates:n,capR:Math.min(2,n)});
            if(i<18){sim.at+=60;ack(i+1)}
        }""")
    assert len(js('sim.out')) == 19 and 'HOLD' in js('sim.out[18]')
    # Times in the event view are truncated. A fractional starting tick is
    # one possible alignment, not a measured sub-millisecond timestamp.
    js('sim.at=139436.5;sim.tick()')
    assert len(js('sim.out')) == 19
    js('sim.at=139451;sim.tick()')
    assert len(js('sim.out')) == 20 and 'RELEASE' in js('sim.out[19]')
    js('sim.at=139636.5;sim.tick();sim.at=139648;ack(19)')
    assert js("$('phase').textContent") == '해제 요청'
    js('sim.at=139649;sim.tick()')
    return js


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    with TemporaryDirectory() as tmp, web.Chrome(Path(tmp)) as c:
        js = run(c)
        js("""sim.at=139650;ack(20);
            window.stop={...drive,phase:'STOPPING',ticket:0,updates:14,goalR:290,capR:2,
                reason:'released',lc:500,rc:290,left:92,right:74};
            sim.receive(stop);
            sim.at=139825;sim.receive({...stop,phase:'ABORTED',lc:0,rc:0,left:0,right:0})""")
        result = js("""[$('phase').textContent,$('hint').textContent,$('compare').textContent,
            $('again').hidden,sim.out.length,document.querySelector('pre').textContent.split('\\n').slice(-7)]""")
        assert result[0] == '상태 수신 지연 361 ms'
        assert result[1] == '상태 수신 지연 · 정지 미확인 · 자동 재개 없음'
        assert '우 320 CPS' in result[2] and '보고 12회' in result[2]
        assert result[3:5] == [True, 20] and 'ABORTED' in result[5][-1]
        assert result[5] == (HERE/'browser.txt').read_text().splitlines()[-7:]
        print(json.dumps(result, ensure_ascii=False, indent=2))
