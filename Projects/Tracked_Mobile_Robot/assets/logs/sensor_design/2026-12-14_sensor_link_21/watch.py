from pathlib import Path
import json,time,sys
root=Path(__file__).parent
out=root/'run01'
begin=time.monotonic()
boot=int((root/'boot').read_text())
def halt(message):
 print('STOP',message,flush=True)
 if out.is_dir(): (out/'STOP').touch()
 sys.exit()
with (root/'ui.jsonl').open('rb') as stream:
 stream.seek(0,2)
 line=b''
 nextlog=0
 last=time.monotonic()
 while time.monotonic()-begin<190:
  line+=stream.readline()
  if line.endswith(b'\n'):
   r=json.loads(line)
   line=b''
   s=r.get('status')
   if not s or s.get('boot_id')!=boot or (s['state'],s['reason'])!=('FAULT','ESTOP_ACTIVE') or any(s[k] for k in ('vx_mmps','w_mradps','left_cps','right_cps','left_pwm','right_pwm','err','drop')):
    halt('status check')
   last=time.monotonic()
  else:time.sleep(.025)
  if time.monotonic()-last>2:halt('ui over 2s')
  if (out/'failure.json').exists():halt('child process exited')
  if (out/'STOP').exists():sys.exit()
  if time.monotonic()>=nextlog:
   print(round(time.monotonic()-begin,2),'s, last UI age',round(time.monotonic()-last,3),flush=True)
   nextlog=time.monotonic()+10
 halt('time limit')
