"""Offline native fixture only. Replay the local browser trace and toggle mock S0 after DISARM."""
import json, sys, subprocess
from collections import defaultdict
from pathlib import Path
root=Path(__file__).resolve().parent
pulses=defaultdict(list)
for line in (root/'onlyD.trace').read_text().splitlines():
    row=json.loads(line)
    if row['kind']=='input':
        pulses[row['t']].append(row['line'])
last=max(pulses)
assert pulses[last][0].startswith('DISARM,')
pulses[last+600].append('!estop')
pulses[last+1000].append('!release')
stream=''.join(''.join(s+'\n' for s in pulses[t]+['!tick']) for t in range(0,last+1600,20))
result=subprocess.run([str(Path(sys.argv[1]).resolve()/'drive'),'normal'],input=stream,capture_output=True,text=True,check=True,timeout=5)
seq=[]
for line in result.stdout.splitlines():
    if line.startswith('OBS '):
        _,at,state,reason,v,w,left,right,cmd=line.split()
        if int(at)>=last:
            assert v==w==left==right=='0'
            seq.append([int(at),state,reason])
assert [s[2] for s in seq]==['DISARM','ESTOP_ACTIVE','ESTOP_LATCHED']
print(json.dumps({'mock_input_ms':last+600,'mock_release_ms':last+1000,'stm_changes':seq},indent=2))
