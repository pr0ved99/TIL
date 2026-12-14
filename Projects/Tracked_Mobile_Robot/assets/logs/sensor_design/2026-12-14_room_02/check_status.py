"""Check one real zero-output ARMED row with a simulated clock and no network access."""
from pathlib import Path
import sys, json, gzip, tempfile
from datetime import datetime, timedelta
from unittest.mock import patch
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[3]/'05_ROS2_Integration/bench/encoder_odom'))
from local_status import latest

with gzip.open(here/'run02/status.ndjson.gz') as f:
    last = json.loads(list(f)[-1])
with gzip.open(here/'run02/browser.ndjson.gz') as f:
    row = next(r for r in map(json.loads, f) if r.get('status') == last['status'])
boot = row['status']['boot_id']
with tempfile.TemporaryDirectory() as tmp, patch('socket.socket',side_effect=AssertionError):
    file = Path(tmp)/'ui.jsonl'
    file.write_text(json.dumps(row)+'\n')
    with patch('local_status.time.monotonic_ns',return_value=row['monotonic_ns']+20_000_000), patch('local_status.datetime',wraps=datetime) as clock:
        clock.now.return_value = datetime.fromisoformat(row['pc_time']) + timedelta(milliseconds=20)
        state = latest(file, boot)
        assert state['state']=='ARMED' and state['left_pwm']==state['right_pwm']==0
        print('Offline playback of observed browser row at +20ms',state)
