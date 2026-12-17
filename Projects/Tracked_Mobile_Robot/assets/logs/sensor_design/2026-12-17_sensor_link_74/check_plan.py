"""Verify starting PWM only, with the existing RAM transport and simulated encoders."""
import csv
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '03_Firmware/tests/speed_five_seconds'))
from check72 import Client, TAGS, build, decode, legacy, outputs, verify_motion


class Fixed90(Client):
    def message(self, t, x):
        return super().message(t, x).replace('lo=70,hi=70,', 'lo=90,hi=90,')


def plan(work, name, goal, mode, duty):
    client = (Fixed90 if duty == 90 else Client)(legacy.Case(name,goal),mode)
    lines = client.run(work)
    end = client.states[-1][1]
    writes = outputs(lines)
    assert writes[0][1:] == (duty,duty) and writes[-1][1:] == (0,0)
    assert end['phase'] == 'PASS' and end['index'] == 2 and end['fresh']
    assert all(end[k] == 0 for k in ('left','right','lc','rc'))
    obs, = [json.loads(r[9:]) for r in lines if r.startswith('OBSERVER ')]
    assert decode(obs['t62'])['counts_equal']
    start, finish = [int(r.split('t_ms=')[1]) for r in lines
                     if r.startswith('RX ') and 'DUTY_POINT,' in r]
    if name == 'fixed':
        assert len(writes) == 2 and finish-start == 1000 and 'ctl' not in end
        assert not any(',DRIVE,' in r for r in lines)
    else:
        verify_motion(client, lines)
    return [end.get('ctl','fixed'),end.get('goal',''),*writes[0][1:],finish-start,
            end.get('updates',0),end['phase']]


if __name__ == '__main__':
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        build(work)
        rows = [plan(work,'fixed',70,'P',pm) for pm in (70,90)]
        rows += [plan(work,'steady',goal,mode,70) for mode in TAGS for goal in (280,300,320)]
    with (HERE/'pc_plans.csv').open('w',newline='') as f:
        out = csv.writer(f,lineterminator='\n')
        out.writerow('mode,goal_cps,first_left_pm,first_right_pm,points_ms,updates,host_result'.split(','))
        out.writerows(rows)
    print(len(rows),'host cases passed')
