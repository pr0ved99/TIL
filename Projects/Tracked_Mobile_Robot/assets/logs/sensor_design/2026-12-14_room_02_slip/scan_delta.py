"""Offline odometry candidate. No map, SLAM pose, landmarks, commands or future scans."""
import numpy as np
from scipy.spatial import cKDTree

SPAN=4  # ~0.4 s at 10 Hz
def rot(theta):
    c,s=np.cos(theta),np.sin(theta)
    return np.array([[c,-s],[s,c]])


def points(scan, mount):
    shift, angle = mount
    ranges=np.asarray(scan.ranges)
    keep=np.flatnonzero(np.isfinite(ranges)&(ranges>=.25)&(ranges<=min(scan.range_max, 8.)))
    a=angle+scan.angle_min+scan.angle_increment*keep
    return shift+ranges[keep,None]*np.column_stack((np.cos(a),np.sin(a)))


def fit(target, moving, initial):
    """Point-to-line fit in a common orientation. Fit yaw as nuisance, never inject it."""
    # Estimate normals only where the neighbouring rays agree on a local line.
    l,r=np.roll(target,2,axis=0),np.roll(target,-2,axis=0)
    edge=r-l
    length=np.linalg.norm(edge,axis=1)
    n=np.column_stack((-edge[:,1],edge[:,0]))/np.maximum(length[:,None],1e-9)
    ok=(length>.025)&(length<.35)&(abs((n*(target-l)).sum(axis=1))<.025)
    if ok.sum()<80 or len(moving)<100:
        return
    target,n=target[ok],n[ok]
    tree=cKDTree(target)
    xy=initial.copy()
    angle=0.
    for it in range(9):
        rp=moving@rot(angle).T
        p=rp+xy
        d,j=tree.query(p)
        valid=d<.10
        if valid.sum()<max(90,len(moving)*.5):
            return
        x=rp[valid]
        u=n[j[valid]]
        err=((p[valid]-target[j[valid]])*u).sum(axis=1)
        if it==0:
            before=np.median(abs(err))
        w=1./(1.+(err/.025)**2)
        mat=np.column_stack((u,x[:,0]*u[:,1]-x[:,1]*u[:,0]))
        h=(mat.T*w)@mat
        if np.linalg.eigvalsh(h)[0]<10:
            return
        change=np.linalg.solve(h,-mat.T@(w*err))
        xy+=change[:2]
        angle+=change[2]
        if np.linalg.norm(change)<.00005:
            break
    return xy,angle,before,np.median(abs(err)),valid.mean()


def step(a,b,dt,previous,current):
    # Rotate both clouds into odom axes. The translation discrepancy is now in odom.
    yaw=abs(current[2]-previous[2])
    if not (.32<=dt<=.5 and np.deg2rad(2)<=yaw<=np.deg2rad(28)):
        return
    prior=current[:2]-previous[:2]
    a=a@rot(previous[2]).T
    b=b@rot(current[2]).T
    f=fit(a,b,prior)
    if f is None:
        return
    d=f[0]-prior
    if not (.018<np.linalg.norm(d)<=.16*dt):
        return
    back=fit(b,a,-prior)
    if back is None:
        return
    if any(abs(r[1])>np.deg2rad(1.5) or r[3]>.022 or r[3]>.8*r[2] for r in (f,back)):
        return
    if np.linalg.norm(f[0]+back[0])>.01 or abs(f[1]+back[1])>np.deg2rad(.4):
        return
    return (f[0]-back[0])*.5-prior


def corrections(t,odom,clouds,required=2):
    assert len(t)==len(odom)==len(clouds) and np.all(np.diff(t)>0)
    increments=np.zeros((len(t),2))
    assert required in (2,6)
    last=None
    streak=0
    for i in range(SPAN,len(t)):
        j=i-SPAN
        change=step(clouds[j],clouds[i],t[i]-t[j],odom[j],odom[i])
        # Reject isolated matches and sudden reversals (cosine at least 0.8).
        if (change is not None and last is not None and
                change @ last >= .8*np.linalg.norm(last)*np.linalg.norm(change)):
            streak+=1
        else:
            streak=int(change is not None)
        if streak>=required:
            # Four overlapping windows see the same constant error rate.
            increments[i]=change/SPAN
        last=change
    return increments
