"""Build the offline comparison view. Display bins do not enter any metric."""
import json
import numpy as np
from inputs import HERE, clip, load_map, rotation
from seed import error
from score import compose

image, origin, cell, digest = load_map()
metrics = json.loads((HERE/"metrics.json").read_text())
views = {}
for case in ("forward", "turn", "hand", "placed"):
    times,points,odometry,_=clip(case)
    for key,v in metrics.items():
        if key.split("_")[0]!=case:
            continue
        tf=np.loadtxt(HERE/key/"map_odom.csv",delimiter=',',skiprows=1,ndmin=2)
        pose=compose(odometry,tf)[-1]
        cloud=np.vstack(points[len(tf):])
        match=error(cloud,pose)<=.1
        assert round(float(match.mean()*100),2)==v["held_out"]["within_10cm_pct"]
        xy=cloud@rotation(pose[2]).T+pose[:2]
        dots=np.unique(np.column_stack([np.rint(xy*100),match]).astype(int),axis=0)
        views[key]=dict(dots=dots.tolist(),final=v["final_pose"],start=v["initial_pose"],
                        agree=v["held_out"]["within_10cm_pct"],median=v["held_out"]["median_cm"],
                        n=len(cloud),scans=v["scans"],held=v["withheld_scans"])
data=dict(origin=origin.tolist(),cell=cell,rows=image.tolist(),views=views)
template=(HERE/"comparison.template.html").read_text()
(HERE/"comparison.html").write_text(template.replace("/* DATA */null",json.dumps(data,separators=(',',':'))))
