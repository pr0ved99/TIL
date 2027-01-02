"""Recompute the stationary alignment with the existing ROOM-02 definitions."""
from collections import defaultdict
import gzip
import json
import math
from pathlib import Path
import re
import sys

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.colors import ListedColormap
import numpy as np
from rosidl_runtime_py.utilities import get_message

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[3]/"05_ROS2_Integration/bench"
sys.path.insert(0, str(BENCH/"room_localization"))
from room_data import (SEED, Room, deserialize_message, initialize, require,
                       rosbag2_py, sensor_bag, stamp, transform)
from score_room import load_tf, predictions, stats


def check_streams(times, preview):
    storage = rosbag2_py.StorageOptions(uri=str(HERE/"bag"), storage_id="mcap")
    reader = rosbag2_py.SequentialReader()
    reader.open(storage, rosbag2_py.ConverterOptions("", ""))
    topics = {v.name: get_message(v.type) for v in reader.get_all_topics_and_types()}
    require(set(topics) == {"/tf", "/tf_static", "/c1_live/scan", "/c1_map/scan",
                            "/c1_live/front_range", "/odom", "/wheel/odom", "/imu/data",
                            "/joint_states", "/tmr_motion/estimate"}, "unexpected ROS topic")
    stamps = defaultdict(list)
    while reader.has_next():
        key, raw, _ = reader.read_next()
        if key not in ("/tf", "/tf_static"):
            stamps[key].append(stamp(deserialize_message(raw, topics[key])))
    events = [preview["accepted_at"], *[v["observed_at"] for v in preview["sets"]],
              preview["released_at"], preview["canceled_at"]]
    require(len(preview["sets"]) == 10 and preview["release"].startswith("BV,RELEASE,"),
            "preview incomplete")
    for field in ("playback_ns", "scan_ns", "odom_ns"):
        require(np.all(np.diff([event[field] for event in events]) >= 0)
                and events[-1][field] > events[0][field], "timestamp order "+field)
    for event in events:
        require(event["scan_ns"] in stamps["/c1_map/scan"] and event["odom_ns"] in stamps["/odom"]
                and times[0] <= event["playback_ns"] <= times[-1], "event outside recording")
    result = {}
    for key, values in stamps.items():
        t = np.array(values)
        require(np.all(np.diff(t) > 0), "time order "+key)
        if key.startswith("/c1_"):
            require(np.array_equal(times, t), "C1 timestamps "+key)
        else:
            require(t[0] < times[0] and t[-1] > times[-1], "sensor coverage "+key)
        window = t[(t >= times[0]) & (t <= times[-1])]
        result[key] = dict(total=len(t), during_c1=len(window),
                           max_gap_ms=float(np.diff(window).max()/1e6))
    return result


def check_telemetry():
    with gzip.open(HERE/"status.ndjson.gz") as source:
        rows = [json.loads(line)["status"] for line in source]
    require(len({(s["boot_id"], s["pair41"]["stm"]) for s in rows}) == 1, "restart")
    for s in rows:
        require(s["pair41"]["state"] == "MATCH" and s["reason"] == "ESTOP_ACTIVE"
                and s["k1"]["valid"] and s["k1"]["state"] == "J7_ONLY" and s["err"] == 1
                and not any(s[k] for k in ("left_pwm", "right_pwm", "left_cps", "right_cps",
                                           "drop", "vx_mmps", "w_mradps")), "state changed")
    require(len({(s["left_count"], s["right_count"]) for s in rows}) == 1, "encoder change")
    return dict(rows=len(rows), **{key: [min(s["k1"][key] for s in rows),
                                         max(s["k1"][key] for s in rows)]
                                   for key in ("j7_uv", "j8_uv")})


