"""Reproduce single-channel temperature failures in a COPY of C-68 USB input."""
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from monitor_c46 import Monitor


def run(pin=None):
    folder = HERE.parent / "air_right_c68/usb"
    pairs = (folder / "rx.time").read_text().splitlines()[1:-1]
    monitor = Monitor()
    rows, faults = {}, []
    changed = 0
    with (folder / "raw.bin").open("rb") as stream:
        for stamp in pairs:
            line = stream.readline()
            if pin and line.startswith(b"TEMP_AVG,seq=10,"):
                # Use the open-like J5 code in the first temperature frame of C-34.
                line, n = re.subn(pin + rb"_x100=\d+", pin + b"_x100=409207", line)
                changed += n
            count = monitor.issues
            row = monitor.usb(stamp.split()[0], line)
            if monitor.issues > count:
                faults.append(monitor.problem)
            if row:
                rows[row["seq"]] = row
                if row["seq"] == 30:
                    break
    assert changed == int(pin is not None) and 30 in rows
    return rows, faults


if __name__ == "__main__":
    original, issues = run()
    assert not issues and set(original) == set(range(1, 31))
    for pin, good, bad in ((b"pc2", "j6_c", "j5_c"), (b"pc3", "j5_c", "j6_c")):
        test, issues = run(pin)
        target = test.get(10, {})
        assert target.get(bad) is None and test[20][bad] == original[20][bad]
        print(pin.decode(), "outside table at seq=10",
              "missing rows", sorted(original.keys() - test.keys()),
              "other temperature retained", target.get(good) == original[10][good],
              "J3/J4/J7/J8 retained",
              all(target.get(k) == original[10][k] for k in ("j3_v", "j4_v", "j7_v", "j8_v")),
              "issues", issues)
