"""Offline comparison. Fit scans without any pose, wheel or gyro initial guess."""
from collections import Counter
import csv
import json

import numpy as np
from scipy.spatial import cKDTree
from records import HERE, RUNS, MM, SPACING_MM, mapped, read, fit, rot

MODES = {(0,0): "quiet", (100,0): "W", (-100,0): "S", (0,500): "A", (0,-500): "D",
         (100,250): "WA", (100,-250): "WD"}
ANGLES = np.deg2rad(np.arange(-36, 37, 2))
ROT = np.stack([rot(a).T for a in ANGLES])

def register(a, b):
    # Coarse yaw from the nearer 65% of correspondences, then point-to-line ICP.
    if min(len(a),len(b)) < 100:
        return
    sample = b[::max(1,len(b)//120)]
    distances = cKDTree(a).query(sample @ ROT)[0]
    k = int(len(sample)*.65)
    idx = np.argmin(np.partition(distances,k,axis=1)[:,:k].mean(axis=1))
    result = fit(a, b @ ROT[idx], np.zeros(2))
    if result is not None:
        xy, da, _, err, share = result
        return xy, ANGLES[idx]+da, err, share

def align(a,b):
    f, r = register(a,b), register(b,a)
    if f is None or r is None:
        return None, 'fit'
    if max(f[2],r[2])>.022 or min(f[3],r[3])<.60:
        return None, 'residual'
    if np.linalg.norm(f[0]+rot(f[1])@r[0])>.012 or abs(f[1]+r[1])>np.deg2rad(.8):
        return None, 'inverse'
    yaw = (f[1]-r[1])*.5
    if abs(yaw)>np.deg2rad(35):
        return None, 'rotation'
    return ((f[0]-rot(yaw)@r[0])*.5, yaw, max(f[2],r[2]), min(f[3],r[3])), 'ok'

def twist(xy, yaw, dt):
    # Log of a planar rigid transform, in the vehicle frame. Constant-twist equivalent.
    return rot(-yaw/2) @ xy * 1000/(dt*np.sinc(yaw/(2*np.pi)))

def bounds(t, start, end, max_gap):
    i, j = t.searchsorted(start,side='right')-1, t.searchsorted(end)
    return i>=0 and j<len(t) and i<j and np.max(np.diff(t[i:j+1]))<=max_gap

def sensors(enc, gyro, start, end):
    # Counts are signed at the vehicle. Use their own sample times, independent of CPS.
    times = enc[:,0]
    if not bounds(times,start,end,.14) or not bounds(gyro[:,0],start,end,.14):
        return
    dt = end-start
    l,r = [np.diff(np.interp([start,end],times,col))[0]*MM/dt for col in enc[:,5:7].T]
    t = gyro[:,0]
    x = np.r_[start,t[(t>start)&(t<end)],end]
    wz = np.trapz(np.interp(x,t,gyro[:,1]), x)/dt
    return dict(left=l, right=r, enc_v=(l+r)/2, enc_w=(r-l)/SPACING_MM, gyro_w=wz)

def measure(enc, gyro, times, clouds, i, j):
    t0,t1 = times[[i,j]]
    s = sensors(enc,gyro,t0,t1)
    if s is None:
        return {}, 'bracket'
    if np.diff(times[i:j+1]).max()>.16:
        return s, 'scan_gap'
    result, why = align(clouds[i],clouds[j])
    if result is None:
        return s, why
    xy, yaw, residual, share = result
    v, lateral = twist(xy,yaw,t1-t0)
    return dict(**s, lidar_v=v, lidar_y=lateral, lidar_w=yaw/(t1-t0),
                dx_mm=xy[0]*1000,dy_mm=xy[1]*1000, residual_mm=residual*1000, inliers=share), why

def windows(name, enc, gyro, times, clouds):
    # One constant request and PWM, sampled roughly every 100 ms. Skip startup.
    cuts = np.flatnonzero((np.diff(enc[:,1:5],axis=0)!=0).any(axis=1)) + 1
    cuts = np.r_[0,cuts,len(enc)]
    blocks, rows = [], []
    for block,(i,j) in enumerate(zip(cuts,cuts[1:])):
        v,w,p,q = map(int,enc[i,1:5])
        mode = MODES[v,w]
        assert (p,q)==mapped(v,w)
        assert np.all(np.diff(enc[i:j,10])<=110)
        tel = enc[i,0]+(enc[i,10]-enc[i,9])/1000
        end = enc[j-1,0]
        a = times.searchsorted(tel+.40)
        meta = dict(run=name,block=block,mode=mode,request_v=v,request_w_mrad=w,pwm_l=p,pwm_r=q)
        summary = dict(**meta,tel_start=tel,end=end,samples=int(j-i),attempted=0,accepted=0)
        blocks.append(summary)
        while a<len(times) and times[a]+.42<=end:
            # Nearest scan to 0.5 s, clipping only at the last unchanged encoder sample.
            b = min(times.searchsorted(times[a]+.50),times.searchsorted(end,side='right')-1)
            if b>a+1 and abs(times[b-1]-times[a]-.50)<abs(times[b]-times[a]-.50):
                b -= 1
            if b<=a:
                break
            dt = times[b]-times[a]
            if not .40<=dt<=.60:
                a += 1
                continue
            if mode=='quiet':
                # A zero command can include handling by hand. Limit quiet controls to
                # stable counts/rates and one window per stop. No scan outcome filter.
                sel = enc[(enc[:,0]>=times[a]) & (enc[:,0]<=times[b])]
                g = gyro[(gyro[:,0]>=times[a]) & (gyro[:,0]<=times[b])]
                if (not len(sel) or not len(g) or np.ptp(sel[:,5:7],axis=0).max()>0
                        or np.max(abs(g[:,1]))>.035):
                    a = b
                    continue
            s,why = measure(enc,gyro,times,clouds,a,b)
            rows.append(dict(**meta,start_s=times[a],dt=dt,scan_i=int(a),scan_j=int(b),why=why,**s))
            summary['attempted']+=1
            summary['accepted']+=int(why=='ok')
            if mode=='quiet':
                break
            a=b
    return blocks, rows

def incident(enc, gyro, times, clouds):
    # These two timestamps are the preselected ROOM-02 inspection endpoints.
    poses = np.loadtxt(RUNS['ROOM-02']/'poses.csv',skiprows=1,delimiter=',')
    start,end = poses[[312,320],0]
    i,j = [int(np.argmin(abs(times-t))) for t in (start,end)]
    assert max(abs(times[i]-start),abs(times[j]-end))<.00001
    selected = enc[(enc[:,0]>=start)&(enc[:,0]<=end)]
    assert (selected[:,1:5]==[0,500,-200,200]).all()
    whole = sensors(enc,gyro,times[i],times[j])
    dt = times[j]-times[i]
    parts = []
    xy,angle = np.zeros(2),0.
    edges = np.rint(np.linspace(i,j,8)).astype(int)
    for a,b in zip(edges,edges[1:]):
        s,why = measure(enc,gyro,times,clouds,a,b)
        assert why=='ok', (a,b,why)
        elapsed = times[b]-times[a]
        xy += rot(angle) @ [s['dx_mm'],s['dy_mm']]
        angle += s['lidar_w']*elapsed
        parts.append(dict(t=times[a]-times[i],dt=elapsed,scan_i=int(a),scan_j=int(b),**s))
    shifted = []
    for offset in (-.05, .05):
        env = sensors(enc,gyro,times[i]+offset,times[j]+offset)
        shifted.append(dict(shift_ms=int(offset*1000),enc_center_mm=env['enc_v']*dt,
                            gyro_deg=np.rad2deg(env['gyro_w']*dt)))
    return dict(**whole,dt=dt,selected=len(selected),shift_check=shifted,enc_center_mm=whole['enc_v']*dt,
                enc_deg=np.rad2deg(whole['enc_w']*dt),gyro_deg=np.rad2deg(whole['gyro_w']*dt),
                lidar_delta_mm=list(xy),lidar_chord_mm=np.linalg.norm(xy),
                lidar_deg=np.rad2deg(angle),parts=parts)

def pwm_audit(name,e):
    # Examine every contiguous unchanged output, even those too short for ICP.
    # Record the longest flat count sequence separately for each powered track.
    audit = []
    indices = np.r_[0,1+np.flatnonzero((np.diff(e[:,1:5],axis=0)!=0).any(axis=1)),len(e)]
    for index,(i,j) in enumerate(zip(indices,indices[1:])):
        block=e[i:j]
        for side,label in enumerate(('L','R')):
            pwm=int(block[0,3+side])
            if not pwm:
                continue
            counts=block[:,5+side]
            cuts=np.r_[0,1+np.flatnonzero(np.diff(counts)),len(counts)]
            a,b=max(zip(cuts,cuts[1:]),key=lambda ab:block[ab[1]-1,9]-block[ab[0],9])
            flat_ms=int(block[b-1,9]-block[a,9])
            # A negative increment counts as a reversal only if it opposes this PWM.
            # Inspect after 400 ms, allowing for starts and residual motion.
            stable=block[block[:,9]>=block[0,9]+400]
            delta=np.diff(stable[:,5+side])
            audit.append(dict(run=name,block=index,mode=MODES[tuple(block[0,1:3])],
                              side=label,pwm=pwm,n=len(counts),flat_ms=flat_ms,
                              flat_start_ms=int(block[a,9]),flat_end_ms=int(block[b-1,9]),
                              flat_count=int(counts[a]),steps=len(delta),
                              opposite=int((delta*pwm<0).sum()),zero=int((delta==0).sum()),
                              cps_median_mm_s=np.median(stable[:,7+side])*MM if len(stable) else None))
    return audit

def stats(rows):
    accepted = [r for r in rows if r['why']=='ok']
    result = dict(n=len(accepted),rejected=dict(Counter(r['why'] for r in rows if r['why']!='ok')),
                  blocks=len(set((r['run'],r['block']) for r in accepted)))
    if accepted:
        for key in ['left','right','enc_v','lidar_v','lidar_y','enc_w','gyro_w','lidar_w']:
            result[key] = list(np.percentile([r[key] for r in accepted],[25,50,75]))
        for key,ref in [('enc_v','lidar_v'),('enc_w','gyro_w'),('lidar_w','gyro_w')]:
            result[key+'_median_abs_diff'] = np.median([abs(r[key]-r[ref]) for r in accepted])
    return result

def write_csv(path,rows):
    with path.open('w',newline='') as f:
        out = csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),
                             lineterminator='\n')
        out.writeheader()
        for row in rows:
            out.writerow({k:round(v,8) if isinstance(v,float) else v for k,v in row.items()})

