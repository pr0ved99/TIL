from events import read,review,time_ms
import json
raw=read("ui")
status=read("direct2")
r=review()
for d in r['events']:
    end=next(x for x in raw if x.get('type')=='sent' and x.get('request_id')==d['stop_id'] and x.get('cmd')=='DISARM')
    found=next(x for x in status if x['pc_time']==d['off'])
    marker=next(x for x in raw if x.get('kind') in ('blur','hidden') and abs(time_ms(end)-x['at'])<10)
    assert found['status']['reason']=='DISARM'
    d.update(cause_observed=marker['kind'],zero_report_after_ms=round(time_ms(found)-time_ms(end),2))
    next_arm=next((x for x in raw if x.get('type')=='sent' and x.get('cmd')=='ARM' and time_ms(x)>time_ms(found)),None)
    tail=[x for x in status if time_ms(x)>=time_ms(found) and (not next_arm or time_ms(x)<time_ms(next_arm))]
    assert all(x['status']['state']=='DISARMED' for x in tail)
    d['hold_s']=round((time_ms(tail[-1])-time_ms(found))/1000,3)
assert len(r['events'])==3
print(json.dumps(r,indent=2))
