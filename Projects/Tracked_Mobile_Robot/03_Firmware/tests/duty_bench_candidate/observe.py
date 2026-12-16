"""Receive bench status only. No control messages or reconnects. Stop with <name>.done."""
from datetime import datetime
from ipaddress import IPv4Address
import json
from pathlib import Path
import sys
import time


def record(ip, path, seconds, *, until=None):
    from websockets.sync.client import connect

    if not (ip.is_private and ip.is_global is False) or ip.is_loopback or ip.is_unspecified:
        raise ValueError("Expected a private LAN address")
    done = path.with_suffix('.done')
    if not 1 <= seconds <= 1200 or done.exists():
        raise ValueError("Check duration and stop marker")
    boot = previous = None
    start = time.monotonic()
    with path.open('x') as log, connect(f'ws://{ip}/ws', open_timeout=4, close_timeout=2,
                                        compression=None, ping_interval=None, proxy=None) as ws:
        ws.send('HELLO')
        while time.monotonic() - start < seconds and not done.exists():
            msg = json.loads(ws.recv(timeout=3))
            status = msg.get('source') == 'STM_UART'
            if not status and msg.get('kind') != 'pv_state':
                continue
            if 'ticket' in msg:
                msg['offered'] = bool(msg.pop('ticket'))
            stamp = datetime.now().astimezone().isoformat(timespec='milliseconds')
            elapsed = round(time.monotonic()-start, 4)
            log.write(json.dumps([stamp, elapsed, msg], separators=(',', ':')) + '\n')
            log.flush()
            current = msg['boot_id' if status else 'boot']
            if boot is not None and current != boot:
                raise RuntimeError('ESP reboot')
            boot = current
            if not status:
                now = tuple(msg[k] for k in ('phase', 'index', 'level', 'reason', 'sides'))
                if previous != now:
                    print(stamp, now, flush=True)
                    previous = now
            if until is not None and until(elapsed, msg):
                return True
    return False


if __name__ == '__main__':
    record(IPv4Address(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]))