def run(loader=read):
    rows,blocks,meta,audit,curves = [],[],{},[],[]
    result = dict(mm_per_count=MM,spacing_mm=SPACING_MM,runs=meta)
    for name in RUNS:
        e,g,t,c,meta[name]=loader(name)
        bs,rs=windows(name,e,g,t,c)
        audit.extend(pwm_audit(name,e))
        for mode,w,col in [('WA',250,5),('WD',-250,6)]:
            selected=e[(e[:,1]==100)&(e[:,2]==w)]
            if len(selected):
                assert np.all(np.diff(selected[:,9])<140) and np.all(selected[:,col-2]==50)
                for sample in selected:
                    curves.append(dict(run=name,mode=mode,ms=int(sample[9]-selected[0,9]),
                                       inner_count=int(sample[col]),inner_cps=int(sample[col+2]),
                                       delta_count=int(sample[col]-selected[0,col])))
        rows.extend(rs)
        blocks.extend(bs)
        if name=='ROOM-02':
            result['incident'] = incident(e,g,t,c)
        print(name, len(rs),Counter(r['why'] for r in rs))
    result['modes']={mode:stats([r for r in rows if r['mode']==mode]) for mode in MODES.values()}
    for name in RUNS:
        meta[name]['modes']={mode:stats([r for r in rows if r['mode']==mode and r['run']==name])
                             for mode in MODES.values()}
    write_csv(HERE/'curve_counts.csv',curves)
    write_csv(HERE/'pwm.csv',audit)
    write_csv(HERE/'windows.csv',rows)
    write_csv(HERE/'blocks.csv',blocks)
    (HERE/'metrics.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    return result

if __name__=='__main__':
    run()
