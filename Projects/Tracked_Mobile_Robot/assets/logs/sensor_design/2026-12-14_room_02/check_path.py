"""Test the oriented rectangular TMR footprint against the final grid at the recorded SLAM poses."""
import json
from pathlib import Path

import numpy as np
from PIL import Image
import yaml

root = Path(__file__).resolve().parent
run = root/"run02"
nav = yaml.safe_load((root.parents[3]/"05_ROS2_Integration/src/tmr_sim/config/nav2_params.yaml").read_text())
shapes = [json.loads(nav[k][k]["ros__parameters"]["footprint"]) for k in ("local_costmap","global_costmap")]
assert shapes[0]==shapes[1]
L,W = np.abs(shapes[0]).max(axis=0)
assert set(map(tuple,shapes[0])) == {(i*L,j*W) for i in (-1,1) for j in (-1,1)}
cfg=yaml.safe_load((run/"grid/room.yaml").read_text())
x0,y0,a=cfg["origin"]
assert a==0
step=cfg["resolution"]
d=step/2
pixels=np.asarray(Image.open(run/"grid"/cfg["image"]))[::-1]
yy,xx=np.indices(pixels.shape)
poses=np.loadtxt(run/"poses.csv",delimiter=",",skiprows=1)
outside=occupied=unknown=0
clear=np.inf
overlap=[]
for t,x,y,deg in poses:
    # The two grid and two robot axes are the separating axes of these rectangles.
    cos,sin=np.cos(np.deg2rad(deg)),np.sin(np.deg2rad(deg))
    dx=x0+step*(xx+.5)-x
    dy=y0+step*(yy+.5)-y
    u,v=cos*dx+sin*dy,-sin*dx+cos*dy
    half_x=abs(cos)*L+abs(sin)*W
    half_y=abs(sin)*L+abs(cos)*W
    half_d=d*(abs(cos)+abs(sin))
    hits=(abs(dx)<=half_x+d)&(abs(dy)<=half_y+d)&(abs(u)<=L+half_d)&(abs(v)<=W+half_d)
    if np.any(pixels[hits]==0):
        # Coordinates in the forward-up preview, sampled at grid cells' centres.
        cells=np.argwhere(hits & (pixels==0))
        overlap.append(dict(index=len(poses[poses[:,0]<t]), stamp=t, x_m=x, y_m=y, yaw_deg=deg,
                            cells_col_row=[(int(b),int(a)) for a,b in cells]))
    occupied+=int(np.any(pixels[hits]==0))
    unknown+=int(np.any(pixels[hits]==205))
    outside+=int(x-half_x<x0 or y-half_y<y0 or
                 x+half_x>x0+pixels.shape[1]*step or y+half_y>y0+pixels.shape[0]*step)
    clear=min(clear,np.min(np.hypot(dx[pixels==0],dy[pixels==0])))
print(json.dumps(dict(poses=len(poses),footprint_m=shapes[0],touching_occupied=occupied,
                      overlaps=overlap,touching_unknown=unknown,outside_grid=outside,
                      min_centre_to_occupied_cell_centre_m=round(clear,4)),indent=2))
