"""Freeze the final AMCL TF pose and test rays that never entered Nav2."""
from pathlib import Path
import hashlib
import json
import sys

import numpy as np
from inputs import HERE, HOLDOUT_SEC, clip, as_pose, rotation
from seed import scores, digest


def compose(odom, tf):
    stamps = tf[:,0]
    p = np.stack([np.interp(stamps,odom[:,0],a) for a in odom[:,1:].T],axis=1)
    p[:,2] += tf[:,3]
    p[:,:2] = np.array([rotation(yaw)@xy for xy,yaw in zip(p[:,:2],tf[:,3])])+tf[:,1:3]
    p[:,2] = np.unwrap(p[:,2])
    return p


def relative(path):
    delta=path[-1]-path[0]
    return dict(shift_cm=round(float(np.linalg.norm(delta[:2])*100),3),
                turn_deg=round(float(np.rad2deg(np.angle(np.exp(1j*delta[2])))),3))


def score(base, name, inputs):
    ts,pts,odom,_=inputs
    d=base/name
    result=json.loads((d/"playback.json").read_text())
    assert result["map_sha256"]==digest
    tf=np.loadtxt(d/"map_odom.csv",delimiter=",",skiprows=1,ndmin=2)
    amcl=np.loadtxt(d/"amcl.csv",delimiter=",",skiprows=1,ndmin=2)
    received=ts<ts[-1]-HOLDOUT_SEC
    assert result["input_scans"]==len(tf)==sum(received)
    assert result["held_out"]==sum(~received) and tf[-1,0]<ts[~received][0]
    assert np.allclose(tf[:,0],ts[received],rtol=0,atol=1e-6)
    path=compose(odom,tf)
    # Each scan has a map transform. New particle estimates appear only on updates.
    idx=np.abs(amcl[:,0,None]-tf[:,0]).argmin(axis=1)
    assert np.max(np.abs(amcl[:,0]-tf[idx,0]))<1e-6
    diff=path[idx]-amcl[:,1:4]
    diff[:,2]=np.angle(np.exp(1j*diff[:,2]))
    assert np.max(np.abs(diff))<1e-4
    # The final interval is stationary by the selection protocol. Quantify the
    # measured residual odometry, but never feed it into the held-out pose.
    rest=odom[odom[:,0]>=tf[-1,0],1:]
    frozen=path[-1]
    withheld=np.vstack(pts[len(tf):])
    digest_points=hashlib.sha256(ts[~received].astype('<f8').tobytes()+withheld.astype('<f8').tobytes()).hexdigest()
    return dict(test_points_sha256=digest_points,initial_pose=as_pose(path[0]),final_pose=as_pose(frozen),
                scans=len(tf),estimates=len(amcl),withheld_scans=len(ts)-len(tf),
                tf_pose_max_abs_diff=round(float(np.max(np.abs(diff))),8),
                motion=relative(path),stationary_odom_change=relative(rest),
                held_out=scores(withheld,frozen))


def evaluate(base):
    result={}
    for case in ("forward","turn","hand","placed"):
        inputs=clip(case)
        variants=[case]
        if case in ("forward","turn"):
            variants += [case+"_origin",case+"_offset"]
        for name in variants:
            v=score(base,name,inputs)
            result[name]=v
            print(name, v["final_pose"],v["motion"],v["held_out"],v["stationary_odom_change"])
    # Candidate and control must see exactly the same unseen points.
    for group in (("forward","forward_offset","forward_origin"),
                  ("turn","turn_offset","turn_origin"),("hand","placed")):
        assert len({result[k]["test_points_sha256"] for k in group})==1
    return result


if __name__=="__main__":
    result=evaluate(HERE)
    if "--write" in sys.argv:
        (HERE/"metrics.json").write_text(json.dumps(result,indent=2)+"\n")
    else:
        assert result==json.loads((HERE/"metrics.json").read_text())
