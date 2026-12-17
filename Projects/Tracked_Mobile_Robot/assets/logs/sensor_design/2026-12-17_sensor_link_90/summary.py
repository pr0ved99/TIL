"""Report magnitude per 100 ms and a transparent central-window comparison."""
import csv
import json
from pathlib import Path
from measure import read
from plateau import series, measure

BASE = Path(__file__).resolve().parent


def analyze(data):
    groups = []
    for side in (0,1):
        for part in series(data, side):
            m = measure(part, side)
            size = len(part)
            assert all(x[3] == 100 for x in part)
            before = (size-20)//2
            # For an odd interval count prefer the earlier of the two central windows.
            window = part[before:before+20] if size >= 22 else []
            m.update(change_intervals=size, interval_ms=sum(x[3] for x in part))
            if window:
                counts = [x[4+side] for x in window]
                v = [abs(x[6+side]) for x in window]
                mean = abs(sum(counts))/2
                m.update(central_first_seq=window[0][1], central_last_seq=window[-1][1],
                         central_mean_cps=mean, central_min=min(v), central_max=max(v),
                         central_span_percent=round(100*(max(v)-min(v))/mean,3),
                         central_rpm=round(mean/26,2))
            groups.append(m)
    return sorted(groups,key=lambda x:x["first_change_kst"])


if __name__ == "__main__":
    data = [row for row in read(BASE/"stm_usb.txt") if row[0]>="21:41:20"]
    groups = analyze(data)
    for m in groups:
        print(m['track'],m['direction'],m['first_change_kst'],m["start_seq"],m["end_seq"],
              m['counts'],m.get('central_mean_cps'),m['max_abs_cps'],m['other_total_abs_counts'])
    (BASE/"summary.json").write_text(json.dumps(groups,indent=2)+"\n")
