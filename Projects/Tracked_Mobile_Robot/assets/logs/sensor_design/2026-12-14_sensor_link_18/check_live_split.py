"""Check the two battery sessions. Keep scan acquisition and marker messages separate."""
from collections import defaultdict
import csv
import gzip
import json
import re
import sys

import numpy as np

from analyze import bag, HERE, stamp
from latency.probe_mcap import messages
from wifi_motion import Motion, pc_time_ns
sys.path.insert(0, str(HERE.parents[3]/"05_ROS2_Integration/bench/rplidar_c1"))
from live_esp_frame import front_readout


def ms(x):
    return round(float(x), 3)


def audit(name):
    folder = HERE / name
    with gzip.open(folder/"status.ndjson.gz") as src:
        rows = list(map(json.loads, src))
    status = [r["status"] for r in rows]
    actual, _ = bag(folder)
    poses = actual["/odom"]
    scans = actual["/c1_live/scan"]
    labels = actual["/c1_live/front_range"]
    seq = list(map(int, re.findall(r"Published C1 scan (\d+)", (folder/"scan.log").read_text())))
    assert len(seq) == len(labels) and len(labels) <= len(scans)
    assert min(np.diff(seq)) > 0
    for scan, label, number in zip(scans, labels, seq):
        assert scan.header == label.header and front_readout(scan, number).text == label.text
    assert len(poses) == len(actual["/tf"]) > 1
    for pose, tf in zip(poses, actual["/tf"]):
        assert pose.header == tf.header and pose.child_frame_id == tf.child_frame_id
        assert pose.pose.pose.orientation == tf.transform.rotation
        p, q = pose.pose.pose.position, tf.transform.translation
        assert (p.x, p.y, p.z) == (q.x, q.y, q.z)
    ts, st = [np.array(list(map(stamp, stream))) for stream in (poses, scans)]
    assert min(np.diff(ts)) > 0 and min(np.diff(st)) > 0
    assert len({s["boot_id"] for s in status}) == 1
    assert len({(s["left_count"],s["right_count"]) for s in status}) == 1
    assert all(not any(s[k] for k in ("left_pwm","right_pwm","vx_mmps","w_mradps",
                                      "left_cps","right_cps","err","drop")) for s in status)
    times = np.array([r["monotonic_ns"] for r in rows])
    assert min(np.diff(times)) > 0
    i = int(np.argmax(np.diff(times)))
    start, end = map(pc_time_ns, rows[i:i+2])
    expected = defaultdict(list)
    motion = Motion()
    cutoff = None
    for j, row in enumerate(rows):
        try:
            for topic, msg in motion.process(row, pc_time_ns(row)):
                expected[topic].append(msg)
        except ValueError as e:
            if j != i+1 or "not updated within 250 ms" not in str(e):
                raise
            cutoff = j
            break
    for topic in ("/wheel/odom","/imu/data","/joint_states"):
        assert actual[topic] and actual[topic] == expected[topic][:len(actual[topic])]
    assert (cutoff is None) == ("not updated within 250 ms" not in (folder/"launch.log").read_text())
    with (folder/"times.csv").open() as f:
        calls = list(csv.DictReader(f))
    slow = max(calls, key=lambda r: int(r["duration_ns"]))
    recorded, lag = defaultdict(list), defaultdict(list)
    for t, recv, source, _ in messages(folder/"bag/bag_0.mcap"):
        recorded[t].append(recv)
        lag[t].append((recv-source)/1e6)
    result = dict(rows=len(rows), span_s=ms((times[-1]-times[0])/1e9),
                  controller_states=sorted({s["state"]+"/"+s["reason"] for s in status}),
                  counts_constant=True, commands_pwm_cps_zero=True, errors_drops_zero=True,
                  raw_callback_max_ms=ms((times[i+1]-times[i])/1e6),
                  sensor_updates_before_cutoff=motion.report(), bag_inputs_match_raw_prefix=True,
                  bag_counts={k:len(v) for k,v in actual.items()},
                  max_publish=dict(topic=slow["topic"],duration_ms=ms(int(slow["duration_ns"])/1e6)),
                  ekf_rate_errors=(folder/"launch.log").read_text().count("Failed to meet update rate"),
                  odom_tf_match=True, odom_hz=ms((len(ts)-1)/(ts[-1]-ts[0])),
                  max_pose_stamp_gap_ms=ms(max(np.diff(ts))*1e3),
                  max_pose_record_gap_ms=ms(max(np.diff(recorded["/odom"]))/1e6),
                  max_pose_delivery_ms=ms(max(lag["/odom"])),
                  scans_with_surrounding_pose=int(sum((st>ts[0]) & (st<ts[-1]))),
                  scan_hz=ms((len(st)-1)/(st[-1]-st[0])), scan_peak_gap_ms=ms(max(np.diff(st))*1e3),
                  skipped_ids=[[a+1,b-1] for a,b in zip(seq,seq[1:]) if b!=a+1],
                  labeled_first_last=[seq[0],seq[-1]], unmatched_trailing_scans=len(scans)-len(seq),
                  final_label=labels[-1].text)
    if cutoff:
        assert ts[-1] < end/1e9
        burst_end = cutoff
        while burst_end+1<len(rows) and times[burst_end+1]-times[burst_end] < 2e6:
            burst_end += 1
        result["interruption"] = dict(
            before=rows[i]["pc_time"], after=rows[i+1]["pc_time"], raw_rows_after_gap=len(rows)-cutoff,
            burst_rows=burst_end-i, burst_span_ms=ms((times[burst_end]-times[cutoff])/1e6),
            esp_steps_ms=np.diff([s["uptime_ms"] for s in status[i:burst_end+1]]).tolist(),
            tel_count=[s["tel_count"] for s in status[i:burst_end+1]],
            scan_ids_in_gap=[n for n,t in zip(seq,st) if start < t*1e9 < end],
            last_pose_ms_from_before_gap=ms((ts[-1]-start/1e9)*1000),
            last_raw_ms_from_pose_end=ms((pc_time_ns(rows[-1])/1e9-ts[-1])*1000))
    return result


if __name__ == "__main__":
    print(json.dumps({name:audit(name) for name in ("run05","run06")},indent=2))
