"""Actual browser + loopback-only WebSocket + PC emulation. No serial, Wi-Fi, or board access."""
import asyncio, json, time, sys
from pathlib import Path
from websockets.asyncio.server import serve
from websockets.exceptions import ConnectionClosed
base=Path(__file__).resolve().parent
body=(base/'page.html').read_text()
async def page(c,req):
    if req.path=='/ws':
        if req.headers.get('Origin')!=origin:return c.respond(403,'LOCAL ONLY')
        return
    if req.path!='/':return c.respond(404,'Local only')
    r=c.respond(200,body)
    del r.headers['Content-Type']
    r.headers['Content-Type']='text/html; charset=utf-8'
    r.headers['Content-Security-Policy']="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src "+origin.replace('http:','ws:')+'/ws'
    return r

def log(k,**data):
    print(json.dumps(dict(at_ms=round(time.monotonic()*1000,3),kind=k,**data)),flush=True)

async def run(c):
    global invoked
    if invoked:return
    invoked=True
    p=await asyncio.create_subprocess_exec(str(base/'drive'),'normal',stdin=-1,stdout=-1)
    start=time.monotonic()
    close=None
    phase=None
    try:
        for step in range(0,14000,20):
            pending=[]
            if close is None:
                while True:
                    try:
                        packet=await asyncio.wait_for(c.recv(),.001)
                    except asyncio.TimeoutError:break
                    except ConnectionClosed:
                        close=step
                        log('close',t=step)
                        pending.append('!close')
                        break
                    if not (packet.isascii() and packet.split(',')[0] in ('HELLO','ARM','CMD','DISARM') and
                            len(packet)<240 and '\n' not in packet and '\r' not in packet):
                        raise ValueError('wrong simulation input')
                    log('input',t=step,line=packet)
                    pending.append(packet)
            p.stdin.write(('\n'.join(pending+['!tick'])+'\n').encode())
            await p.stdin.drain()
            while True:
                line=(await asyncio.wait_for(p.stdout.readline(),.8)).decode().strip()
                if not line:raise RuntimeError('Native simulation exited')
                kind,_,data=line.partition(' ')
                if kind=='TICK':break
                if kind=='MSG':
                    m=json.loads(data)
                    if m.get('kind')=='control_state' and phase!=m['phase']:
                        phase=m['phase']
                        log('phase',t=step,phase=phase)
                    elif m.get('kind') in ('command_notice','command_result'):log('reply',t=step,message=m)
                    if close is None:
                        try:await c.send(data)
                        except ConnectionClosed:pass
                else:log(kind,t=step,line=data)
            if close is not None and step-close>=900:break
            await asyncio.sleep(max(0,start+(step+20)/1000-time.monotonic()))
    finally:
        p.stdin.close()
        log('end',rc=await p.wait())
        done.set()

async def main():
    global origin,done,invoked
    done=asyncio.Event()
    invoked=False
    async with serve(run,'127.0.0.1',0,process_request=page,compression=None,ping_interval=None) as server:
        origin='http://127.0.0.1:'+str(server.sockets[0].getsockname()[1])
        (base/'url').write_text(origin)
        await asyncio.wait_for(done.wait(),35)
if __name__=='__main__':asyncio.run(main())
