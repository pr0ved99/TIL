"""Compare PC loopback runs. Use the D17 end-to-end checks for complete streams."""
from collections import defaultdict
import json
from pathlib import Path
import sys

from check_trials import inspect
from probe_mcap import messages

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "2026-12-14_sensor_link_17"))
from verify import check


def audit(folder):
    data = inspect(folder)
    launch = (folder / "launch.log").read_text()
    observers = [file.read_text().strip() for file in folder.glob("observer-*.log")]
    if (folder / "observers.txt").exists():
        observers = (folder / "observers.txt").read_text().splitlines()
    if observers:
        observed = set(observers)
        assert len(observed) == 1 and observed <= {"dds_shm False", "dds_shm True"}
        assert data["observer_intervals"] == len(observers)
        data["observer_has_shm_thread"] = observed.pop() == "dds_shm True"
    if (folder / "echo.log").exists():
        data["front_readings"] = (folder / "echo.log").read_text().count("Front(")
        assert data["front_readings"] > 0
    data["ekf_rate_errors"] = launch.count("Failed to meet update rate")
    data["split"] = "Waiting for new raw capture" in launch
    # Live messages only. Static transforms may intentionally have old source times.
    delays = defaultdict(list)
    stamps = []
    for topic, logged, sent, _ in messages(folder / "bag/bag_0.mcap"):
        if topic != "/tf_static":
            delays[topic].append((logged - sent) / 1e6)
        if topic == "/odom":
            stamps.append(logged)
    data["max_delivery_ms"] = {topic: round(max(ds), 3) for topic, ds in sorted(delays.items())}
    data["max_odom_receipt_gap_ms"] = round(max(b-a for a, b in zip(stamps, stamps[1:]))/1e6, 3)
    data["scan_count"] = len(delays["/c1_live/scan"])
    if data["stream_completed"]:
        assert data["received"] == data["requested"] == 417
        result = check(folder)
        data["verified"] = {k: result[k] for k in (
            "inputs_match", "unchanged_poses", "inputs", "odom_tf_pairs", "odom_tf_match",
            "odom_hz", "last_sensor_rx_to_last_odom_ms", "ekf_exited")}
    return data


if __name__ == "__main__":
    if len(sys.argv) == 1:
        sys.exit("Pass output directories created by test_local.sh")
    print(json.dumps({Path(p).name: audit(Path(p)) for p in sys.argv[1:]}, indent=2))
