"""Re-read local MOVs offline. Requires a raw.sha256 file in the source folder."""
import argparse
import csv
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / '04_PC_Serial_Control/tools'))
sys.path.insert(0, str(HERE.parents[1] / '2026-12-21_sensor_link_143'))
from timing import inspect
from trk183_video import cv, track, require


def extract(directory, folder):
    rows, clocks = [], {}
    for spec in json.loads((directory/'clips.json').read_text()):
        name = spec['file']
        clock = clocks[name] = inspect(folder, name)
        require(spec['sha256'] == clock['sha256'], 'clip identity')
        step, = clock['presentation_gap_ticks']
        require(step > 0 and clock['presentation_gap_ticks'][step] == clock['frames']-1
                and spec['last'] < clock['frames'], 'incomplete clock')
        rows.extend(track(folder/'raw'/name, spec))
    with (directory/'signals.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['file','frame','red_a','red_b','power','inliers','ax','ay','bx','by','px','py'])
        writer.writerows(rows)
    (directory/'timing.json').write_text(json.dumps(clocks, indent=2)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, default=HERE, help='directory with clips.json')
    parser.add_argument('--source', type=Path, default=HERE.parent/'pivot_video',
                        help='directory with raw/ and raw.sha256')
    args = parser.parse_args()
    cv.setNumThreads(3)
    extract(args.directory, args.source)
