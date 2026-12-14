"""Find a start hypothesis on the 19 map using the first second of each new clip only."""
import json
import math
import sys
import numpy as np
from scipy.ndimage import distance_transform_edt
from scipy.optimize import minimize
from scipy.spatial import cKDTree

from inputs import HERE, clip, load_map, rotation, as_pose

image, origin, cell, digest = load_map()
occupied = origin + (np.argwhere(image==0)[:,::-1]+.5)*cell
tree = cKDTree(occupied)


def unique(points, size):
    idx = np.unique(np.floor(points/size),axis=0,return_index=True)[1]
    return points[idx]


def error(points, pose):
    return tree.query(points @ rotation(pose[2]).T + pose[:2])[0]


def scores(points, pose):
    residual = error(points,pose)
    return dict(points=len(residual),within_10cm_pct=round(100*float(np.mean(residual<=.10)),2),
                median_cm=round(100*float(np.median(residual)),2),
                p90_cm=round(100*float(np.percentile(residual,90)),2))


def candidates(points):
    # Keep spatially distinct endpoints. Coarse search over free map cells and 120 headings.
    fine=unique(points,.035)
    sparse=unique(points,.08)
    xy=np.argwhere((image==254) & (distance_transform_edt(image!=0)*cell>=.12))[:,::-1]
    dist=distance_transform_edt(image!=0)*cell
    likelihood=np.exp(-.5*(dist/.09)**2)
    pad=int(np.ceil(np.max(np.linalg.norm(sparse,axis=1))/cell))+2
    field=np.pad(likelihood,pad)
    centers=(xy[:,1]+pad)*field.shape[1]+xy[:,0]+pad
    flat=field.ravel()
    headings=np.deg2rad(np.arange(-180,180,3))
    grid=[]
    for angle in headings:
        offsets=np.rint(sparse @ rotation(angle).T /cell).astype(int)
        shifts=offsets[:,1]*field.shape[1]+offsets[:,0]
        grid.append(flat[centers[:,None]+shifts].mean(axis=1))
    grid=np.asarray(grid)
    seeds=[]
    for _ in range(7):
        a,i=np.unravel_index(np.argmax(grid),grid.shape)
        angle=headings[a]
        x,y=origin+(xy[i]+.5)*cell
        seeds.append(np.array([x,y,angle]))
        close_xy=np.linalg.norm(xy-xy[i],axis=1)*cell<.35
        close_dir=np.cos(headings-angle)>np.cos(np.deg2rad(18))
        grid[np.ix_(close_dir,close_xy)]=-1
    def loss(p):
        return -float(np.mean(np.exp(-.5*(error(fine,p)/.08)**2)))
    found=[]
    for seed in seeds:
        bound=np.array([.12,.12,.10])
        opt=minimize(loss,seed,method='L-BFGS-B',bounds=list(zip(seed-bound,seed+bound)))
        pos=opt.x
        col,row=np.floor((pos[:2]-origin)/cell).astype(int)
        if 0<=row<len(image) and 0<=col<image.shape[1] and image[row,col]==254:
            found.append(dict(pose=as_pose(pos),score=round(-loss(pos),5),**scores(fine,pos)))
    return sorted(found,key=lambda p:-p["score"])


def estimate(case):
    ts, pts, odom, masked = clip(case)
    seed_scans=sum(ts<ts[0]+1.)
    hypotheses=candidates(np.vstack(pts[:seed_scans]))
    return dict(source=case, scans=len(ts), seed_scans=int(seed_scans),grid_sha256=digest,
                first_stamp=float(ts[0]),last_stamp=float(ts[-1]), masked_points=masked,
                candidates=hypotheses)


if __name__ == '__main__':
    report={}
    for case in ("forward","turn","hand","placed"):
        report[case]=estimate(case)
        print(case,report[case]['candidates'][:2],flush=True)
    if '--write' in sys.argv:
        (HERE/'seeds.json').write_text(json.dumps(report,indent=2)+'\n')
    else:
        assert json.loads((HERE/'seeds.json').read_text())==report
