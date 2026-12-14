"""Check an independent ROOM-02 recording against its final map and the Nav2 reload."""
import sys, gzip, json, hashlib, re, math
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent/'2026-12-14_sensor_link_19'))
from analyze_room import bag, stamp, yaw, when, pose_series, kst, mask_chassis, mount
run=root/'run02'
def load(name):
    with gzip.open(run/name) as f:
        return [json.loads(line) for line in f]
rows=load("status.ndjson.gz")
direct=load("direct.ndjson.gz")
ss=[r["status"] for r in rows]
times=np.array([when(r) for r in rows])
data,static=bag(run)
odom=data["/odom"]
tf=data["/tf"]
pt,pp=pose_series(odom)
assert len(odom)==len(tf)
for a,b in zip(odom,tf):
    assert a.header==b.header and a.child_frame_id==b.child_frame_id
    p,q=a.pose.pose,b.transform
    assert (p.position.x,p.position.y,p.position.z)==(q.translation.x,q.translation.y,q.translation.z)
    assert p.orientation==q.rotation
scans,labels,filtered=[data[k] for k in ("/c1_live/scan","/c1_live/front_range","/c1_map/scan")]
assert len(scans)==len(labels) and all(a.header==b.header for a,b in zip(scans,labels))
ids=np.array([int(re.search(r"\[#(\d+)\]",m.text)[1]) for m in labels])
st=np.array([stamp(m) for m in scans])
mt=np.array([stamp(m) for m in filtered])
assert np.all(np.diff(ids)>0)
begin,end=np.searchsorted(st,mt[0]),np.searchsorted(st,mt[-1])+1
assert np.array_equal(mt,st[begin:end]) and pt[0]<mt[0] and mt[-1]<pt[-1]
offset,angle=mount(static)
masked=0
for original,m in zip(scans[begin:end],filtered):
    masked+=mask_chassis(original,*offset,angle)
    assert original.header==m.header and np.array_equal(original.ranges,m.ranges,equal_nan=True)
status=json.loads((run/"grid/status.json").read_text())
assert masked==status["masked"] and len(filtered)==status["forwarded"]
restored=json.loads((run/"reload.json").read_text())
grids=data["/map"]
assert restored["grid_sha256"]==hashlib.sha256(np.asarray(grids[-1].data,dtype="i1").tobytes()).hexdigest()
pose_stamps=set(mt)
poses=data["/pose"]
assert all(stamp(m) in pose_stamps for m in poses)
pose=np.array([(stamp(m),m.pose.pose.position.x,m.pose.pose.position.y,math.degrees(yaw(m.pose.pose.orientation))) for m in poses])
np.savetxt(run/"poses.csv",pose,fmt=["%.6f","%.5f","%.5f","%.3f"],delimiter=",",header="scan_s,x_m,y_m,yaw_deg",comments="")
def length(xy):
    return round(float(np.linalg.norm(np.diff(xy,axis=0),axis=1).sum()),3)
def peak(seq):
    return round(float(np.max(np.diff(seq))*1000),3)
moving=np.flatnonzero([bool(s["left_pwm"] or s["right_pwm"]) for s in ss])
assert mt[0]<times[moving[0]]<=times[moving[-1]]<mt[-1]
browser=[r for r in load("browser.ndjson.gz") if "status" in r]
from audit_pair import audit
paired=audit(direct,browser,rows)
assert paired==json.loads((run/'pair.json').read_text())
def events(rows):
    st=[(r['status']['state'],r['status']['reason']) for r in rows]
    return [(kst(when(row)),*st[i]) for i,row in enumerate(rows) if not i or st[i-1]!=st[i]]
def stops(r):
    return not any(r['status'][v] for v in ('left_pwm','right_pwm','left_cps','right_cps','vx_mmps','w_mradps'))
fault=next(i for i,r in enumerate(browser) if r['status']['reason']=='ESTOP_ACTIVE')
final_active=max(i for i,r in enumerate(browser[:fault]) if not stops(r))
assert all(not any(r["status"][v] for v in ("left_pwm","right_pwm","vx_mmps","w_mradps")) for r in browser[final_active+1:])
first_err=next(i for i,r in enumerate(browser) if r['status']['err'])
def peak_interval(log):
    i=int(np.argmax(np.diff([r["monotonic_ns"] for r in log])))
    return [kst(when(r)) for r in log[i:i+2]]

last=browser[-1]['status']
result=dict(topics={k:len(v) for k,v in data.items()},pairs=paired,raw_transitions=events(rows),
            ui_transitions=events(browser),last_ui=kst(when(browser[-1])),ui_final_err=last['err'],
            direct_peak_times=peak_interval(direct),
            ui_first_err=kst(when(browser[first_err])),
            after_estop_count_change=[int(last[key])-int(browser[fault]["status"][key]) for key in ("left_count","right_count")],
            ui_zero_since=kst(when(browser[final_active+1])),last_combined=kst(times[-1]),
            ui_zero_until_estop_s=round(when(browser[fault])-when(browser[final_active+1]),3),
            raw_err_max=max(s['err'] for s in ss),raw_drop_max=max(s['drop'] for s in ss),
            one_boot=len({r["status"]["boot_id"] for r in rows+browser})==1,
            odom_tf_pairs=len(pt),odom_max_ms=peak(pt),odom_m=length(pp[:,:2]),
            motor_output_start=kst(times[moving[0]]),motor_output_end=kst(times[moving[-1]]),
            scan_ids=[int(ids[0]),int(ids[-1])],missing_ids=list(map(int,sorted(set(range(ids[0],ids[-1]+1))-set(ids)))),
            forwarded=len(mt),mapping_first=kst(mt[0]),mapping_last=kst(mt[-1]),
            forwarded_max_ms=peak(mt),later_raw_scans=int(len(st)-end),halt=status["halt"],
            slam_poses=len(pose),slam_length_m=length(pose[:,1:3]),last_slam_pose=kst(pose[-1,0]),
            grid=restored)
print(json.dumps(result,indent=2))
