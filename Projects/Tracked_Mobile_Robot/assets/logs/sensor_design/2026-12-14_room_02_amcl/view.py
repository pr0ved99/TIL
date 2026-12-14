"""Render the two-dimensional comparison using only recorded arrays and the PC review grid."""
from io import BytesIO
from base64 import b64encode
from PIL import Image
from source import HERE, REVIEW, SEVEN, MIRROR, BARRIER, HALF, ORIGIN, STEP, json, np

def screen(points):
    # The ROOM-02 picker used 6 px per cell in a forward-up, 90° CCW view.
    return ((np.array(REVIEW.shape[::-1])-(np.array(points)-ORIGIN)/STEP)*6)[...,::-1].round(3).tolist()

def grid():
    a=np.zeros((*REVIEW.shape,3),dtype=np.uint8)
    for level,color in [(0,[35,57,76]),(205,[217,228,236]),(254,[255,255,255])]:
        a[REVIEW==level]=color
    file=BytesIO()
    Image.fromarray(np.rot90(a[::-1])).save(file,format='PNG')
    return 'data:image/png;base64,'+b64encode(file.getvalue()).decode()

def build():
    table=np.genfromtxt(HERE/'samples.csv',names=True,delimiter=',')
    metrics=json.loads((HERE/'metrics.json').read_text())
    tracks={}
    for key in ('slam','raw','review','alpha4','offset'):
        xy=screen(np.column_stack((table[key+'_x'],table[key+'_y'])))
        tracks[key]=[pt+[round(-np.degrees(y),2)] for pt,y in zip(xy,table[key+'_yaw'])]
    stats={k:dict(cm=table[k+'_cm'].round(3).tolist(),deg=table[k+'_deg'].round(3).tolist(),
                  direct=table[k+'_direct'].astype(int).tolist(),hit=table[k+'_hit'].astype(int).tolist())
           for k in tracks if k!='slam'}
    data=dict(grid=grid(),t=table['time_s'].round(3).tolist(),tracks=tracks,stats=stats,seven=SEVEN.tolist(),
              marks=screen([MIRROR,BARRIER]),body=(HALF*6/STEP).round(3).tolist(),
              mirror=metrics['near_indices'],peak=metrics['cases']['review']['peak_index'])
    (HERE/'compare.html').write_text((HERE/'compare.template.html').read_text().replace('__DATA__',json.dumps(data,separators=(',',':'))))

if __name__=='__main__':
    build()
