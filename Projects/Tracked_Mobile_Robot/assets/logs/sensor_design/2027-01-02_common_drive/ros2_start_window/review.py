"""Replay the pre-RUN decisions only. No sockets, generated grants or motor commands."""
from datetime import datetime
import json
from pathlib import Path
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "05_ROS2_Integration/bench/nav2_first_goal"))
from ros2_start import StartWindow
from ros2_zero import check_status


def load(archive):
    with ZipFile(archive) as z:
        name, = [s for s in z.namelist() if s.endswith("/turn.jsonl")]
        pc = list(map(json.loads, z.open(name)))
        http = list(map(json.loads, z.open(name.replace("turn.jsonl", "status.jsonl"))))
    return pc, http


def decision(archive):
    pc, http = load(archive)
    pressed = datetime.fromisoformat(pc[0]["pressed"]).timestamp()
    boots = tuple(pc[0]["boots"])
    window = StartWindow()
    # Only recorder rows already available at the logged press. Do not
    # borrow later HTTP or WS samples to decide whether the first RUN fits.
    latest = None
    for row in reversed(http):
        received = datetime.fromisoformat(row["local_time"]).timestamp() - pressed
        if received > 0:
            continue
        check_status(row, boots)
        window.observe(row, received)
        if latest is None:
            latest = row["stm_t_ms"]
        if latest - row["stm_t_ms"] >= 2000:
            break
    else:
        raise AssertionError("missing two seconds before press")

    def ignore(**kwargs):
        pass

    status = view = None
    age_at_wait = None
    for event in pc:
        now = event["ms"] / 1000
        if event.get("sent", "").startswith("BV,DV1_RUN,"):
            assert view and f',k={view["k44"]},' in event["sent"]
            if window.skipped is None:
                window.usable(now, ignore)
            return status["pair41"]["age_ms"], age_at_wait, window.age_ms, window.skipped is None
        row = event.get("received", {})
        if row.get("source") == "STM_UART":
            check_status(row, boots)
            window.observe(row, now)
            status = row
        elif row.get("phase") == "WAIT":
            assert (row["boot"], row["stm"]) == boots and not row["owner"]
            if window.candidate(status, row):
                assert view is None, "expected a single ticket before recorded RUN"
                view = row
                window.usable(now, ignore)
                age_at_wait = window.age_ms
    raise AssertionError("missing historical RUN")


if __name__ == "__main__":
    print("run  ESP_age  PC_WAIT  last_check  first_ticket")
    expected = {
        11: (49, 60, 60, False), 12: (21, 26, 27, True),
        13: (29, 85, 85, False), 14: (46, 49, 50, True),
        15: (50, 60, 60, False), 16: (44, 102, 102, False),
    }
    for n, result in expected.items():
        archive, = HERE.parent.glob(f"ros2_*_{n}/capture.zip")
        reported, wait, checked, usable = decision(archive)
        print(f"{n:3} {reported:8} {wait:8} {checked:11}  {'use' if usable else 'skip'}")
        assert (reported, wait, checked, usable) == result, n
