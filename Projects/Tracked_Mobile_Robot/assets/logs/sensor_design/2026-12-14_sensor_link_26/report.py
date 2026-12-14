"""Build the self-contained viewer from both verified runs; it never sends a ROS goal."""
import json
from scene import HERE, ORIGINAL, ORIGIN, CASES, W, H
from verify import audit, read


def build():
    data=read(HERE/'metrics.json')
    assert audit(HERE/'run01')==audit(HERE/'run02')==data
    data.update(grid=ORIGINAL.tolist(),origin=ORIGIN.tolist(),w=W,h=H)
    for name in CASES:
        result=read(HERE/'run01'/(name+'.json'))
        assert result==read(HERE/'run02'/(name+'.json'))
        data['cases'][name]['poses']=[p[:2] for p in result['poses']]
    template=(HERE/'routes.template.html').read_text()
    (HERE/'routes.html').write_text(template.replace('/*PLAN*/null',json.dumps(data,separators=(',',':'))))


if __name__=='__main__':
    build()
