"""Summarise a local run. An early disconnect is a test outcome, not a pass."""
import csv
from datetime import datetime
import gzip
import json
from pathlib import Path
import sys

from probe_mcap import messages

SOURCE = Path(__file__).resolve().parents[2]/"2026-12-13_sensor_link_11/status.ndjson.gz"


def inspect(folder):
    with gzip.open(SOURCE) as src:
        rows = [r for r in map(json.loads,src) if "status" in r]
    target = [r for r in rows if r["elapsed_ms"]-rows[0]["elapsed_ms"] <= 25000]
    with gzip.open(folder/"status.ndjson.gz") as f:
        actual = list(map(json.loads,f))
    server = json.loads((folder/"server.json").read_text())
    assert server["closed"] and not server["client_data_frames"]
    assert len(actual) == server["sent"]
    assert [r["status"] for r in actual] == [r["status"] for r in target[:len(actual)]]
    assert "not updated within 250 ms" in (folder/"launch.log").read_text()
    with (folder/"times.csv").open() as f:
        calls = list(csv.DictReader(f))
    slow = max(calls, key=lambda r:int(r["duration_ns"]))
    start = int(slow["unix_ns"])
    duration = int(slow["duration_ns"])
    periods = [b["elapsed_ms"]-a["elapsed_ms"] for a,b in zip(actual,actual[1:])]
    j = periods.index(max(periods))
    events = [(kind, float(at)) for at,kind in
              (line.split() for line in (folder/"events").read_text().splitlines())]
    def unix_ms(row):
        return datetime.fromisoformat(row["pc_time"]).timestamp()*1000
    # Match only the selected publisher, excluding retained static transforms.
    delivered = [(s,r) for name,r,s,_ in messages(folder/"bag/bag_0.mcap") if name == slow["topic"]]
    _, received = min(delivered,key=lambda pair:abs(pair[0]-start))
    return dict(requested=len(target), received=len(actual), app_frames_sent_by_client=0,
                stream_completed="silent_since_ns" in server, observer_intervals=len(events)//2,
                max_callback_ms=round(max(periods),3), callback_before_gap=j+1,
                longest_publish=dict(topic=slow["topic"],start_ns=start,duration_ms=duration/1e6,
                                     start_relative_to_gap_ms=round(start/1e6-unix_ms(actual[j]),3),
                                     end_relative_to_gap_ms=round((start+duration)/1e6-unix_ms(actual[j]),3),
                                     nearest_source_to_callback_start_receive_offset_ms=round((received-start)/1e6,3)))


if __name__=="__main__":
    print(json.dumps({Path(d).name:inspect(Path(d)) for d in sys.argv[1:]},indent=2))
