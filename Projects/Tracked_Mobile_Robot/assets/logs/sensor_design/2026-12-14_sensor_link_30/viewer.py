"""Build one local file. Strip all paths, identifiers and absolute clocks."""
from pathlib import Path
import json

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'2026-12-14_sensor_link_29/room_cancel'


def read(path):
    return json.loads(path.read_text())


def trial(folder,metrics):
    run=read(folder/'run.json')
    t=run['events']['cancel']
    def window(name):
        rows=read(folder/(name+'.json'))
        return [[round((r[0]-t)*1000),round(r[4 if name=='odom' else 1]*100,3),round(r[-1],7)]
                for r in rows if -.15<r[0]-t<.18]
    return dict(rows=[window(name) for name in ('raw_command','smooth' if metrics else 'command','command','odom')],
                start=round(t-run['events']['send'],3),metrics=metrics)


if __name__=='__main__':
    m=read(HERE/'metrics.json')
    data={'baseline':trial(OLD,None)}
    data.update({k:trial(HERE/k,v) for k,v in m.items() if k!='arrival'})
    page=(HERE/'viewer.html.in').read_text().replace('__DATA__',json.dumps(data,separators=(',',':'),allow_nan=False))
    (HERE/'compare.html').write_text(page)
