"""Frozen inputs only: read the 19 grid, 25 final pose and TMR's model footprint."""
from pathlib import Path
import hashlib
import json
import math
import numpy as np
from PIL import Image
import yaml
from overlay import ROOM, ORIGINAL, EXPECTED, META as EXPECTED_META, BLOCK_ROWS

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
CAPTURE = HERE.parent/'2026-12-14_sensor_link_25'
MODEL = ROOT/'05_ROS2_Integration/src/tmr_sim/config/nav2_params.yaml'
CONFIG = HERE/'planner.yaml'
CASES = json.loads((HERE/'cases.json').read_text())
META = yaml.safe_load(ROOM.read_text())
ORIGIN = np.array(META['origin'][:2])
CELL = META['resolution']
GRID = np.asarray(Image.open(ROOM.parent/META['image']))[::-1].copy()
H, W = GRID.shape
if META != EXPECTED_META or not np.array_equal(GRID, EXPECTED):
    raise ValueError('Unexpected offline map or missing exclusion. Rebuild with overlay.py.')
LIMIT_Y = float(ORIGIN[1]+BLOCK_ROWS*CELL)
assert set(np.unique(GRID)) == {0,205,254}
assert META['origin'][2]==0 and CELL==.05 and META['negate']==0
OCC = np.where(GRID==0,100,np.where(GRID==254,0,-1)).astype('i1')
DIGEST = hashlib.sha256(OCC.tobytes()).hexdigest()
record = json.loads((CAPTURE/'metrics.json').read_text())
SOURCE_OCC = np.where(ORIGINAL==0,100,np.where(ORIGINAL==254,0,-1)).astype('i1')
SOURCE_DIGEST = hashlib.sha256(SOURCE_OCC.tobytes()).hexdigest()
assert record['map_sha256']==SOURCE_DIGEST and record['cells']==W*H and DIGEST!=SOURCE_DIGEST
START = record['end_pose']
model = yaml.safe_load(MODEL.read_text())['global_costmap']['global_costmap']['ros__parameters']
FOOTPRINT = np.asarray(json.loads(model['footprint']))
HALF = np.abs(FOOTPRINT).max(axis=0)
assert set(map(tuple,FOOTPRINT))=={(x,y) for x in (HALF[0],-HALF[0]) for y in (HALF[1],-HALF[1])}
BODY_RADIUS = math.hypot(*HALF)
RADIUS = yaml.safe_load(CONFIG.read_text())['global_costmap']['global_costmap']['ros__parameters']['robot_radius']
assert RADIUS >= BODY_RADIUS + CELL/math.sqrt(2)
def goal(case):
    return [*(ORIGIN+(np.array(case['cell'])+.5)*CELL).tolist(),case['yaw_deg']]
