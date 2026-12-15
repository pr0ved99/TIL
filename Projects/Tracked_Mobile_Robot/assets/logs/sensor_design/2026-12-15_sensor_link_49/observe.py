"""Receive status and preview snapshots only, with the same HELLO as opening the UI."""
import json, time, sys
from datetime import datetime
from pathlib import Path
from ipaddress import IPv4Address
from websockets.sync.client import connect

ip=IPv4Address(sys.argv[1])
dest=Path(sys.argv[2])
period=int(sys.argv[3])
if not ip.is_private or ip.is_loopback or dest.exists() or not 1<=period<=1200:
    raise SystemExit('Check address, file and duration')
previous=None
esp_boot=None
with dest.open('x') as out, connect(f'ws://{ip}/ws',open_timeout=4,close_timeout=2,
     compression=None,ping_interval=None,proxy=None) as ws:
    start=time.monotonic()
    ws.send('HELLO')
    n=0
    while time.monotonic()-start < period and not dest.with_suffix('.done').exists():
        m=json.loads(ws.recv(timeout=3))
        status=m.get('source')=='STM_UART'
        if not status and m.get('kind')!='pv_state':continue
        if 'ticket' in m: m['offered']=bool(m.pop('ticket'))
        t=round(time.monotonic()-start,4)
        out.write(json.dumps([datetime.now().astimezone().isoformat(timespec='milliseconds'),t,m],separators=(',',':'))+'\n')
        out.flush()
        n+=1
        boot=m['boot_id'] if status else m['boot']
        if esp_boot is None:esp_boot=boot
        if esp_boot!=boot: raise SystemExit('ESP reboot')
        if status:
            if m['left_pwm'] or m['right_pwm'] or m['vx_mmps'] or m['w_mradps']:
                raise SystemExit('Unexpected reported output')
        else:
            item=(m['phase'],m['owner'],m['sel'],m['proposed'],m['fresh'],m['left'],m['right'],m['offered'])
            if previous!=item:print(t,item,flush=True)
            previous=item
    print(n,'frames',round(time.monotonic()-start,3),'s')
