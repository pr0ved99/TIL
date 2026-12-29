"""Re-measure camera pose at every frame around each optical falling edge."""
import csv
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / 'pivot_video'
sys.path.insert(0, str(SOURCE))
from video import CLIPS, cv, measure


if __name__ == '__main__':
    cv.setNumThreads(3)
    rows = []
    clocks = json.loads((HERE/"timing.json").read_text())
    for result in json.loads((HERE/'summary.json').read_text()):
        name = result['file']
        if hashlib.sha256((SOURCE/"raw"/name).read_bytes()).hexdigest() != clocks[name]["sha256"]:
            raise ValueError("unexpected MOV digest")
        edge = result['off_pair'][1]
        center = CLIPS[name][0]
        for row in measure(SOURCE/'raw'/name, center, [], range(edge-7, edge+10), []):
            if row['bg_inliers'] < 30 or row['body_inliers'] < 50:
                raise ValueError('insufficient pose support')
            rows.append({k: row[k] for k in ('clip', 'frame', 'yaw_deg', 'bg_inliers', 'body_inliers')})
    with (HERE/'angles.csv').open('w',newline='') as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
