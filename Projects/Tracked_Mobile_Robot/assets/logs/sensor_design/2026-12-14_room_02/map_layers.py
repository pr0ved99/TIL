"""ROOM-02 only. Rebuild the PC map from the untouched SLAM grid and the two user markings."""
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import numpy as np
from PIL import Image
import yaml
from scipy.ndimage import label

HERE = Path(__file__).resolve().parent
SRC = HERE/'run02/grid'
META = yaml.safe_load((SRC/'room.yaml').read_text())
RAW = np.asarray(Image.open(SRC/META['image']))
H, W = RAW.shape
CELL = META['resolution']
X, Y, yaw = META['origin']
MARKS = json.loads((HERE/'run02/marks.json').read_text())
PREVIEW_SCALE = 6
ROOM = HERE/'review/room.yaml'


def grid_hash(pixels):
    values = np.where(pixels == 0, 100, np.where(pixels == 254, 0, -1)).astype('i1')
    return hashlib.sha256(values[::-1].tobytes()).hexdigest()


def world(u, v):
    # Preview is the PGM turned 90 degrees CCW. Coordinates start at its upper left edge.
    return [round(X+(W-v/PREVIEW_SCALE)*CELL, 5), round(Y+(H-u/PREVIEW_SCALE)*CELL, 5)]


def corrected():
    if grid_hash(RAW) != 'c6daec58406ce9acede4f51788d6855264b5f5e4fc117bd2047b8fcb58899e57':
        raise ValueError('Annotations refer to a different source grid')
    assert (H, W, CELL, yaw) == (116, 115, .05, 0.)
    assert MARKS == [[[502,309],[575,309]], [[574,311],[574,421]]]
    source = np.rot90(RAW)
    view = source.copy()
    (a,b),(c,d) = np.array(MARKS)//PREVIEW_SCALE
    # Both picked lines meet in the same cell. Extend each end one cell to meet the wall.
    assert tuple(b)==tuple(c)
    m, n = b[1], c[0]
    view[m, a[0]-1:b[0]+2] = 0
    view[c[1]-1:d[1]+2, n] = 0
    structure = np.ones((3,3), dtype=int)
    before,_ = label(source==254, structure)
    after,_ = label(view==254, structure)
    start = (int(W+X/CELL), int(H+Y/CELL))
    behind = (m-2, n-3)
    assert before[start] == before[behind] != 0
    assert after[behind] != 0 and after[behind] != after[start]
    disconnected = after==after[behind]
    # This local crop also removes spurious endpoints. Preserve the left wall, including
    # its ragged outer edge. Never turn an occupied or unknown cell into free space.
    v,u = np.indices(view.shape)
    mirror = (v<m) & ((v<m-4) | (u>=a[0]-4) | disconnected)
    barrier = (u>n) & (v<=d[1]+1)
    hidden = mirror | barrier
    assert not np.any(hidden & (after==after[start]))
    view[hidden] = 205
    view[m, a[0]-1:n+1] = 0
    view[m:d[1]+2, n] = 0
    assert not np.any((source!=254) & (view==254))
    assert np.all(view[disconnected]==205)
    assert np.all(view[m,a[0]:n+1]==0) and np.all(view[m:d[1]+1,n]==0)
    return np.rot90(view,-1), int(disconnected.sum())


if __name__ == '__main__':
    grid, separated = corrected()
    ROOM.parent.mkdir(exist_ok=True)
    Image.fromarray(grid).save(ROOM.parent/'room.pgm')
    ROOM.write_text('# ROOM-02 offline review only. The drop edge is not surveyed.\n' +
                    yaml.safe_dump(dict(META,image='room.pgm'),sort_keys=False))
    summary = dict(preview_px=[H*6,W*6], preview_forward='up', origin=META['origin'],
                   resolution_m=CELL, grid_sha256=grid_hash(grid), raw_sha256=grid_hash(RAW),
                   marks_m={name:[world(*p) for p in line] for name,line in zip(['mirror','barrier'],MARKS)},
                   mirror_separated=separated, changed=int((grid!=RAW).sum()),
                   counts={name:int((grid==value).sum()) for name,value in
                           [('occupied',0),('unknown',205),('free',254)]},
                   changes={f'{a}_to_{b}':int(((RAW==a)&(grid==b)).sum())
                            for a in (0,205,254) for b in (0,205,254) if a!=b})
    (HERE/'layers.json').write_text(json.dumps(summary,indent=2)+'\n')
    for folder,name in ((SRC,'raw'),(ROOM.parent,'review')):
        with ZipFile(HERE/f'room02_{name}.zip','w',compression=ZIP_DEFLATED) as z:
            for file in [folder/'room.yaml',folder/yaml.safe_load((folder/'room.yaml').read_text())['image']]:
                z.write(file,file.name)
    print(json.dumps(summary,indent=2))
