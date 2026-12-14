"""Export selected live scans with the corresponding time-aligned map poses. No replay to ROS."""
import json
import numpy as np
from verify import (HERE, read_bag, pose, tf_row, mount, points, compose,
                    rotation, as_pose, image, origin, cell, yaml, stamp)
from seed import error


def build():
    metrics = json.loads((HERE/'metrics.json').read_text())
    msg, static = read_bag()
    odom = np.array([pose(m) for m in msg['/odom']])
    tf = np.array([tf_row(t) for t in msg['map','odom']])
    cfg = yaml.safe_load((HERE/'localization.yaml').read_text())
    tf[:,0] -= cfg['amcl']['ros__parameters']['transform_tolerance']
    path = compose(odom,tf)
    scans = msg['/c1_map/scan']
    geometry = mount(static)
    scenes = []
    for j,key in enumerate(('forward','turn')):
        motion = metrics['motion'][key]
        start = motion['before']['first']
        end = motion['after']['last']
        frames = []
        for seq in range(start,end+1):
            i = seq-1-metrics['initialization_scans']
            m,p = scans[seq-1],path[i]
            assert abs(stamp(m)-tf[i,0])<1e-6
            pts = points(m,*geometry)
            hit = error(pts,p)<=.1
            xy = pts @ rotation(p[2]).T + p[:2]
            dots = np.column_stack([np.rint(xy*100),hit]).astype(int)
            frames.append(dict(dots=dots.tolist(),final=as_pose(p),seq=seq,
                               t=round(stamp(m)-metrics['status']['periods'][j]['begin'],3),
                               match=round(float(np.mean(hit)*100),2)))
        scenes.append(dict(frames=frames,summary=motion))
    data = dict(origin=origin.tolist(),cell=cell,rows=image.tolist(),scenes=scenes)
    template=(HERE/'overlay.template.html').read_text()
    (HERE/'overlay.html').write_text(template.replace('/* DATA */null',json.dumps(data,separators=(',',':'))))


if __name__ == '__main__':
    build()
