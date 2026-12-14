"""Inputs for the offline SENSOR-LINK-26 Nav2 planner harness. Only ROOM-02 coordinates."""
import numpy as np
from PIL import Image
import yaml
from map_layers import HERE, META, CELL, ROOM, grid_hash, corrected

ROOT = HERE.parents[3]
CONFIG = HERE.parent/'2026-12-14_sensor_link_26/planner.yaml'
START = [0.,0.,0.]
spec = yaml.safe_load(ROOM.read_text())
assert spec==dict(META,image='room.pgm')
ORIGIN = np.array(spec['origin'][:2])
pixels = np.asarray(Image.open(ROOM.parent/spec['image']))
assert np.array_equal(pixels,corrected()[0])
DIGEST = grid_hash(pixels)
GRID = pixels[::-1]
H,W = GRID.shape
# Display (column,row) is transformed to map-server (i,j); case points are cell centres.
def case(col,row):
    return dict(cell=[W-1-row, H-1-col])
CASES = dict(center=case(48,76), mirror=case(88,51), beyond_mirror=case(77,37),
             barrier=case(95,61), beyond_barrier=case(105,62))
def goal(case):
    return [*(ORIGIN+(np.array(case['cell'])+.5)*CELL).tolist(),0.]
