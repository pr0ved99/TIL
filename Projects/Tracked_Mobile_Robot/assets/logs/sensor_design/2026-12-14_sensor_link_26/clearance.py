"""Continuous distance from a polyline to a union of closed, axis-aligned squares."""
import numpy as np


def closest(path, centers, side):
    """Return distance, segment, progress on segment, nearest square and both witnesses.

    A slab test catches crossing/touching/interior segments. For disjoint sets,
    a minimizing pair contains a segment endpoint or a rectangle vertex,
    including parallel edges. This is independent of Nav2 grid sampling.
    """
    p = np.asarray(path, dtype=float)
    centers = np.asarray(centers, dtype=float)
    if len(p)<2 or not len(centers) or side<=0 or not np.isfinite(p).all():
        raise ValueError('Expected a finite polyline and nonempty map cells')
    lo,hi = centers-side/2,centers+side/2
    best=None
    for k,(a,b) in enumerate(zip(p,p[1:])):
        delta=b-a
        sq_len=delta@delta
        # Skip boxes whose bounding rectangles cannot improve the current minimum.
        keep=np.arange(len(centers))
        if best:
            d=best[0]
            keep=np.flatnonzero(np.all((lo<=np.maximum(a,b)+d)&(hi>=np.minimum(a,b)-d),axis=1))
        if not len(keep):
            continue
        lower,upper=lo[keep],hi[keep]
        begin=np.zeros(len(keep))
        end=np.ones(len(keep))
        for j in (0,1):
            if delta[j]==0:
                end[(lower[:,j]>a[j])|(upper[:,j]<a[j])]=-1.
            else:
                u=(lower[:,j]-a[j])/delta[j]
                v=(upper[:,j]-a[j])/delta[j]
                begin=np.maximum(begin,np.minimum(u,v))
                end=np.minimum(end,np.maximum(u,v))
        hits=np.flatnonzero(begin<=end)
        if len(hits):
            i=hits[0]
            point=a+delta*begin[i]
            return 0., k, float(begin[i]), int(keep[i]), point, point
        for frac,x in ((0.,a),(1.,b)):
            edge=np.clip(x,lower,upper)
            dist=np.linalg.norm(edge-x,axis=1)
            i=np.argmin(dist)
            if not best or dist[i]<best[0]:
                best=(float(dist[i]),k,frac,int(keep[i]),x,edge[i])
        if sq_len==0:
            continue
        corners=(lower[:,None,:]+side*np.array([[0,0],[1,0],[0,1],[1,1]])).reshape(-1,2)
        t=np.clip(((corners-a)*delta).sum(axis=1)/sq_len,0.,1.)
        pts=a+t[:,None]*delta
        dist=np.linalg.norm(corners-pts,axis=1)
        i=np.argmin(dist)
        if dist[i]<best[0]:
            best=(float(dist[i]),k,float(t[i]),int(keep[i//4]),pts[i],corners[i])
    return best
