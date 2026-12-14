"""Score identical scan timestamps and check the oriented footprint against closed grid squares."""
from datetime import datetime, timedelta, timezone
import gzip
from itertools import groupby
import cv2
from source import (HERE, RUN, STEP, ORIGIN, RAW, REVIEW, SEVEN, HALF, MIRROR,
                    inputs, align, wrap, np, json)
from analyze import rotation, fit, distances

KST = timezone(timedelta(hours=9))
CASES = ["raw", "review", "raw_repeat", "review_repeat", "offset", "alpha4", "alpha4_offset"]


def when(sec):
    return datetime.fromtimestamp(sec,KST).isoformat(timespec="milliseconds")


def error(est, ref):
    return np.linalg.norm(est[:,:2]-ref[:,:2],axis=1)*100, np.abs(np.degrees(wrap(est[:,2]-ref[:,2])))


def stats(values):
    return dict(zip(["median","p95","max"],np.percentile(values,[50,95,100]).round(4).tolist()))


def summary(est,ref):
    pos,deg=error(est,ref)
    return dict(n=len(pos),xy_cm=stats(pos),angle_deg=stats(deg))


def footprint(xy,a):
    return np.array([[-1,-1],[1,-1],[1,1],[-1,1]])*HALF @ rotation(a).T + xy


def overlap(path, grid):
    out={}
    for k,(x,y,a) in enumerate(path):
        m,n=np.floor(([x,y]-ORIGIN)/STEP).astype(int)
        # Half-diagonal is 0.1903 m. A surrounding 11 by 11 window covers the full footprint.
        i,j=np.meshgrid(np.arange(m-5,m+6),np.arange(n-5,n+6))
        center=np.stack((i+.5,j+.5),axis=-1)*STEP+ORIGIN
        local=center-[x,y]
        uv=local @ rotation(a)
        c,s=abs(np.cos(a)),abs(np.sin(a))
        h=STEP/2
        # Separating axes are map x/y and the two body axes.
        inside=(np.all(abs(uv)<=HALF+h*(c+s),axis=-1)
                & np.all(abs(local)<=np.abs(rotation(a))@HALF+h,axis=-1))
        assert ((i[inside]>=0)&(j[inside]>=0)&(i[inside]<grid.shape[1])&(j[inside]<grid.shape[0])).all()
        occ,unknown=[],[]
        body=footprint([x,y],a).astype('float32')
        for u,v in zip(i[inside],j[inside]):
            if grid[v,u]==205:
                unknown.append([int(u),int(v)])
            if grid[v,u]!=0:
                continue
            box=(ORIGIN+STEP*(np.array([u,v])+[[0,0],[1,0],[1,1],[0,1]])).astype('float32')
            area,_=cv2.intersectConvexConvex(body,box)
            occ.append(dict(cell=[int(u),int(v)],area_cm2=round(area*1e4,4)))
        if occ or unknown:
            out[k]=dict(occupied=occ,unknown=unknown)
    return out


def cells_at(maps,t,cells):
    j=np.searchsorted([row[0] for row in maps],t,side='right')-1
    assert j>=0
    _,org,g=maps[j]
    uv=np.floor((ORIGIN+(np.asarray(cells)+.5)*STEP-org)/STEP).astype(int)
    return [int(g[y,x]) for x,y in uv]


def cloud(m,laser):
    offset,a=laser
    r=np.asarray(m.ranges)
    j=np.flatnonzero(np.isfinite(r)&(r>=.25)&(r<=min(m.range_max,15.)))
    angle=m.angle_min+j*m.angle_increment+a
    return offset+r[j,None]*np.column_stack((np.cos(angle),np.sin(angle)))


def transform(pair, angle, xy):
    a,b=pair
    return distances(a,b@rotation(angle).T+xy)


def diagnose(t,ref_scans,tracks,laser):
    # Last reference before sustained left turn to last reference while it was requested.
    i,j=312,320
    pair=[cloud(ref_scans[k],laser) for k in (i,j)]
    motion={}
    for key,path in tracks.items():
        a,b=path[i],path[j]
        xy=(b[:2]-a[:2])@rotation(a[2])
        theta=wrap(b[2]-a[2])
        motion[key]=dict(xy_cm=np.round(100*xy,3).tolist(),distance_cm=round(float(np.linalg.norm(xy)*100),3),
                         angle_deg=round(float(np.degrees(theta)),3),residual=transform(pair,theta,xy))
    for key,ab in [('icp',pair),('icp_reverse',pair[::-1])]:
        result=fit(*ab)
        move=result['xy_m']
        motion[key]=dict(**result,distance_cm=round(float(np.linalg.norm(move)*100),3),
                         residual=transform(ab,np.deg2rad(result['yaw_deg']),move))
    rows=[]
    with gzip.open(RUN/'status.ndjson.gz') as f:
        for obs in map(json.loads,f):
            tick=datetime.fromisoformat(obs['pc_time']).timestamp()
            if t[i]<=tick<=t[j]: rows.append((tick,obs['status']))
    cmds=[[vx,w,len(list(group))] for (vx,w),group in
          groupby([r for _,r in rows],key=lambda r:(r['vx_mmps'],r['w_mradps']))]
    return dict(start=when(t[i]),end=when(t[j]),first=i,last=j,scan_fit=motion,cmd_groups=cmds,
                max_status_gap_ms=round(float(np.diff([x for x,_ in rows]).max()*1000),3),
                left_right_counts=[int(rows[-1][1][k])-int(rows[0][1][k]) for k in ['left_count','right_count']])


