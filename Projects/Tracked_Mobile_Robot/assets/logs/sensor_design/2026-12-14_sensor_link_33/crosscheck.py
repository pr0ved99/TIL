"""Keep connection diagnostics separate. Track load and surface are not labelled."""
from sources import WIFI, FILES, read_file, adjacent
from assess import split, assess, write_csv


def run():
    traces=[]
    for code,err in [('15pct_run01',0),('15pct_run02',0),('15pct_ws50_run01',0),
                     ('ws50_cmd80_run01',5),('ws50_reason_run01',5),('psnone_run01',5)]:
        path=WIFI/('2026-10-18_unexpected_stop_'+code)/'esp_console.txt'
        # In three logs the error counter is nonzero and constant throughout.
        rows=[r for _,r in read_file(path,previous_err=err)]
        assert all(adjacent(a,b) for a,b in zip(rows,rows[1:]))
        assert all(set(map(abs,r.pwm)) in ({0},{150}) for r in rows)
        name=path.parent.name
        FILES[name]=('unlabelled',path)
        try:
            for idx,(prefix,block) in enumerate(split(rows),1):
                for side in (0,1):
                    traces.append(dict(err=err,**assess(name,idx,prefix,block,side)))
        finally:
            del FILES[name]
    write_csv('supplement.csv',traces)
    return traces


if __name__=='__main__':
    from collections import Counter
    print(Counter((r['entry'],r['steady']) for r in run() if r['kind']=='spin' and r['side']=='R'))
