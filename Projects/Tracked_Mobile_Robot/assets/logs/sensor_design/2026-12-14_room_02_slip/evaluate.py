"""Recalculate the slip comparison. SLAM is a reference, never a correction input."""
import sys
import json
from pathlib import Path
import numpy as np
import yaml

HERE=Path(__file__).resolve().parent
AC=HERE.parent/'2026-12-14_room_02_amcl'
sys.path.insert(0,str(AC))
from source import inputs,align,REVIEW,SEVEN
from score import summary,overlap,error

CASES={"review":AC/"review","half":HERE/"half","full":HERE/"full","sustained":HERE/"sustained"}


def score():
    t,odom,_,idx,reference,_,_=inputs()
    assert idx[312]==2276 and idx[320]==2309
    near=json.loads((AC/'metrics.json').read_text())['near_indices']
    out={}
    table={"time_s":t[idx]-t[0],"scan":idx}
    for j,f in enumerate(['x','y','yaw']):
        table['slam_'+f]=reference[:,j]
    for key,folder in CASES.items():
        rec=json.loads((folder/'playback.json').read_text())
        assert rec['map_sha256']==json.loads((AC/'review/playback.json').read_text())['map_sha256']
        assert rec['input_scans']==rec['tf_count']==len(t) and not any('cmd_vel' in v for v in rec['topics'])
        assert yaml.safe_load((folder/'amcl.yaml').read_text())==yaml.safe_load((AC/'review/amcl.yaml').read_text())
        op=odom.copy()
        hits=[]
        if key!='review':
            d=np.loadtxt(folder/'delta.csv',delimiter=',',skiprows=1)
            assert np.array_equal(t,d[:,0])
            hits=np.flatnonzero(np.linalg.norm(d[:,1:3],axis=1))
            assert np.max(np.linalg.norm(d[:,1:3],axis=1))<=.02
            assert not d[:hits[0]+1,3:].any()
            op[:,:2]+=d[:,3:]
        path,updates,err=align(t,op,folder)
        section=path[idx]
        e,yaw=error(section,reference)
        direct=np.isin(idx,updates)
        grid_hits=overlap(path,REVIEW)
        occ={k for k,r in grid_hits.items() if r['occupied']}
        bad=[j for j,k in enumerate(idx) if k in occ]
        def move(p):
            return round(float(np.linalg.norm(p[320,:2]-p[312,:2])*100),4)
        out[key]=dict(corrections=len(hits),all=summary(section,reference),
                      turn=summary(section[312:322],reference[312:322]),
                      outside=summary(np.delete(section,np.s_[312:322],0),np.delete(reference,np.s_[312:322],0)),
                      near_mirror=summary(section[near],reference[near]),
                      position_321_cm=round(float(e[321]),4),max_index=int(e.argmax()),
                      movement_odom_cm=move(op[idx]),movement_amcl_cm=move(section),
                      movement_slam_cm=move(reference),overlap=bad,overlap_all_scans=len(occ),
                      original_seven=sorted(set(SEVEN.tolist())&set(bad)),
                      unknown_all_scans=sum(bool(v['unknown']) for v in grid_hits.values()),
                      updates=len(updates),max_transform_difference=err)
        for j,f in enumerate(['x','y','yaw']):
            table[key+'_'+f]=section[:,j]
        table[key+'_cm']=e
        table[key+'_deg']=yaw
        table[key+'_hit']=np.isin(np.arange(len(idx)),bad).astype(int)
        table[key+'_direct']=direct.astype(int)
    common=np.logical_and.reduce([table[v+'_direct'] for v in CASES])
    for key in CASES:
        out[key]['direct_common']=dict(n=int(common.sum()),
            cm=np.percentile(table[key+'_cm'][common],[50,95,100]).round(4).tolist())
    for case in ('full','sustained'):
        for f in ('map_odom.csv','amcl.csv','delta.csv'):
            assert (HERE/case/f).read_bytes()==(HERE/(case+'_repeat')/f).read_bytes(),(case,f)
    np.savetxt(HERE/'samples.csv',np.column_stack(list(table.values())),delimiter=',',fmt='%.8f',
               header=','.join(table),comments='')
    (HERE/'metrics.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
    for k,v in out.items():
        print(k,v['all']['xy_cm'],v['turn']['xy_cm']['max'],v['near_mirror']['xy_cm']['median'],
              v['overlap'],v['overlap_all_scans'],v['direct_common'])


if __name__=='__main__':
    score()
