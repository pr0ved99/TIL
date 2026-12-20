"""Reconstruct the 147 air pivot from the saved browser trace, without hardware."""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
from ground119 import directions, recover, require

file = HERE / 'ground119-air-A-400cps-5s-2100ct-3809526009-2-1.json'
trace = json.loads(file.read_text())
meta, updates = recover(trace)
require(meta['terminal'] == 'ABORTED' and meta['reason'] == 'ground_skew' and
        meta['sides'] == 2 and meta['motion'] == 'A' and meta['final_zero_confirmed'],
        'unexpected result')
require(len(updates) == 1 and list(updates[0]) == [355,355,-120,410,-100,78], 'PI report')
ls, rs = directions(meta['motion'])
t0 = meta['first_ms']
samples = {}
for _, t in trace['telemetry']:
    require(t['boot_id'] == meta['boot'] and t['encoder_valid'] and
            t['stm_connected'] and not t['stm_stale'], 'invalid telemetry')
    samples[t['tel_count']] = t
rows = list(samples.values())
before = [t for t in rows if t['encoder_t_ms'] < t0]
require(before and len({(t['left_count'],t['right_count']) for t in before}) == 1 and
        all(t['left_pwm'] == t['right_pwm'] == 0 for t in before), 'start unstable')
base = before[-1]
out = csv.writer(sys.stdout, lineterminator='\n')
out.writerow('tel_count,encoder_ms_from_start,stm_ms_from_start,pwm_L,pwm_R,cps_L,cps_R,delta_L,delta_R,travel_L,travel_R,right_lead'.split(','))
for t in rows[len(before)-1:]:
    delta_l = int(t['left_count']) - int(base['left_count'])
    delta_r = int(t['right_count']) - int(base['right_count'])
    left, right = ls*delta_l, rs*delta_r
    out.writerow([t['tel_count'],t['encoder_t_ms']-t0,t['stm_t_ms']-t0,
                  t['left_pwm'],t['right_pwm'],t['left_cps'],t['right_cps'],
                  delta_l,delta_r,left,right,right-left])
