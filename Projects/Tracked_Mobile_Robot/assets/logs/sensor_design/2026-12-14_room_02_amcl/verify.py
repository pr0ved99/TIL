"""Check the evidence and screen coordinates independently of the replay launcher."""
from base64 import b64decode
from io import BytesIO
from PIL import Image
import yaml
import numpy as np

from score import CASES, SEVEN, HERE, json
from source import RUN, LAYERS, REVIEW, STEP, ORIGIN
from view import screen, grid


def check():
    assert __debug__
    data=json.loads((HERE/'metrics.json').read_text())
    table=np.genfromtxt(HERE/'samples.csv',delimiter=',',names=True)
    ref=np.loadtxt(RUN/'poses.csv',delimiter=',',skiprows=1)
    assert len(ref)==len(table)==data['reference']==389
    assert np.allclose(ref[:,1:3],np.c_[table['slam_x'],table['slam_y']],rtol=0,atol=6e-6)
    assert np.array_equal(SEVEN,np.array(list(data['original_overlap']),dtype=int))
    assert all(v==100 for r in data['original_overlap'].values() for v in r['already_occupied'])
    for name in CASES:
        cfg=yaml.safe_load((HERE/name/'amcl.yaml').read_text())['amcl']['ros__parameters']
        assert cfg['alpha4']==(.8 if name.startswith('alpha4') else .2)
        assert cfg['initial_pose']['x']==(.18 if name.endswith('offset') else 0)
        meta=json.loads((HERE/name/'playback.json').read_text())
        assert meta['input_scans']==meta['tf_count']==3344 and meta['pose_count']==531
        assert meta['map_sha256']==LAYERS['raw_sha256' if name.startswith('raw') else 'grid_sha256']
        assert not any('cmd_vel' in topic or topic=='/pose' for topic in meta['topics'])
        r=data['cases'][name]
        assert r['tf_validation_max']<1e-4 and r['same_update']['n']==172
        assert r['occupied']==list(map(int,np.flatnonzero(table[name+'_hit'])))
        pos=np.hypot(ref[:,1]-table[name+'_x'],ref[:,2]-table[name+'_y'])*100
        assert np.max(np.abs(pos-table[name+'_cm']))<.001
    for name in ('review','raw'):
        for file in ('amcl.csv','map_odom.csv'):
            assert (HERE/name/file).read_bytes()==(HERE/(name+'_repeat')/file).read_bytes()
    print('Seven local Nav2 runs. Complete transforms and matching direct samples. Identical 3x and 5x CSVs.')
    # The display and footprint must agree even if a row order or axis sign was changed.
    y,x=np.indices(REVIEW.shape)
    xy=ORIGIN+STEP*(np.column_stack([x.ravel(),y.ravel()])+.5)
    uv=np.array(screen(xy))
    rendered=np.array(Image.open(BytesIO(b64decode(grid().split(',')[1]))))
    sampled=rendered[(uv[:,1]//6).astype(int),(uv[:,0]//6).astype(int)]
    for level,rgb in [(0,[35,57,76]),(205,[217,228,236]),(254,[255,255,255])]:
        assert np.all(sampled[REVIEW.ravel()==level]==rgb)
    print('All 13340 displayed cell centres agree with the review grid.')
    f=data['turn']['scan_fit']
    assert abs(f['icp']['distance_cm']-f['icp_reverse']['distance_cm'])<.1
    assert abs(f['icp']['yaw_deg']+f['icp_reverse']['yaw_deg'])<.2
    assert data['turn']['cmd_groups']==[[0,500,55]]
    print('55 yaw-only requests. Bidirectional point registration consistency checked.')


if __name__=='__main__':
    check()