def analyze():
    t,op,scans,idx,ref,maps,laser=inputs()
    ts=t[idx]
    behind=MIRROR[1]-MIRROR[0]
    w=np.clip((ref[:,:2]-MIRROR[0])@behind/(behind@behind),0,1)
    near=np.linalg.norm(ref[:,:2]-MIRROR[0]-w[:,None]*behind,axis=1)<=.75
    detail=dict(time_s=(ts-t[0]),slam_x=ref[:,0],slam_y=ref[:,1],slam_yaw=ref[:,2],near=near.astype(int))
    results={}
    tracks=dict(slam=ref,ekf=op[idx])
    original=overlap(ref,RAW)
    assert [i for i,r in original.items() if r['occupied']]==SEVEN.tolist()
    assert overlap(ref,REVIEW)==original
    for k in SEVEN:
        occ=original[k]['occupied']
        cells=[cell['cell'] for cell in occ]
        original[k]['already_occupied']=cells_at(maps,ts[k],cells)
        original[k]['stamp']=when(ts[k])
    for name in CASES:
        folder=HERE/name
        path,updates,check=align(t,op,folder)
        selected=path[idx]
        same=np.isin(idx,updates)
        grid=RAW if name.startswith('raw') else REVIEW
        overlap_info=overlap(selected,grid)
        occ=[i for i,r in overlap_info.items() if r['occupied']]
        unknown=[i for i,r in overlap_info.items() if r['unknown']]
        scan_hits=overlap(path,grid)
        groups=[]
        for touching,group in groupby(range(len(t)),key=lambda k:k in scan_hits and bool(scan_hits[k]['occupied'])):
            if not touching:
                continue
            ids=list(group)
            groups.append(dict(first=when(t[ids[0]]),last=when(t[ids[-1]]),n=len(ids)))
        tracks[name]=selected
        xy,angles=error(selected,ref)
        pk=int(xy.argmax())
        follow=np.flatnonzero((np.arange(len(ref))>pk) & (xy<5))
        recovery=None if not len(follow) else dict(index=int(follow[0]),seconds=round(float(ts[follow[0]]-ts[pk]),3))
        results[name]=dict(all_scan_overlaps=groups,first_below_5cm_after_peak=recovery,all=summary(selected,ref),same_update=summary(selected[same],ref[same]),
            near_mirror=summary(selected[near],ref[near]),front_seven=summary(selected[SEVEN],ref[SEVEN]),
            after_first_turn=summary(selected[48:],ref[48:]),tf_validation_max=check,amcl_updates=len(updates),
            peak_index=pk,peak_time=when(ts[pk]),over_10cm=np.flatnonzero(xy>=10).tolist(),
            last_xy_diff_cm=round(float(xy[-1]),3),last_yaw_diff_deg=round(float(angles[-1]),3),
            occupied=occ,unknown=unknown,on_original_seven=sorted(set(occ)&set(SEVEN.tolist())),
            footprint=overlap_info)
        for col,val in [('x',selected[:,0]),('y',selected[:,1]),('yaw',selected[:,2]),
                        ('cm',xy),('deg',angles),('direct',same.astype(int)),('hit',np.isin(np.arange(len(ref)),occ).astype(int))]:
            detail[name+'_'+col]=val
    focus=diagnose(ts,[scans[i] for i in idx],tracks,laser)
    csv_data=np.column_stack(list(detail.values()))
    np.savetxt(HERE/'samples.csv',csv_data,delimiter=',',fmt='%.8f',header=','.join(detail),comments='')
    result=dict(reference=len(ref),near_indices=np.flatnonzero(near).tolist(),cases=results,
                original_overlap=original,turn=focus,review_vs_raw=summary(tracks['review'],tracks['raw']))
    (HERE/'metrics.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print('Reference',len(ref),'near mirror',near.sum())
    for name,r in results.items():
        print(name,r['all']['xy_cm'],r['near_mirror']['xy_cm'],r['on_original_seven'],len(r['occupied']),len(r['unknown']))
    print(focus['cmd_groups'])


if __name__=='__main__':
    analyze()
