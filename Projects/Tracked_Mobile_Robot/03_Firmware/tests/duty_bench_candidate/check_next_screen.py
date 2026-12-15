"""Exercise the PAGE transport on a fresh document with no network or device input.

Keep the production connection callbacks. Simulate a WebSocket and a monotonic
clock at the platform boundary. A test case is a possible display path, never
evidence of the physical socket close reason.
"""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from verify import ESP, span, web


MOCK = """<script>
const trace={ms:0,frames:[],opened:0,closed:0};
Object.defineProperty(performance,'now',{value:()=>trace.ms});
window.setInterval=fn=>{trace.tick=fn;return 1};
window.clearInterval=()=>{trace.tick=()=>{}};
window.WebSocket=class {
  static OPEN=1;
  constructor(){trace.opened++;trace.ws=this;this.readyState=1;this.bufferedAmount=0}
  send(s){trace.frames.push(s)}
  close(){trace.closed++;this.readyState=3}
};
const ready={kind:'pv_state',target:0,boot:45,session:2,owner:0,sel:0,phase:'READY',
  proposed:0,index:0,level:0,sides:0,reason:'',fresh:true,left:0,right:0,lc:0,rc:0,ticket:20};
function inject(x){trace.ws.onmessage({data:JSON.stringify(x)})}
</script>"""


def main():
    source = span(ESP.read_text(), 'static const char PAGE[] =', '#else\nstatic const char PAGE[] =')
    html = ''.join(json.loads(line.strip().removesuffix(';')) for line in source.splitlines()[1:])
    assert html.count("new WebSocket(") == 1 and "$('again').onclick=()=>location.reload()" in html
    html = html.replace('<script>', MOCK + '<script>', 1)
    cases = {
        'fresh': "inject(ready)",
        'no_state_1999': "trace.ms=1999;trace.tick()",
        'no_state_2000': "trace.ms=2000;trace.tick()",
        'only_legacy_tel': "trace.ms=1999;inject({source:'STM_UART'});trace.ms=2000;trace.tick()",
        'closed': "inject(ready);trace.ws.onclose()",
        'error': "trace.ws.onerror()",
        'different_session': "inject(ready);inject({...ready,session:3})",
        'offline': "dispatchEvent(new Event('offline'))",
        'hidden_page': "dispatchEvent(new Event('pagehide'))",
    }
    with TemporaryDirectory() as tmp, web.Chrome(Path(tmp)) as chrome:
        for name, command in cases.items():
            chrome.page(html)
            js = chrome.evaluate
            js("trace.ws.onopen();" + command)
            expected = {'fresh': '준비 가능', 'no_state_1999': '상태 대기'}.get(name, '연결 종료')
            title = js("$('phase').textContent")
            assert title == expected, (name, title)
            if expected == '연결 종료':
                js("trace.ms+=20;inject(ready)")
                assert js("$('phase').textContent==='연결 종료' && $('arm').disabled")
            assert js("trace.opened===1 && JSON.stringify(trace.frames)==='[\"HELLO\"]'")
            print(name, title, 'one mock connection, HELLO only')


if __name__ == '__main__':
    main()
