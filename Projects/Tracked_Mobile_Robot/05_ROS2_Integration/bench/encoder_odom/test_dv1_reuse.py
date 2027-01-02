"""Check existing wheel and gyro ROS converters against stored DV1 WebSocket data."""
from datetime import datetime, timedelta
import json
from zipfile import ZipFile

import pytest

from wheel_odom import PROJECT
from wifi_motion import Motion, pc_time_ns

RUNS = PROJECT / "assets/logs/sensor_design/2027-01-02_common_drive"


@pytest.mark.parametrize("run,counts,wheel,gyro", [
    ("ros2_turn_12", [873, -735], 33, 32),
    ("ros2_turn_13", [-867, 742], 34, 34),
    ("ros2_forward_14", [1299, 1230], 34, 33),
    ("ros2_reverse_15", [-1264, -1222], 32, 32),
    ("ros2_turn_17", [449, -423], 25, 25),
])
def test_motion_from_dv1(run, counts, wheel, gyro):
    with ZipFile(RUNS / run / "capture.zip") as archive:
        rows = list(map(json.loads, archive.open("drive/turn.jsonl")))
    start = datetime.fromisoformat(rows[0]["pressed"])
    result = Motion()
    published = {"/wheel/odom": [], "/imu/data": [], "/joint_states": []}
    for item in rows:
        status = item.get("received", {})
        if status.get("source") != "STM_UART":
            continue
        assert [status["boot_id"], status["pair41"]["stm"]] == rows[0]["boots"]
        # Relative receive times, not a measurement of absolute transport delay.
        ms = item["ms"]
        record = dict(status=status, elapsed_ms=ms,
                      pc_time=(start + timedelta(milliseconds=ms)).isoformat())
        for topic, msg in result.process(record, pc_time_ns(record)):
            t = msg.header.stamp
            published[topic].append(t.sec*10**9 + t.nanosec)
    assert result.report()["delta_counts"] == counts
    assert len(published["/wheel/odom"]) == wheel
    assert len(published["/imu/data"]) == gyro
    for times in published.values():
        assert times and times == sorted(set(times))
