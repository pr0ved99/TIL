"""Read saved PC arrival times, not the times of physical braking."""
from pathlib import Path
from datetime import datetime
import json, gzip
root=Path(__file__).resolve().parent
def read(name):
    path=root/(name+'.jsonl')
    raw=path.read_bytes() if path.exists() else gzip.decompress(path.with_suffix('.jsonl.gz').read_bytes())
    return [json.loads(line) for line in raw.split(b'\n')[:-1]]
def time_ms(row):
    return datetime.fromisoformat(row['pc_time']).timestamp()*1000
def review():
    ui=read('ui')
    src=read('direct2')
    status=[r for r in src if isinstance(r.get('status'),dict)]
    stream=[r for r in ui if r['type']=='report']
    cmds=[r for r in ui if r['type']=='sent']
    def check(s):
        return all(s[k]==0 for k in ('vx_mmps','w_mradps','left_pwm','right_pwm','left_cps','right_cps','err','drop'))
    assert all(check(r['status']) for r in status+stream)
    assert all(r['vx_mmps']==r['w_mradps']==0 and not r.get('distance_mm',0) for r in cmds if r['cmd']=='CMD')
    index={(r['status']['boot_id'],r['status']['uptime_ms']):r['status'] for r in status}
    matches=0
    for r in stream:
        s=r['status']
        sample=index.get((s['boot_id'],s['uptime_ms']))
        if sample is not None:
            assert sample==s
            matches+=1
    arms=[r for r in cmds if r['cmd']=='ARM']
    results=[]
    for i,arm in enumerate(arms):
        start=time_ms(arm)
        end=time_ms(arms[i+1]) if i+1<len(arms) else time_ms(status[-1])+1
        segment=[r for r in ui if start<=time_ms(r)<end]
        observations=[r for r in status if start<=time_ms(r)<end]
        on=next((time_ms(r) for r in observations if r['status']['state']=='ARMED'),None)
        if on is None: continue
        off=next((r for r in observations if time_ms(r)>on and r['status']['state']=='DISARMED'),None)
        row=dict(arm_id=arm['request_id'],time=arm['pc_time'],zero_commands=sum(r['type']=='sent' and r.get('cmd')=='CMD' for r in segment))
        if off:
            row.update(off=off['pc_time'],off_reason=off['status']['reason'],last_seq=off['status']['last_seq'],
                rearmed=any(r['status']['state']=='ARMED' for r in observations if time_ms(r)>time_ms(off)))
            assert not row['rearmed']
        stop=next((r for r in segment if r['type']=='sent' and r['cmd']=='DISARM'),None)
        if stop:
            result=next((r for r in segment if r['type']=='command_result' and r['request_id']==stop['request_id'] and r['cmd']=='DISARM'),None)
            blur=next((r for r in segment if r.get('kind')=='blur'),None)
            row.update(stop_id=stop['request_id'],stop=stop['pc_time'],blur=blur and blur['pc_time'])
            if result and off:
                assert result['seq']==row['last_seq'] and result['status']=='OK'
                row['result_ms']=round((result['ts']-stop['ts'])*1000,3)
                row['direct_report_ms']=round(time_ms(off)-time_ms(stop),1)
        results.append(row)
    return dict(direct_reports=len(status),browser_reports=len(stream),matched=matches,all_cmd_zero=True,
                all_pwm_cps_zero=True,events=results)
if __name__=='__main__':print(json.dumps(review(),indent=2))
