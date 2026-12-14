"""Explain the last 16 real scans at their actual TF and two counterfactual initial poses."""
import json
import numpy as np
from verify import (HERE, RUN, read_bag, pose, tf_row, mount, points, scores, compose,
                    rotation, as_pose, image, origin, cell, yaml)
from seed import error


def main():
    metrics = json.loads((HERE/'metrics.json').read_text())
    msg, static = read_bag()
    odom = np.array([pose(m) for m in msg['/odom']])
    tf = np.array([tf_row(t) for t in msg['map','odom']])
    cfg = yaml.safe_load((HERE/'localization.yaml').read_text())
    tf[:,0] -= cfg['amcl']['ros__parameters']['transform_tolerance']
    path = compose(odom,tf)
    clouds = [points(m,*mount(static)) for m in msg['/c1_map/scan'][-16:]]
    second = np.array(metrics['first_candidates'][1]['pose'])
    second[2] = np.deg2rad(second[2])
    views = []
    for start in (path[0],np.zeros(3),second):
        # Keep the measured motion relative to the first live pose unchanged.
        angle = start[2]-path[0,2]
        tail = path[-16:].copy()
        tail[:,:2] = (tail[:,:2]-path[0,:2]) @ rotation(angle).T + start[:2]
        tail[:,2] += angle
        xy = np.vstack([c @ rotation(p[2]).T+p[:2] for c,p in zip(clouds, tail)])
        stats = scores(xy,np.zeros(3))
        hit = error(xy,np.zeros(3))<=.1
        dots = np.unique(np.column_stack([np.rint(xy*100),hit]).astype(int),axis=0)
        views.append(dict(final=as_pose(tail[-1]),dots=dots.tolist(),**stats))
    assert all(views[0][k]==v for k,v in metrics['final_16'].items())
    assert len({v['points'] for v in views})==1
    data = dict(origin=origin.tolist(),cell=cell,rows=image.tolist(),views=views)
    template = (HERE/'overlay.template.html').read_text()
    html = template.replace('/* DATA */null',json.dumps(data,separators=(',',':')))
    (HERE/'overlay.html').write_text(html)
    for v in views:
        print(v['final'],v['within_10cm_pct'],v['median_cm'])


if __name__ == '__main__':
    main()
