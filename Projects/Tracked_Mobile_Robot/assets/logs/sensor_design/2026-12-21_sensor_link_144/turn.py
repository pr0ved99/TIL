"""Offline yaw comparison. Signed count deltas, positive for track forward."""
import argparse
import csv
import json
import math
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
MODEL = HERE.parents[1] / 'wifi_link/2026-10-20_track_geometry_14t_revision/geometry_model.json'
URDF = HERE.parents[3] / '05_ROS2_Integration/src/tmr_description/urdf/tmr.urdf.xacro'
MM_PER_COUNT = json.loads(MODEL.read_text())['arithmetic']['nominal_mm_per_count']
spacing, = [n.attrib['value'] for n in ET.parse(URDF).getroot()
            if n.get('name') == 'track_center_spacing']
SPACING_MM = 1000 * float(spacing)


def encoder_deg(left, right):
    return math.degrees((right - left) * MM_PER_COUNT / SPACING_MM)


def compare(left, right, start, stop):
    """Two known symmetric reference marks, measured in a fixed rectified plane.
    x right, y up, units mm. Caller checks a single turn of less than 180 degrees.
    """
    if not (left < 0 < right or right < 0 < left):
        raise ValueError('expected opposite signed count changes')

    def pose(points):
        fx, fy, rx, ry = points
        if not all(map(math.isfinite, points)) or (fx, fy) == (rx, ry):
            raise ValueError('two distinct finite points required')
        return ((fx+rx)/2, (fy+ry)/2, math.atan2(fy-ry, fx-rx), math.hypot(fx-rx, fy-ry))

    x0, y0, a0, span0 = pose(start)
    x1, y1, a1, span1 = pose(stop)
    video = math.remainder(math.degrees(a1-a0), 360)
    if abs(video) == 180:
        raise ValueError('ambiguous endpoint angle')
    wheel = encoder_deg(left, right)
    return dict(encoder_deg=wheel, video_deg=video, encoder_minus_video_deg=wheel-video,
                midpoint_shift_mm=math.hypot(x1-x0, y1-y0), mark_span_mm=[span0, span1])


def historical():
    a = json.loads((HERE.parent/'2026-12-14_sensor_link_18/turn.json').read_text())['turn']
    b = json.loads((HERE.parent/'2026-12-14_sensor_link_25/metrics.json').read_text())
    period, = [p for p in b['status']['periods'] if p['left_delta'] < 0 < p['right_delta']]
    turn = b['motion']['turn']
    if round(encoder_deg(*a['delta_counts']), 3) != a['wheel_geometry_deg']:
        raise ValueError('geometry differs from run 18')
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['run', 'left_ct', 'right_ct', 'encoder_deg', 'ekf_deg', 'lidar_deg',
                     'encoder_minus_lidar_deg', 'ekf_minus_lidar_deg', 'external_video_deg'])
    for run, left, right, ekf, lidar in [
        (18, *a['delta_counts'], a['ekf_deg'], a['scan_alignment']['yaw_deg']),
        (25, period['left_delta'], period['right_delta'], turn['ekf']['turn_deg'],
         turn['lidar']['yaw_deg'])
    ]:
        wheel = encoder_deg(left, right)
        writer.writerow([run, left, right, round(wheel, 3), ekf, lidar, round(wheel-lidar, 3),
                         round(ekf-lidar, 3), None])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--counts', nargs=2, type=int, metavar=('LEFT', 'RIGHT'))
    for name in ['--start', '--stop']:
        parser.add_argument(name, nargs=4, type=float, metavar=('FX', 'FY', 'RX', 'RY'))
    args = parser.parse_args()
    if all(value is None for value in vars(args).values()):
        historical()
    elif any(value is None for value in vars(args).values()):
        parser.error('supply both counts and both marker pairs')
    else:
        print(json.dumps(compare(*args.counts, args.start, args.stop), allow_nan=False, indent=2))
