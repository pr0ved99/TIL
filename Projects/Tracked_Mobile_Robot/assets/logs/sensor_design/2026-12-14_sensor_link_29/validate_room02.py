"""Recheck the simulated ROOM-02 world, drive, feedback, plans, costmaps and stops."""
import sys
from pathlib import Path
import json
import numpy as np
import validate as checks
import audit28
import verify
import room02 as room

ROOM_RUNS=('room_arrive1','room_arrive2','room_arrive3','room_cancel')


def verify_all(folders):
    # The original strip existed only in the old room. Here every non-free cell,
    # including the new barrier and mirror, is checked on the continuous path.
    room.validate_world()
    checks.GRID=room.GRID
    checks.ORIGIN=room.ORIGIN
    checks.CELL=room.CELL
    checks.DIGEST=room.DIGEST
    checks.XY=np.array(room.CENTER['goal'][:2])
    checks.START=verify.START=room.START
    checks.LIMIT_Y=room.ORIGIN[1]
    checks.BLOCK_ROWS=0
    audit28.SOURCE_DIGEST=room.REF_HASH
    audit28.ORIGINAL=room.REF[::-1]
    audit28.ORIGIN=room.ORIGIN
    audit28.CELL=room.CELL
    radius=verify.validate_scene()[1]
    out={}
    for folder in folders:
        record=checks.audit(folder,radius)
        sim=checks.read(folder/'world.json')
        assert np.linalg.norm(np.array(sim[0][1:3])-room.START[:2])<.005
        plans=checks.read(folder/'plans.json')
        assert len(plans)>1
        route_gaps=[room.distance(plan['poses']) for plan in plans if len(plan['poses'])>=2]
        assert len(route_gaps)==len(plans) and min(route_gaps)>room.RADIUS
        record['min_planned_gap_cm']=round(100*(min(route_gaps)-room.RADIUS),3)
        out[folder.name]=record
    return out


if __name__=='__main__':
    assert __debug__
    folders=[Path(f) for f in sys.argv[1:]] or [room.HERE/n for n in ROOM_RUNS]
    print(json.dumps(verify_all(folders),indent=2))
