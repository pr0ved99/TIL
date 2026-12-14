"""Build a standalone viewer from the grid arrays, user lines, recorded poses, and planning evidence."""
from base64 import b64encode
from io import BytesIO
import json
import numpy as np
from PIL import Image
from map_layers import HERE, ROOM, RAW, MARKS, X, Y, H, W, CELL, corrected

def tiles(grid):
    rgb = np.zeros((*grid.shape,3),dtype=np.uint8)
    for intensity, color in [(0,(30,52,69)),(205,(220,229,235)),(254,(255,255,254))]:
        rgb[grid==intensity] = color
    out=BytesIO()
    Image.fromarray(np.rot90(rgb)).save(out,format='PNG')
    return 'data:image/png;base64,'+b64encode(out.getvalue()).decode()

def screen(x,y):
    return [round((H-(y-Y)/CELL)*6,2),round((W-(x-X)/CELL)*6,2)]

review = np.asarray(Image.open(ROOM.parent/'room.pgm'))
assert np.array_equal(review,corrected()[0])
poses=np.loadtxt(HERE/'run02/poses.csv',skiprows=1,delimiter=',')
track = [screen(*p[1:3]) for p in poses]
hits=json.loads((HERE/'run02/path_check.json').read_text())['overlaps']
plans={key:json.loads((HERE/'plan'/f'{key}.json').read_text()) for key in
       ['center','mirror','barrier','beyond_mirror','beyond_barrier']}
data=dict(raw=tiles(RAW),review=tiles(review),lines=MARKS,track=track,
          overlap=[track[o['index']] for o in hits],
          path=[screen(*loc[:2]) for loc in plans['center']['poses']],
          goals=[screen(*p['goal'][:2]) for p in plans.values()])
(HERE/'map.html').write_text((HERE/'viewer.html.in').read_text().replace('__MAP__',json.dumps(data,separators=(',',':'))))
