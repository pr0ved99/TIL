"""Real Chrome WebSocket frames on 127.0.0.1 only, with the native test process."""
from http import HTTPStatus
import json
import queue
import select
import subprocess
import threading
import time
from unittest.mock import patch
from websockets.sync.server import serve
from websockets.exceptions import ConnectionClosed


def local_chrome(cls, w):
    # The 47 launcher maps even numeric loopback to NOTFOUND. Permit only
    # this host in the new disposable profile and retain its remaining flags.
    popen=subprocess.Popen
    def isolated(argv, **opts):
        args=list(argv)
        i=args.index('--host-resolver-rules=MAP * ~NOTFOUND')
        args[i]+=', EXCLUDE 127.0.0.1'
        return popen(args,**opts)
    with patch.object(subprocess,'Popen',isolated):
        return cls(w)


def trial(w, chrome, html, cut=False):
    mode, result=('cut','ABORTED') if cut else ('loop','PASS')
    seen, tx, states = queue.Queue(), [], []
    errors=[]
    done=threading.Event()

    def http(connection,request):
        if request.path=='/ws':
            return None
        if request.path!='/':
            return connection.respond(HTTPStatus.NOT_FOUND,'')
        response=connection.respond(HTTPStatus.OK,html)
        del response.headers['Content-Type']
        response.headers['Content-Type']='text/html; charset=utf-8'
        return response

    def handler(ws):
        try:
            assert ws.recv(timeout=3)=='HELLO'
            args=[w/'pair',mode,'0','1','1','100','1','850','64',result,'0']
            with subprocess.Popen(args, cwd=w, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, bufsize=0) as p:
                try:
                    closed=False
                    for t in range(800,2200,60):
                        while True:
                            if not select.select([p.stdout],[],[],4)[0]:
                                raise TimeoutError('Native adapter')
                            raw=p.stdout.readline().decode().strip()
                            kind,_,message=raw.partition(' ')
                            assert kind in ('ACK','STATE'), (kind,t)
                            if kind=='STATE':
                                states.append(json.loads(message)['phase'])
                            if not closed:
                                try:
                                    ws.send(message)
                                except ConnectionClosed:
                                    closed=True
                                    p.stdin.write(b'@lost\n')
                            if kind=='STATE':
                                break
                        seen.put(t)
                        end=time.monotonic()+.06
                        while not closed and time.monotonic()<end:
                            try:
                                msg=ws.recv(timeout=max(0,end-time.monotonic()))
                            except TimeoutError:
                                break
                            except ConnectionClosed:
                                closed=True
                                p.stdin.write(b'@lost\n')
                                break
                            assert isinstance(msg,str) and msg.startswith('PV,') and '\n' not in msg
                            tx.append(msg.split(',')[1])
                            p.stdin.write(msg.encode()+b'\n')
                        if cut and t==1100:
                            ws.close()
                            closed=True
                            p.stdin.write(b'@lost\n')
                        p.stdin.write(b'\n')
                    out,err=p.communicate(timeout=3)
                    assert p.returncode==0 and 'PWM=0/0' in out.decode(),(out,err)
                finally:
                    if p.poll() is None:
                        p.kill()
            assert states[-1]==result and tx.count('SELECT')==1 and 'HOLD' in tx
        except Exception as exc:
            errors.append(exc)
        finally:
            done.set()

    with serve(handler,'127.0.0.1',0,process_request=http,compression=None,
               max_size=128,close_timeout=1,ping_interval=None) as server:
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            url='http://127.0.0.1:'+str(server.socket.getsockname()[1])+'/'
            chrome.call('Page.navigate',url=url)
            assert seen.get(timeout=5)==800
            assert seen.get(timeout=3)==860
            assert chrome.evaluate("document.hasFocus() && !$('arm').disabled")
            chrome.evaluate("$('arm').click()")
            chrome.key('KeyW')
            assert done.wait(6)
            chrome.key('KeyW',False)
            if errors:
                raise errors[0]
            screen=chrome.evaluate("[$('phase').textContent,$('value').textContent]")
            assert screen==(['연결 종료','—'] if cut else ['계산 완료 · 정지 확인','+1‰']),screen
            print('Chrome TCP loopback',mode, 'states',len(states),'20 ms pump / 60 ms snapshots',
                  'one SELECT + HOLD,',result,'/'.join(screen))
        finally:
            server.shutdown()
            thread.join(timeout=3)