def plot(room, points, ds, preview, scores):
    ink, teal, orange = "#152f47", "#008a79", "#c04113"
    plt.rcParams.update({"font.family": "Noto Sans CJK JP", "text.color": ink, "font.size": 11,
                         "axes.edgecolor": "#cad6dc", "xtick.color": ink, "ytick.color": ink})
    fig = plt.figure(figsize=(11, 6), facecolor="white")
    fig.text(.052, .91, "ROOM-02   /   정지 상태에서 측정한 라이다와 기존 지도", fontsize=18, weight="bold")
    fig.text(.052, .85, f"2027.01.02     ·     초기 위치 탐색 {SEED}회 제외     ·     108개 스캔의 유효점 {len(ds):,}개",
             color="#425f78")
    ax = fig.add_axes([.05, .125, .40, .67])
    x, y = room.origin
    h, w = room.step*np.array(room.grid.shape)
    pixels = np.select([room.grid == 0, room.grid == 254], [0, 2], default=1)
    ax.imshow(pixels, cmap=ListedColormap([ink, "#e1e8ed", "#fbfcfd"]), origin="lower",
              extent=(x, x+w, y, y+h), interpolation="nearest")
    ax.axis("off")
    for ok, col, label in [(True, teal, "10 cm 이내"), (False, orange, "10 cm 초과")]:
        xy = points[(ds <= .10) == ok]
        ax.scatter(*xy.T, color=col, s=4, lw=0, label=label)
    px, py, angle = preview["pose_xy_yaw_deg"]
    ax.plot(px, py, "o", ms=10, color="#2459b5")
    a = math.radians(angle)
    ax.arrow(px, py, .34*math.cos(a), .34*math.sin(a), width=.025, head_width=.12, color="#2459b5")
    ax.annotate("추정 위치", (px, py), xytext=(0, 15), textcoords="offset points",
                bbox=dict(fc="white", ec="none", alpha=.95), color="#2459b5", ha="center")
    ax.legend(loc="upper center", bbox_to_anchor=(.5, -.01), markerscale=3, ncol=2, frameon=False)
    fig.text(.492, .682, f'{scores["pct"]:.2f}%', color=teal, weight="bold", fontsize=33)
    fig.text(.494, .625, "가장 가까운 점유 칸 중심에서 10 cm 이내인 점의 비율")
    fig.text(.494, .534, f'거리 중앙값   {scores["median_cm"]:.2f} cm        90백분위   {scores["p90_cm"]:.2f} cm')
    chart = fig.add_axes([.52, .284, .415, .18])
    bins = np.array([0, .025, .05, .10, np.inf])
    pct = np.bincount(np.searchsorted(bins[1:], ds, side="left"), minlength=4)*100/len(ds)
    bars = chart.bar(["0~2.5", "2.5~5", "5~10", "10 초과"], pct, color=[teal]*3+[orange], width=.58)
    chart.bar_label(bars, fmt="%.2f%%", padding=3)
    chart.set_ylim(0, pct.max()*1.35)
    chart.spines[["left","top","right"]].set_visible(False)
    chart.set_yticks([])
    chart.set_xlabel("점유 칸 중심까지 거리 (cm)")
    fig.text(.493, .098, "반사점과 지도의 일치도를 나타낸다. 차체 위치 오차는 별도 실측이 필요하다.",
             fontsize=10, color="#425f78")
    fig.savefig(HERE/"alignment.png", dpi=135)
    plt.close(fig)


def main():
    room = Room()
    times, odom, clouds, gaps, _ = sensor_bag(HERE/"bag", expected=120)
    sequence = re.findall(r"Published C1 scan (\d+)", (HERE/"scan.log").read_text())
    require(list(map(int, sequence)) == list(range(1, 121)), "scan sequence")
    candidates = initialize(room, odom[:SEED], clouds[:SEED])
    frames, fresh = load_tf(HERE/"tf.csv", times[SEED:])
    require(np.allclose(frames[0], candidates[0][1], rtol=0, atol=1e-5), "wrong initialization")
    _, prior = predictions(odom[SEED:], candidates[0][1], frames)
    data = list(zip(clouds[SEED:], prior))
    xy = np.vstack([transform(v, pose) for v, pose in data])
    ds = [room.distances(v, pose) for v, pose in data]
    distances = np.concatenate(ds)
    preview = json.loads((HERE/"preview.json").read_text())
    require(preview["status"] == "CANCELED" and preview["mode"] == "PC_ONLY"
            and preview["map_sha256"] == room.digest and preview["scan_ns"] == times[SEED]
            and np.allclose(preview["pose_xy_yaw_deg"], [*prior[0, :2], math.degrees(prior[0, 2])],
                            rtol=0, atol=1e-5), "preview and full replay disagree")
    scored = stats(ds)
    summary = dict(telemetry=check_telemetry(), streams=check_streams(times, preview),
                   span_s=float((times[-1]-times[0])/1e9), max_tf_gap_ms=float(max(gaps)/1e6),
                   initialization_scans=SEED, scored_scans=len(ds), updates=int(fresh.sum()),
                   selected_pose_xy_yaw_deg=preview["pose_xy_yaw_deg"],
                   seed_scores=[score for score, _ in candidates],
                   near=int((distances <= .10).sum()), far=int((distances > .10).sum()),
                   agreement=scored, first_half=stats(ds[:54]), second_half=stats(ds[54:]))
    (HERE/"alignment.json").write_text(json.dumps(summary, indent=2, allow_nan=False)+"\n")
    plot(room, xy, distances, preview, scored)


if __name__ == "__main__":
    main()
