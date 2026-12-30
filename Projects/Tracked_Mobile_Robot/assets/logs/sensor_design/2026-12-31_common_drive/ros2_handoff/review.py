"""Read the archived USB, ESP32, and PC records. No network, ROS, or Tk required."""

from bisect import bisect_right
from datetime import datetime
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT / "04_PC_Serial_Control/tools"))
sys.path.insert(0, str(ROOT / "05_ROS2_Integration/bench/nav2_first_goal"))
from monitor_c46 import replay
from monitor_wifi183 import History, consume
from ros2_zero import browser_ready, seconds_left


def idle(r):
    return (
        r["pair41"]["state"] == "MATCH"
        and r["reason"] == "ESTOP_ACTIVE"
        and r["k1"]["state"] == "BOTH_LOW"
        and not any(r[k] for k in ("left_pwm", "right_pwm", "left_cps", "right_cps"))
    )


def read(z, tmp, group):
    for name in ("raw.bin", "rx.time", "status.jsonl"):
        z.extract(group + "/" + name, tmp)
    folder = tmp / group
    rows, monitor = replay(folder)
    assert monitor.issues == 1 and monitor.problem == "trailing partial USB record"
    assert rows[-1]["issues"] == 0 and rows[-1]["k1"] == "BOTH_LOW"
    status = [json.loads(line) for line in z.open(group + "/status.jsonl")]
    h, errors = History(), []
    for line in z.open(group + "/wire.jsonl"):
        before = h.errors
        consume(h, json.loads(line))
        if h.errors != before:
            errors.append(h.problem)
    assert all(idle(r) for r in status[:100] + status[-100:])
    print(
        group,
        "USB",
        len(rows),
        "status",
        len(status),
        "TEL",
        len(h.rows),
        "gap",
        h.missing - h.before_start,
        "invalid",
        errors,
    )
    return rows, monitor, status, h, errors


def locked(z, tmp):
    rows, _, status, h, errors = read(z, tmp, "lock")
    assert (len(rows), len(status), len(h.rows)) == (2999, 1992, 2998)
    assert all(map(idle, status)) and not (errors or h.missing or h.trials)
    for name, path, session in (("browser", "/ws", 1), ("ros2", "/ws/ros2", 2)):
        entries = [json.loads(line) for line in z.open(f"lock/{name}.jsonl")]
        assert all(e["path"] == path for e in entries)
        states = [e["x"] for e in entries if e["x"].get("kind") == "pv_state"]
        tel = [e["x"] for e in entries if e["x"].get("source") == "STM_UART"]
        assert len(states) == len(tel) == 80 and len(entries) == 160
        assert all(
            idle(x) and (x["boot_id"], x["pair41"]["stm"]) == (1036364965, 2210247828) for x in tel
        )
        assert all(
            x["session"] == session
            and x["phase"] == "WAIT"
            and x["fresh"]
            and not any(x.get(k) for k in ("owner", "k44", "ticket", "left", "right", "lc", "rc"))
            for x in states
        )


def drive(z, tmp):
    rows, mon, status, h, errors = read(z, tmp, "drive")
    assert errors == ["#21299 X,rx"] and h.missing - h.before_start == 67
    assert (len(rows), len(status), len(h.rows)) == (2996, 1952, 3006)
    (trial,) = h.trials.values()
    (key,) = h.trials
    name = f"drive/trial-{key}.json"
    assert trial == json.loads(z.read(name))
    assert (trial["esp_boot"], trial["stm_boot"]) == (1486745464, 1410283703)
    assert trial["stm_result"] == mon.ground_end
    end = mon.ground_end
    assert (end["gd_on"], end["gd_off"], end["gd_updates"], end["gd_reason"]) == (
        61236,
        63236,
        17,
        "time",
    )
    events = [x for x in trial["events"] if x.get("dv1")]
    assert all(x["owner"] == "browser" and x["control"] == 1 for x in events)
    sent = [x for x in events if x["dv1"] == "SET"]
    assert [x["target_seq"] for x in sent] == list(range(1, 43))
    assert all(x["targets"] == [500, -500] for x in sent)
    stop = trial["dv1_feedback"]
    assert (stop["state"], stop["end_reason"], stop["accepted_seq"], stop["applied_seq"]) == (
        "STOPPED",
        "TIME_LIMIT",
        41,
        40,
    )
    active = [r for r in h.rows if r["left_pwm_permille"] or r["right_pwm_permille"]]
    assert [r["ms"] for r in active] == list(range(61334, 63334, 100))
    assert all(
        0 < r["left_pwm_permille"] <= 180 and -180 <= r["right_pwm_permille"] < 0 for r in active
    )
    tel = {r["ms"]: r for r in h.rows if r["esp_boot"] == trial["esp_boot"]}
    for t in (63634, 63734):
        r = tel[t]
        assert r["state"] == "DISARMED" and r["last_seq"] == stop["tx"]
        assert (int(r["left_count"]), int(r["right_count"])) == (877, -778)
        assert not any(
            r[k] for k in ("left_pwm_permille", "right_pwm_permille", "left_cps", "right_cps")
        )
    print("browser +500/-500, 2000 ms, 17 updates, STOPPED TIME_LIMIT, no ROS owner")
    return name, status, end["gd_off"]


def timer(z, tmp, name, status, off):
    # The original operator logged readiness once. Bound its time using file mtime.
    meta = json.loads(z.read("pc/metadata.json"))
    assert "zero.jsonl" not in meta["drive_files"]
    assert z.read("pc/zero.log").decode().splitlines() == [
        "waiting for one browser trial",
        "ready for operator ((1486745464, 1410283703), 1, 1)",
    ]
    start = datetime.fromisoformat(meta["zero_log_last_write"]).timestamp()
    times = [datetime.fromisoformat(x["local_time"]).timestamp() for x in status]
    usb = [
        datetime.fromisoformat(s.split()[0]).timestamp()
        for s in z.read("drive/rx.time").decode().splitlines()[1:-1]
    ]
    z.extract(name, tmp)
    folder = tmp / "drive"
    previous = bisect_right(times, start) - 1
    cutoff = next(i for i in range(previous, len(status)) if status[i]["stm_t_ms"] - off > 9000)
    assert status[previous]["stm_t_ms"] - off == 6998 and status[cutoff]["stm_t_ms"] - off == 9098
    print("old gate, first disallowed status after", round(times[cutoff] - start, 3), "s")
    # Simulate the current button at 100 ms intervals. Only the temporary copy changes.
    for j in range(50):
        now = start + j / 10
        last = bisect_right(times, now)
        (folder / "status.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in status[last - 5 : last])
        )
        rx = usb[bisect_right(usb, now) - 1]
        os.utime(folder / "raw.bin", (rx, rx))
        assert browser_ready(folder, now, offered=j > 0) == ((1486745464, 1410283703), 1, 1)
        assert seconds_left(0, j / 10) == 5 - j // 10
    try:
        seconds_left(0, 5)
    except ValueError as e:
        assert str(e) == "click expired"
    else:
        raise AssertionError("click must expire")
    print("replay 50/50 allowed; 5 s expired. No command sent.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("assertions required")
    with ZipFile(HERE / "capture.zip") as z, TemporaryDirectory() as tmp:
        assert z.testzip() is None
        locked(z, Path(tmp))
        timer(z, Path(tmp), *drive(z, Path(tmp)))
