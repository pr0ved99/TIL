"""Read-only snapshots of the status endpoint. Does not open a control session."""
import datetime
import http.client
import json
from pathlib import Path
import sys
import time

with Path(sys.argv[1]).open("x") as f:
    for _ in range(5):
        con = http.client.HTTPConnection('192.168.0.17', timeout=2)
        try:
            con.request('GET','/api/status',headers={'Connection':'close'})
            res = con.getresponse()
            assert res.status == 200
            msg=json.loads(res.read())
            now=datetime.datetime.now().astimezone().isoformat(timespec='milliseconds')
            print(json.dumps([now,msg]),file=f,flush=True)
            print(now,*[msg[k] for k in ('boot_id','stm_t_ms','startup_state','state','reason','stm_age_ms','encoder_valid','left_pwm','right_pwm','left_cps','right_cps','left_count','right_count')])
        finally:
            con.close()
        time.sleep(.14)
