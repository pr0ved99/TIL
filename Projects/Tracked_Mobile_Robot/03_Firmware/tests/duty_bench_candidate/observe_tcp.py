"""Read only local Linux socket counters for one TMR endpoint. No payloads or probes."""
from datetime import datetime
from ipaddress import IPv4Address
from pathlib import Path
import csv
import re
import subprocess
import sys
import time


def record(ip, path, seconds):
    if not ip.is_private or ip.is_global or ip.is_loopback or ip.is_unspecified:
        raise ValueError("Expected a private LAN address")
    done = path.with_suffix('.done')
    if not 1 <= seconds <= 1200 or done.exists():
        raise ValueError("Check duration and stop marker")
    start = time.monotonic()
    with path.open('x') as log:
        out = csv.writer(log, lineterminator='\n')
        out.writerow(['time', 'elapsed_s', 'local_port', 'app', 'recv_q', 'send_q',
                      'bytes_received', 'bytes_sent', 'lastrcv_ms', 'rtt_ms', 'rcv_ooopack'])
        while time.monotonic() - start < seconds and not done.exists():
            result = subprocess.run(['ss','-HntipO','state','established','dst',f'{ip}:80'],
                                    timeout=2, text=True, capture_output=True, check=True)
            stamp = datetime.now().astimezone().isoformat(timespec='milliseconds')
            elapsed = round(time.monotonic() - start, 4)
            for row in result.stdout.splitlines():
                app = re.search(r'users:\(\("(chrome|python[0-9.]*)"', row)
                if not app:
                    continue
                rx, tx, local, _ = row.split(maxsplit=3)
                fields = dict(re.findall(r'\b([a-z_]+):([0-9.]+)', row))
                out.writerow([stamp, elapsed, local.rsplit(':',1)[-1], app[1], rx, tx,
                              *(fields.get(k,'') for k in ('bytes_received', 'bytes_sent',
                                                          'lastrcv', 'rtt', 'rcv_ooopack'))])
            log.flush()
            time.sleep(0.05)


if __name__ == '__main__':
    record(IPv4Address(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]))
